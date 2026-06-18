import time
from typing import Any, Dict, List, Optional
from app.models.schemas import ExplainabilityData

class ExplainabilityTracer:
    def __init__(self):
        # Holds the state of the 12 Explainability Fields
        self.trace: Dict[str, Any] = {
            "original_question": "",
            "memory_context": "No previous conversation history.",
            "intent_analysis": "",
            "routing_decision": "",
            "confidence_score": 0.0,
            "schema_retrieved": None,
            "sql_generated": None,
            "retrieved_chunks": None,
            "similarity_scores": None,
            "execution_time_ms": 0.0,
            "final_prompt_context": "",
            "memory_updated": False
        }
        self.start_time = time.perf_counter()

    def record(self, step_name: str, value: Any):
        """Records a step value in the trace object if it is a valid explainability field."""
        if step_name in self.trace:
            self.trace[step_name] = value
        else:
            # Handle key variations if needed
            pass

    def build(self) -> ExplainabilityData:
        """Computes the total elapsed time in milliseconds and returns the Pydantic ExplainabilityData model."""
        end_time = time.perf_counter()
        total_time_ms = (end_time - self.start_time) * 1000
        self.trace["execution_time_ms"] = round(total_time_ms, 2)
        return ExplainabilityData(**self.trace)
