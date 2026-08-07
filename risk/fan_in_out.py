from typing import List, Dict, Any
from graph.graph_builder import GraphBuilder

class FanInOutDetector:
    """
    Detects high-volume consolidation hubs (Fan-In) and distribution hubs (Fan-Out).
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder
        self.in_threshold = 5
        self.out_threshold = 5

    def detect(self) -> List[Dict[str, Any]]:
        detected = []
        accounts = [n for n, attr in self.builder.G.nodes(data=True) if attr.get("type") == "account"]
        
        for acct in accounts:
            in_edges = [self.builder.G.get_edge_data(u, v) for u, v in self.builder.G.in_edges(acct)]
            out_edges = [self.builder.G.get_edge_data(u, v) for u, v in self.builder.G.out_edges(acct)]
            
            in_tx_count = sum(1 for e in in_edges for k, d in e.items() if d.get("type") == "TRANSFER")
            out_tx_count = sum(1 for e in out_edges for k, d in e.items() if d.get("type") == "TRANSFER")
            
            # Fan-In (Aggregation point)
            if in_tx_count >= self.in_threshold:
                unique_senders = len(set(u for u, v in self.builder.G.in_edges(acct)))
                if unique_senders >= 3:
                    detected.append({
                        "pattern": "fan_in",
                        "account_id": acct,
                        "tx_count": in_tx_count,
                        "unique_senders": unique_senders,
                        "risk_score": 75.0,
                        "confidence": 0.80,
                        "explanation": f"Account {acct} acts as an aggregation hub, consolidating {in_tx_count} transfers from {unique_senders} unique entities."
                    })
                    
            # Fan-Out (Distribution point)
            if out_tx_count >= self.out_threshold:
                unique_receivers = len(set(v for u, v in self.builder.G.out_edges(acct)))
                if unique_receivers >= 3:
                    detected.append({
                        "pattern": "fan_out",
                        "account_id": acct,
                        "tx_count": out_tx_count,
                        "unique_receivers": unique_receivers,
                        "risk_score": 80.0,
                        "confidence": 0.85,
                        "explanation": f"Account {acct} acts as a distribution hub, dispersing {out_tx_count} transfers to {unique_receivers} unique entities."
                    })
        return detected
