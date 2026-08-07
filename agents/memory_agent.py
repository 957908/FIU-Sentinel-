import json
from typing import Optional, List, Dict, Any
from database.db_manager import DatabaseManager

class MemoryAgent:
    """
    Memory Agent: Manages long-term storage of investigation summaries and agent conversations.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def save_case_history(self, query: str, response: str, risk_score: float, confidence: float) -> None:
        self.db.log_investigation(query, response, risk_score, confidence)

    def fetch_recent_cases(self, limit: int = 15) -> List[Dict[str, Any]]:
        return self.db.fetch_investigation_history(limit)

    def retrieve_memory_value(self, key: str) -> Optional[Dict[str, Any]]:
        val = self.db.get_agent_memory(key)
        if val:
            try:
                return json.loads(val)
            except Exception:
                return None
        return None

    def store_memory_value(self, key: str, value: Any) -> None:
        self.db.save_agent_memory(key, json.dumps(value))
