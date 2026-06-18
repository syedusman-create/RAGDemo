import json
from typing import List, Dict, Any, Optional
from sqlalchemy import text
from app.db import engine

class MemoryService:
    def __init__(self):
        pass

    async def get_memory(self, session_id: str) -> list:
        """Fetches the last 3 rows from conversation_memory ordered by created_at DESC for this session."""
        if not session_id:
            return []

        async with engine.connect() as conn:
            await conn.execute(text("""
                CREATE TABLE IF NOT EXISTS conversation_memory (
                    id SERIAL PRIMARY KEY,
                    session_id VARCHAR(255),
                    question TEXT,
                    route VARCHAR(50),
                    summary TEXT,
                    sql_query TEXT,
                    doc_refs JSONB,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                )
            """))
            await conn.commit()

            query = text("""
                SELECT question, summary 
                FROM conversation_memory 
                WHERE session_id = :session_id 
                ORDER BY created_at DESC 
                LIMIT 3
            """)
            res = await conn.execute(query, {"session_id": session_id})
            return res.fetchall()

    def format_memory_context(self, memories: list) -> str:
        """Formats the rows into a readable context string for LLM injection (chronological order)."""
        if not memories:
            return "No previous conversation history."
        
        chronological_memories = list(reversed(memories))
        
        formatted_list = []
        for idx, row in enumerate(chronological_memories):
            summary = row[1] or ""
            if "Database Execution Error" in summary or "SQL Validation Error" in summary:
                continue
            formatted_list.append(f"User: {row[0]}\nAssistant: {summary}")
            
        if not formatted_list:
            return "No previous conversation history."
        return "\n\n".join(formatted_list)

    async def save_memory(self, session_id: str, question: str, route: str, summary: str, sql_query: Optional[str] = None, doc_refs: Optional[list] = None, tracer: Optional[Any] = None):
        """Inserts a new row into conversation_memory and enforces a 3-item rolling window."""
        if not session_id:
            return

        async with engine.connect() as conn:
            query = text("""
                INSERT INTO conversation_memory (session_id, question, route, summary, sql_query, doc_refs)
                VALUES (:session_id, :question, :route, :summary, :sql_query, :doc_refs)
            """)
            await conn.execute(query, {
                "session_id": session_id,
                "question": question,
                "route": route,
                "summary": summary,
                "sql_query": sql_query,
                "doc_refs": json.dumps(doc_refs) if doc_refs is not None else None
            })
            await conn.commit()

        # Enforce the rolling window constraint
        await self.enforce_rolling_window(session_id)
        
        # Record memory update status in tracer
        if tracer:
            tracer.record("memory_updated", True)

    async def enforce_rolling_window(self, session_id: str):
        """Deletes any rows beyond the 3 most recent for this session."""
        if not session_id:
            return

        async with engine.connect() as conn:
            query = text("""
                DELETE FROM conversation_memory 
                WHERE session_id = :session_id 
                  AND id NOT IN (
                      SELECT id FROM conversation_memory 
                      WHERE session_id = :session_id 
                      ORDER BY created_at DESC 
                      LIMIT 3
                  )
            """)
            await conn.execute(query, {"session_id": session_id})
            await conn.commit()
