import json
import re
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.config import settings

@dataclass
class RouteDecision:
    route: str  # "SQL", "RAG", or "HYBRID"
    confidence: float
    reasoning: str
    intent_summary: str

class RouterService:
    def __init__(self):
        api_key = settings.GROQ_API_KEY
        self.llm = ChatGroq(
            groq_api_key=api_key,
            model_name="llama-3.3-70b-versatile",
            temperature=0.0
        )

    def _format_memory(self, history: Optional[List[Dict[str, Any]]]) -> str:
        """Formats the last 3 items from conversation history as context."""
        if not history:
            return "No previous conversation history."
        
        recent_history = history[-3:]
        formatted = []
        for msg in recent_history:
            role = msg.get("role", "user").capitalize()
            content = msg.get("content", "")
            formatted.append(f"{role}: {content}")
        return "\n".join(formatted)

    def _parse_decision(self, response_text: str, default_query: str) -> RouteDecision:
        """Helper to sanitize and parse JSON response from the LLM."""
        try:
            cleaned_text = response_text.strip()
            match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned_text, re.DOTALL)
            if match:
                cleaned_text = match.group(1)
            else:
                start = cleaned_text.find("{")
                end = cleaned_text.rfind("}")
                if start != -1 and end != -1:
                    cleaned_text = cleaned_text[start:end+1]
            
            data = json.loads(cleaned_text)
            
            route = str(data.get("route", "RAG")).upper()
            if route not in ["SQL", "RAG", "HYBRID"]:
                route = "RAG"
                
            try:
                confidence = float(data.get("confidence", 1.0))
            except (ValueError, TypeError):
                confidence = 1.0
                
            reasoning = str(data.get("reasoning", "Semantic routing based on query matching."))
            intent_summary = str(data.get("intent_summary", default_query))
            
            return RouteDecision(
                route=route,
                confidence=confidence,
                reasoning=reasoning,
                intent_summary=intent_summary
            )
        except Exception as e:
            print(f"Error parsing router decision JSON: {e}. Raw response: {response_text}")
            return RouteDecision(
                route="RAG",
                confidence=0.5,
                reasoning="JSON parsing failed. Defaulted to RAG.",
                intent_summary=default_query
            )

    async def route_query(self, question: str, history: Optional[List[Dict[str, Any]]] = None, tracer: Optional[Any] = None) -> RouteDecision:
        """Determines the routing decision (SQL, RAG, or HYBRID) for a question, logging steps to tracer."""
        memory_context = self._format_memory(history)
        
        # Record initial parameters in the explainability tracer
        if tracer:
            tracer.record("original_question", question)
            tracer.record("memory_context", memory_context)
        
        system_prompt = """You are an AI query router for an enterprise knowledge and database copilot.
Your task is to analyze the user's question, review the context/history, and select the best route:
1. "SQL": For quantitative questions requiring transactional/structured data from the AdventureWorks database.
2. "RAG": For qualitative, corporate policy, workflow, and culture questions requiring search in the GitLab Handbook.
3. "HYBRID": For questions requiring a mix of both.

You MUST return a JSON object with EXACTLY the following structure:
{
  "route": "SQL" | "RAG" | "HYBRID",
  "confidence": 0.0 to 1.0,
  "reasoning": "Brief explanation of route selection",
  "intent_summary": "One-sentence summary of the user's question goal"
}"""

        human_prompt = f"""Memory Context (Last 3 messages):
{memory_context}

User Question:
{question}

Route Decision JSON:"""

        try:
            response = await self.llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ])
            decision = self._parse_decision(response.content, question)
        except Exception as e:
            print(f"Error calling RouterService: {e}")
            decision = RouteDecision(
                route="RAG",
                confidence=0.5,
                reasoning=f"Router LLM execution failed: {e}. Defaulted to RAG.",
                intent_summary=question
            )

        # Record decision findings in the explainability tracer
        if tracer:
            tracer.record("intent_analysis", decision.reasoning)
            tracer.record("routing_decision", f"{decision.route} (Confidence: {decision.confidence:.2f})")
            tracer.record("confidence_score", decision.confidence)

        return decision
