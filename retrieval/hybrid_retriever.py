from typing import Dict, Any, List, Optional
from retrieval.graph_retriever import GraphRetriever
from retrieval.vector_retriever import VectorRetriever
from risk.scoring import RiskScorer

class HybridRetriever:
    """
    Combines Knowledge Graph structural traversals and semantic NLP
    notes search to supply a consolidated evidence context for the agent loop.
    """
    def __init__(self, graph_retriever: GraphRetriever, vector_retriever: VectorRetriever, risk_scorer: RiskScorer):
        self.graph = graph_retriever
        self.vector = vector_retriever
        self.risk = risk_scorer

    def retrieve_context(self, query: str, source_acct: Optional[str] = None, target_acct: Optional[str] = None) -> Dict[str, Any]:
        """
        Gathers multi-modal evidence.
        """
        evidence = {
            "graph_evidence": {},
            "vector_evidence": [],
            "risk_profile": {},
            "timeline": []
        }
        
        # 1. Structural graph paths
        if source_acct and target_acct:
            evidence["graph_evidence"] = {
                "source": source_acct,
                "target": target_acct,
                "paths": self.graph.find_shortest_path(source_acct, target_acct)
            }
            
        # 2. Semantic vectors search
        evidence["vector_evidence"] = self.vector.retrieve_similar_transactions(query)
        
        # 3. Target risk profiles and transaction chronology
        eval_node = source_acct or target_acct
        if eval_node:
            evidence["risk_profile"] = self.risk.calculate_score(eval_node)
            
            # Fetch direct timeline sequence
            all_txs = self.graph.builder.db.fetch_all_transactions()
            related = []
            for tx in all_txs:
                if tx["from_id"] == eval_node or tx["to_acct_id"] == eval_node:
                    related.append({
                        "txn_id": tx["txn_id"],
                        "from": tx["from_id"],
                        "to": tx["to_acct_id"],
                        "amount": tx["amount"],
                        "timestamp": tx["txn_timestamp"],
                        "direction": "OUT" if tx["from_id"] == eval_node else "IN",
                        "note": tx["note"]
                    })
            related.sort(key=lambda x: x["timestamp"])
            evidence["timeline"] = related
            
        return evidence
