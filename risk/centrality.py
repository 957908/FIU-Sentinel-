import networkx as nx
from typing import Dict, Any, List
from graph.graph_builder import GraphBuilder

class CentralityAnalyzer:
    """
    Computes NetworkX graph centrality metrics to find key intermediate nodes.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder

    def analyze_node_centrality(self, account_id: str) -> Dict[str, Any]:
        """
        Calculates centralities for a target account.
        """
        metrics = {
            "is_central": False,
            "pagerank": 0.0,
            "degree_centrality": 0.0,
            "betweenness_centrality": 0.0,
            "explanation": ""
        }
        
        # Build transaction directed graph subgraph for topological measures
        tx_sub = nx.DiGraph()
        for u, v, key, data in self.builder.G.edges(data=True, keys=True):
            if data.get("type") == "TRANSFER":
                tx_sub.add_edge(u, v)
                
        if not tx_sub.has_node(account_id):
            return metrics
            
        try:
            # 1. PageRank
            pr = nx.pagerank(tx_sub)
            pr_val = pr.get(account_id, 0.0)
            metrics["pagerank"] = pr_val
            
            # 2. Degree Centrality
            deg = nx.degree_centrality(tx_sub)
            metrics["degree_centrality"] = deg.get(account_id, 0.0)
            
            # 3. Betweenness Centrality
            bet = nx.betweenness_centrality(tx_sub)
            metrics["betweenness_centrality"] = bet.get(account_id, 0.0)
            
            # Threshold evaluation: 3x average PageRank
            avg_pr = 1.0 / max(1, len(tx_sub.nodes))
            if pr_val > avg_pr * 3.0:
                metrics["is_central"] = True
                metrics["explanation"] = (
                    f"Account exhibits high network centrality (PageRank: {pr_val:.4f}), "
                    f"making it a key intermediary node in transaction trails."
                )
        except Exception:
            pass
            
        return metrics
