import time
import json
import asyncio
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from app.models.schemas import ChatRequest, ChatResponse, ExplainabilityData
from app.services.router_service import RouterService
from app.services.sql_service import SQLService, SQLResult
from app.services.rag_service import RAGService, RAGResult
from app.services.memory_service import MemoryService
from app.services.explainability_service import ExplainabilityTracer
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq
from app.config import settings

router = APIRouter(prefix="/chat", tags=["Chat"])

# Service dependency providers
def get_router_service():
    return RouterService()

def get_sql_service():
    return SQLService()

def get_rag_service():
    return RAGService()

def get_memory_service():
    return MemoryService()

async def aggregate_results(sql_res: SQLResult, rag_res: RAGResult, question: str, tracer: Optional[ExplainabilityTracer] = None) -> str:
    """Calls Groq one final time to synthesize both SQL and RAG results into a unified answer."""
    combined_prompt = f"""You are an enterprise knowledge and analytics copilot.
Your task is to synthesize structured query findings and qualitative handbook guidelines to provide a unified, direct, and professional answer to the user's question.

User Question: {question}

SQL Database Findings (Sales & Business Metrics):
{sql_res.summary}

GitLab Handbook References (Company Policy & Guidelines):
{rag_res.answer}

Provide a clean, combined response that addresses both elements of the question. Cite handbook sources inline where appropriate."""
    
    # Log final hybrid prompt context in explainability trace
    if tracer:
        tracer.record("final_prompt_context", combined_prompt)
        
    llm = ChatGroq(
        groq_api_key=settings.GROQ_API_KEY,
        model_name="llama-3.3-70b-versatile",
        temperature=0.0
    )
    response = await llm.ainvoke([HumanMessage(content=combined_prompt)])
    return response.content.strip()

@router.post("", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    router_service: RouterService = Depends(get_router_service),
    sql_service: SQLService = Depends(get_sql_service),
    rag_service: RAGService = Depends(get_rag_service),
    memory_service: MemoryService = Depends(get_memory_service)
):
    # Start explainability tracing and timing
    tracer = ExplainabilityTracer()
    session_id = request.session_id or "default_session"
    
    try:
        # 1. Fetch memory context from database for this session
        db_memories = await memory_service.get_memory(session_id)
        memory_context = memory_service.format_memory_context(db_memories)
        session_memory_list = [{"question": row[0], "summary": row[1]} for row in db_memories]

        # 2. Run query routing decision (logs question, memory context, and decision to tracer)
        decision = await router_service.route_query(
            question=request.question,
            history=session_memory_list,
            tracer=tracer
        )

        answer = ""
        sql_query = None
        retrieved_chunks = None
        sql_result = None
        rag_chunks = None
        doc_refs = None

        # 3. Execute the matched pipeline route(s)
        if decision.route == "SQL":
            sql_res = await sql_service.run(request.question, memory_context, tracer)
            answer = sql_res.summary
            sql_query = sql_res.sql_query
            sql_result = {
                "query": sql_res.sql_query,
                "columns": sql_res.columns,
                "rows": sql_res.rows
            }

        elif decision.route == "RAG":
            rag_res = await rag_service.run(request.question, memory_context, tracer)
            answer = rag_res.answer
            
            rag_chunks = [
                {"content": c["content"], "source": c["source"], "score": c["score"]} 
                for c in rag_res.chunks
            ]
            retrieved_chunks = rag_chunks
            doc_refs = [c["source"] for c in rag_res.chunks]

        else:  # HYBRID Route (Runs both pipelines concurrently using asyncio.gather)
            # Parallel execution of both pipelines, passing tracer to record schema, SQL query, and RAG chunks
            sql_task = sql_service.run(request.question, memory_context, tracer)
            rag_task = rag_service.run(request.question, memory_context, tracer)
            
            sql_res, rag_res = await asyncio.gather(sql_task, rag_task)
            
            # Synthesize combined response
            answer = await aggregate_results(sql_res, rag_res, request.question, tracer)
            
            sql_query = sql_res.sql_query
            sql_result = {
                "query": sql_res.sql_query,
                "columns": sql_res.columns,
                "rows": sql_res.rows
            }
            
            rag_chunks = [
                {"content": c["content"], "source": c["source"], "score": c["score"]} 
                for c in rag_res.chunks
            ]
            retrieved_chunks = rag_chunks
            doc_refs = [c["source"] for c in rag_res.chunks]

        # 4. Save new turn to conversation memory (logs memory_updated status to tracer)
        await memory_service.save_memory(
            session_id=session_id,
            question=request.question,
            route=decision.route,
            summary=answer,
            sql_query=sql_query,
            doc_refs=doc_refs,
            tracer=tracer
        )

        # 5. Build the final populated explainability trace data
        explainability_data = tracer.build()
        
        return ChatResponse(
            answer=answer,
            route=decision.route,
            sql_query=sql_query,
            retrieved_chunks=retrieved_chunks,
            sql_result=sql_result,
            rag_chunks=rag_chunks,
            explainability=explainability_data,
            execution_time_ms=explainability_data.execution_time_ms
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
