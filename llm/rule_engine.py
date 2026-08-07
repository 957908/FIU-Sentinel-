import re
from typing import Dict, Any, List

class LocalRuleEngine:
    """
    Offline heuristics to resolve entity classification, business categories,
    and fraud warning flags from transaction logs.
    """
    def __init__(self):
        self.categories = {
            "invoice": "Business consulting or contractor pay",
            "bill": "Utilities/Veterinary/Medical billing",
            "pizza": "Leisure/Restaurant purchases",
            "subscription": "Recurring membership fees",
            "concert": "Entertainment ticket purchases",
            "wash": "Personal care/Auto clean share",
            "trip": "Travel/Weekend lodging splits",
            "rent": "Housing/Corporate real estate lease"
        }

    def enrich_entity_heuristics(self, name: str, memo_notes: List[str]) -> Dict[str, Any]:
        """
        Classifies profile metadata based on transaction ledger text.
        """
        resolved_category = "Miscellaneous Peer-to-Peer"
        indicators = []
        
        # Categorize using historical memos
        combined_text = " ".join(memo_notes).lower()
        for key, desc in self.categories.items():
            if key in combined_text:
                resolved_category = desc
                break

        # Flag structural patterns
        if len(memo_notes) >= 3:
            indicators.append("HIGH_VELOCITY_TRANSFERS")
            
        # Detect layering triggers in memos
        if "reimburse" in combined_text or "refund" in combined_text or "transfer" in combined_text:
            indicators.append("POTENTIAL_LAYERING_ACTIVITY")
            
        return {
            "category": resolved_category,
            "risk_indicators": indicators,
            "manual_audit_required": len(indicators) > 1
        }
