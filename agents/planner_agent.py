import re
from typing import Dict, Any

class PlannerAgent:
    """
    Planner Agent: Analyzes the investigator's query intent, extracts account identifiers,
    and returns an execution plan to coordinate downstream agents.
    """
    def plan(self, query: str) -> Dict[str, Any]:
        q = query.lower()
        
        # Regex to locate target nodes (e.g. CUST-XXXXX or EXT-XXXXX)
        accts = re.findall(r"\b(?:CUST|EXT)-\d+\b", query, re.IGNORECASE)
        accts = [a.upper() for a in accts]
        
        plan_dict = {
            "query": query,
            "requires_graph": False,
            "requires_vector": False,
            "requires_risk": False,
            "requires_timeline": False,
            "source_acct": None,
            "target_acct": None,
            "search_term": None
        }

        if len(accts) >= 2:
            plan_dict["requires_graph"] = True
            plan_dict["source_acct"] = accts[0]
            plan_dict["target_acct"] = accts[1]
        elif len(accts) == 1:
            plan_dict["source_acct"] = accts[0]
            plan_dict["requires_risk"] = True
            plan_dict["requires_timeline"] = True
            
        if any(x in q for x in ["flow", "path", "hop", "between", "connect", "shortest"]):
            plan_dict["requires_graph"] = True
            
        if any(x in q for x in ["structuring", "circular", "loop", "risk", "anomaly", "fraud", "fan"]):
            plan_dict["requires_risk"] = True
            
        if any(x in q for x in ["timeline", "chronology", "history", "when", "sequencing"]):
            plan_dict["requires_timeline"] = True

        # Semantic keywords mapping
        keywords = ["consulting", "invoice", "pizza", "subscription", "purchase", "car wash", "trip", "rent", "ticket", "bill", "veterinary"]
        for kw in keywords:
            if kw in q:
                plan_dict["requires_vector"] = True
                plan_dict["search_term"] = kw
                break
                
        if "search" in q or "find" in q or "note" in q or "memo" in q:
            plan_dict["requires_vector"] = True
            plan_dict["search_term"] = query
            
        return plan_dict
