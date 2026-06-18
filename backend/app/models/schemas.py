from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Unique session identifier for memory state persistence")
    question: str = Field(description="The user's query text")
    history: Optional[List[Dict[str, Any]]] = Field(default=None, description="List of previous messages in the chat session")

class ExplainabilityData(BaseModel):
    original_question: str = Field(description="1. Exact text of what the user asked")
    memory_context: str = Field(description="2. The 3 prior interactions injected as context")
    intent_analysis: str = Field(description="3. The router's reasoning about the question type")
    routing_decision: str = Field(description="4. SQL / RAG / HYBRID + confidence score")
    confidence_score: float = Field(description="5. Float 0.0-1.0 from the router")
    schema_retrieved: Optional[str] = Field(default=None, description="6. Which DB tables/columns were pulled for SQL")
    sql_generated: Optional[str] = Field(default=None, description="7. The exact SQL query generated (if SQL route)")
    retrieved_chunks: Optional[List[str]] = Field(default=None, description="8. Document chunks used for RAG answer")
    similarity_scores: Optional[List[float]] = Field(default=None, description="9. Cosine similarity score per retrieved chunk")
    execution_time_ms: float = Field(description="10. End-to-end time in milliseconds")
    final_prompt_context: str = Field(description="11. The complete prompt sent to Groq for generation")
    memory_updated: bool = Field(description="12. Whether this interaction was saved to memory")

class ChatResponse(BaseModel):
    answer: str = Field(description="The final synthesized answer generated for the user")
    route: str = Field(description="The pipeline path taken (e.g., RAG, SQL, Chat)")
    sql_query: Optional[str] = Field(default=None, description="The SQL query that was generated and executed, if SQL route")
    retrieved_chunks: Optional[List[Dict[str, Any]]] = Field(default=None, description="The vector chunks retrieved from the knowledgebase, if RAG route")
    sql_result: Optional[Dict[str, Any]] = Field(default=None, description="The query, columns, and rows results from the SQL database execution")
    rag_chunks: Optional[List[Dict[str, Any]]] = Field(default=None, description="The retrieved chunks, sources, and similarity scores from RAG search")
    explainability: ExplainabilityData = Field(description="The complete 12-step pipeline explainability logs")
    execution_time_ms: float = Field(description="The latency of the server-side pipeline execution in milliseconds")
