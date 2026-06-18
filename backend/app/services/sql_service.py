import time
import json
import re
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from sqlalchemy import text
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.db import engine
from app.config import settings

@dataclass
class SQLResult:
    sql_query: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    summary: str
    schema_used: str
    execution_time_ms: float

class SQLService:
    def __init__(self):
        api_key = settings.GROQ_API_KEY
        self.llm = ChatGroq(
            groq_api_key=api_key,
            model_name="llama-3.3-70b-versatile",
            temperature=0.0
        )

    async def get_relevant_schema(self, question: str, tracer: Optional[Any] = None) -> str:
        """Queries the schema_cache table to find tables and columns relevant to the question."""
        words = re.findall(r'\b\w{3,}\b', question.lower())
        stop_words = {'the', 'and', 'for', 'you', 'with', 'from', 'query', 'show', 'list', 'find', 'get', 'what', 'many', 'much'}
        keywords = [w for w in words if w not in stop_words]

        if not keywords:
            keywords = ['sales', 'product', 'customer', 'employee']

        schema_rows = []
        async with engine.connect() as conn:
            for kw in keywords:
                query = text("""
                    SELECT table_name, column_name, data_type, description 
                    FROM schema_cache 
                    WHERE table_name ILIKE :kw 
                       OR column_name ILIKE :kw 
                       OR description ILIKE :kw
                """)
                res = await conn.execute(query, {"kw": f"%{kw}%"})
                schema_rows.extend(res.fetchall())

        if not schema_rows:
            async with engine.connect() as conn:
                res = await conn.execute(text("SELECT table_name, column_name, data_type, description FROM schema_cache LIMIT 50"))
                schema_rows = res.fetchall()

        seen = set()
        deduped_rows = []
        for row in schema_rows:
            key = (row[0], row[1])
            if key not in seen:
                seen.add(key)
                deduped_rows.append(row)

        tables = {}
        for row in deduped_rows:
            table_name = row[0]
            col_info = f"  - {row[1]} ({row[2]}): {row[3]}"
            if table_name not in tables:
                tables[table_name] = []
            tables[table_name].append(col_info)

        schema_parts = []
        for table_name, cols in tables.items():
            schema_parts.append(f"Table '{table_name}':\n" + "\n".join(cols))

        schema_context = "\n\n".join(schema_parts)
        
        # Record schema in tracer
        if tracer:
            tracer.record("schema_retrieved", schema_context)
            
        return schema_context

    async def generate_sql(self, question: str, schema_context: str, memory_context: str, tracer: Optional[Any] = None) -> str:
        """Calls Groq Llama to generate a PostgreSQL SELECT query."""
        system_prompt = """You are an expert PostgreSQL developer.
Your task is to write a valid, read-only PostgreSQL SELECT query that answers the user's question.
You MUST strictly follow the provided database schema context and join keys.

DATABASE SCHEMA CONTEXT:
{schema_context}

MEMORY CONTEXT:
{memory_context}

RULES:
1. The query MUST only use SELECT and WITH statements. Do NOT include markdown styling (no ```sql or ``` blocks). Do NOT add explanations, comments, or surrounding text.
2. The query MUST be read-only. You are STRICTLY FORBIDDEN from using: DROP, DELETE, INSERT, UPDATE, TRUNCATE, ALTER, CREATE, GRANT, REVOKE.
3. CRITICAL: Table and column names in PostgreSQL are case-sensitive if they contain uppercase letters. You MUST preserve their exact casing from the DATABASE SCHEMA CONTEXT by surrounding cased names in double quotes (e.g. p."ProductID", "SalesOrderDetail").
4. You MUST ONLY query tables that are explicitly listed in the DATABASE SCHEMA CONTEXT. Do NOT join or query any other tables (such as Person or Store) even if they are mentioned in column descriptions or foreign key comments.
5. Limit the query results to a maximum of 100 rows.

User Question: {question}
PostgreSQL SELECT Query:"""

        formatted_system = system_prompt.format(schema_context=schema_context, memory_context=memory_context, question=question)
        
        # Record prompt context in tracer
        if tracer:
            tracer.record("final_prompt_context", formatted_system)
        
        response = await self.llm.ainvoke([
            SystemMessage(content=formatted_system),
            HumanMessage(content=f"Generate SQL query for: {question}")
        ])

        sql_query = response.content.strip()
        if sql_query.startswith("```"):
            sql_query = re.sub(r"^```(?:sql)?\s*", "", sql_query)
            sql_query = re.sub(r"\s*```$", "", sql_query)
            
        sql_query = sql_query.strip()
        
        # Record generated SQL query in tracer
        if tracer:
            tracer.record("sql_generated", sql_query)
            
        return sql_query

    def validate_sql(self, query: str):
        """Validates that the SQL query is a read-only SELECT query and lacks dangerous keywords."""
        cleaned_query = query.strip().lower()
        if not (cleaned_query.startswith("select") or cleaned_query.startswith("with")):
            raise ValueError("Invalid SQL: Query must start with SELECT or WITH.")

        words = set(re.findall(r'\b\w+\b', cleaned_query))
        dangerous_keywords = {"drop", "delete", "insert", "update", "truncate", "alter", "create", "grant", "revoke"}
        
        intersection = words.intersection(dangerous_keywords)
        if intersection:
            raise ValueError(f"Security Violation: Dangerous keyword(s) {list(intersection)} detected in query.")

    async def execute_sql(self, query: str) -> List[Dict[str, Any]]:
        """Executes the validated SELECT query against the database, returning a list of dicts up to 100 rows."""
        async with engine.connect() as conn:
            res = await conn.execute(text(query))
            rows = res.fetchmany(100)
            keys = list(res.keys())
            return [dict(zip(keys, row)) for row in rows]

    async def summarize_results(self, question: str, results: List[Dict[str, Any]]) -> str:
        """Generates a natural language summary of the query results using Groq."""
        system_prompt = """You are an enterprise data analyst.
Review the following SQL query results (provided in JSON format) and provide a concise, direct, and professional answer to the user's question.
Do not discuss technical SQL or schema details unless relevant to the user.

User Question: {question}

Query Results:
{results_json}

Summary:"""
        
        results_json = json.dumps(results, default=str)
        formatted_prompt = system_prompt.format(question=question, results_json=results_json)

        response = await self.llm.ainvoke([
            HumanMessage(content=formatted_prompt)
        ])
        return response.content.strip()

    async def run(self, question: str, memory_context: str = "", tracer: Optional[Any] = None) -> SQLResult:
        """Orchestrates the entire SQL generation, validation, execution, and summarization pipeline."""
        start_time = time.time()
        
        schema_used = await self.get_relevant_schema(question, tracer)
        sql_query = await self.generate_sql(question, schema_used, memory_context, tracer)
        
        try:
            self.validate_sql(sql_query)
        except ValueError as e:
            execution_time_ms = (time.time() - start_time) * 1000
            return SQLResult(
                sql_query=sql_query,
                columns=[],
                rows=[],
                summary=f"SQL Validation Error: {e}",
                schema_used=schema_used,
                execution_time_ms=execution_time_ms
            )

        try:
            rows = await self.execute_sql(sql_query)
            columns = list(rows[0].keys()) if rows else []
        except Exception as e:
            execution_time_ms = (time.time() - start_time) * 1000
            return SQLResult(
                sql_query=sql_query,
                columns=[],
                rows=[],
                summary=f"Database Execution Error: {e}",
                schema_used=schema_used,
                execution_time_ms=execution_time_ms
            )

        summary = await self.summarize_results(question, rows)
        
        execution_time_ms = (time.time() - start_time) * 1000
        
        return SQLResult(
            sql_query=sql_query,
            columns=columns,
            rows=rows,
            summary=summary,
            schema_used=schema_used,
            execution_time_ms=execution_time_ms
        )
