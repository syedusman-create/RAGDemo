import time
import json
import random
import math
import requests
import re
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from sqlalchemy import text
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.db import engine
from app.config import settings

@dataclass
class RAGResult:
    answer: str
    chunks: List[Dict[str, Any]]
    embedding_time_ms: float
    retrieval_time_ms: float
    generation_time_ms: float

class RAGService:
    def __init__(self):
        api_key = settings.GROQ_API_KEY
        self.llm = ChatGroq(
            groq_api_key=api_key,
            model_name="llama-3.3-70b-versatile",
            temperature=0.0
        )
        self.hf_endpoints = [
            "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2",
            "https://router.huggingface.co/hf-inference/models/sentence-transformers/all-MiniLM-L6-v2"
        ]

    def _generate_mock_embedding(self, dim: int = 1536) -> list:
        """Generates a mock normalized vector of specified dimension."""
        vector = [random.uniform(-1, 1) for _ in range(dim)]
        magnitude = math.sqrt(sum(x*x for x in vector))
        return [x / magnitude for x in vector]

    async def embed_question(self, question: str) -> tuple:
        """Generates embedding vector for the question using HuggingFace sentence-transformers model."""
        headers = {"Authorization": f"Bearer {settings.HUGGING_FACE_API}"}
        payload = {
            "inputs": [question],
            "options": {"wait_for_model": True}
        }
        
        for endpoint in self.hf_endpoints:
            try:
                response = requests.post(endpoint, headers=headers, json=payload, timeout=15)
                if response.status_code == 200:
                    result = response.json()
                    if isinstance(result, list) and len(result) > 0:
                        emb = result[0]
                        if len(emb) < 1536:
                            emb = emb + [0.0] * (1536 - len(emb))
                        return emb, False
            except Exception:
                continue

        print("[Warning] Hugging Face API key failed in RAGService. Generating mock 1536-dimensional vector.")
        return self._generate_mock_embedding(1536), True

    async def vector_search(self, embedding: list, top_k: int = 5, tracer: Optional[Any] = None, is_mock: bool = False, question: str = "") -> List[Dict[str, Any]]:
        """Performs pgvector cosine similarity search or falls back to keyword matching if embedding is mock."""
        rows = []
        if is_mock and question:
            # Keyword Search Fallback with match count ranking
            words = re.findall(r'\b\w{3,}\b', question.lower())
            stop_words = {'the', 'and', 'for', 'you', 'with', 'from', 'query', 'show', 'list', 'find', 'get', 'what', 'how', 'is', 'are', 'about', 'company', 'policy'}
            keywords = [w for w in words if w not in stop_words]
            if not keywords:
                keywords = ['vacation', 'pto', 'onboarding', 'values', 'communication']
            
            async with engine.connect() as conn:
                clauses = []
                score_terms = []
                params = {"k": top_k}
                for idx, kw in enumerate(keywords):
                    clauses.append(f"content ILIKE :kw{idx}")
                    score_terms.append(f"(CASE WHEN content ILIKE :kw{idx} THEN 1 ELSE 0 END)")
                    params[f"kw{idx}"] = f"%{kw}%"
                
                clause_str = " OR ".join(clauses)
                score_str = " + ".join(score_terms)
                query = text(f"""
                    SELECT source, chunk_index, content, metadata, 
                           ({score_str})::float AS score 
                    FROM document_chunks 
                    WHERE {clause_str} 
                    ORDER BY score DESC 
                    LIMIT :k
                """)
                res = await conn.execute(query, params)
                rows = res.fetchall()
        else:
            q_vec_str = f"[{','.join(map(str, embedding))}]"
            async with engine.connect() as conn:
                query = text("""
                    SELECT source, chunk_index, content, metadata, 
                           1 - (embedding <=> CAST(:q_vec AS vector)) AS score 
                    FROM document_chunks 
                    ORDER BY score DESC 
                    LIMIT :k
                """)
                res = await conn.execute(query, {"q_vec": q_vec_str, "k": top_k})
                rows = res.fetchall()

        chunks = []
        for row in rows:
            chunks.append({
                "source": row[0],
                "chunk_index": row[1],
                "content": row[2],
                "metadata": row[3],
                "score": float(row[4])
            })
        
        # Record retrieved chunks and scores in tracer
        if tracer:
            tracer.record("retrieved_chunks", [c["content"] for c in chunks])
            tracer.record("similarity_scores", [c["score"] for c in chunks])
            
        return chunks

    async def generate_answer(self, question: str, chunks: List[Dict[str, Any]], memory_context: str, tracer: Optional[Any] = None) -> str:
        """Calls Groq Llama with a grounded prompt, ensuring citations are included in response."""
        context_parts = []
        for idx, c in enumerate(chunks):
            title = c.get("metadata", {}).get("title", f"Chunk {idx+1}")
            context_parts.append(f"[{idx+1}] Source: {c['source']} (Title: {title})\nContent: {c['content']}")
            
        context_text = "\n\n".join(context_parts)
        
        system_prompt = """You are a professional corporate knowledge assistant.
Your task is to answer the user's question accurately using ONLY the provided corporate handbook context and session memory context.

Every fact you state MUST be directly supported by the retrieved handbook context.
You MUST provide inline citations for your facts referring to the sources, specifying the Source URL (e.g. "[Source: https://handbook.gitlab.com/...]" or similar inline citation).
If the context does not contain the answer, politely explain that you cannot find the information in the corporate handbook.

RETRIEVED HANDBOOK CONTEXT:
{context_text}

MEMORY CONTEXT:
{memory_context}

User Question: {question}
Answer with inline citations:"""

        formatted_system = system_prompt.format(context_text=context_text, memory_context=memory_context, question=question)
        
        # Record final generation prompt in tracer
        if tracer:
            tracer.record("final_prompt_context", formatted_system)
            
        response = await self.llm.ainvoke([
            SystemMessage(content=formatted_system),
            HumanMessage(content=question)
        ])
        return response.content.strip()

    async def run(self, question: str, memory_context: str = "", tracer: Optional[Any] = None) -> RAGResult:
        """Orchestrates the entire RAG pipeline from embedding generation to answer synthesis."""
        start_emb = time.time()
        embedding, is_mock = await self.embed_question(question)
        end_emb = time.time()
        embedding_time_ms = (end_emb - start_emb) * 1000

        start_ret = time.time()
        chunks = await self.vector_search(embedding, top_k=5, tracer=tracer, is_mock=is_mock, question=question)
        end_ret = time.time()
        retrieval_time_ms = (end_ret - start_ret) * 1000

        start_gen = time.time()
        if not chunks:
            answer = "I'm sorry, I couldn't find any relevant sections in the corporate handbook to answer your question."
        else:
            answer = await self.generate_answer(question, chunks, memory_context, tracer=tracer)
        end_gen = time.time()
        generation_time_ms = (end_gen - start_gen) * 1000

        return RAGResult(
            answer=answer,
            chunks=chunks,
            embedding_time_ms=embedding_time_ms,
            retrieval_time_ms=retrieval_time_ms,
            generation_time_ms=generation_time_ms
        )
