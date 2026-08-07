from typing import Dict, Any, List
from database.db_manager import DatabaseManager
from llm.llm_manager import LLMManager

class EntityAgent:
    """
    Entity Agent: Normalizes and enriches node identities with categorization metadata.
    """
    def __init__(self, db_manager: DatabaseManager, llm_manager: LLMManager):
        self.db = db_manager
        self.llm = llm_manager

    def enrich_entity(self, entity_id: str) -> Dict[str, Any]:
        profile = self.db.get_entity_profile(entity_id)
        if not profile:
            return {"entity_id": entity_id, "status": "unresolved"}
            
        # Get historical transaction notes
        conn = self.db.get_connection()
        memos = []
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT note FROM transactions WHERE from_id = ? OR to_acct_id = ?", (entity_id, entity_id))
            memos = [row["note"] for row in cursor.fetchall() if row["note"]]
        except Exception:
            pass
        finally:
            conn.close()
            
        # Enrich
        enrichment = self.llm.enrich_entity_profile(profile.get("name", entity_id), memos)
        
        # Save updates to database
        self.db.update_entity_enrichment(
            entity_id=entity_id,
            name=profile.get("name"),
            entity_type=profile.get("entity_type"),
            risk_score=profile.get("risk_score", 0.0),
            confidence_score=profile.get("confidence_score", 1.0),
            enriched_info=enrichment
        )
        
        profile["enrichment"] = enrichment
        return profile
