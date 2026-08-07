import networkx as nx
import logging
from typing import List, Dict, Any
from graph.graph_builder import GraphBuilder
from utils.logger import setup_logger

logger = setup_logger("graph_retriever", "retriever.log")

class GraphRetriever:
    """
    Traverses the heterogenous transaction network to discover
    multi-hop path trails and node-link structures.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder

    def find_shortest_path(self, source: str, target: str) -> List[List[Dict[str, Any]]]:
        """
        Finds top 3 shortest paths between source and target, including transaction and link edges.
        """
        if not self.builder.G.has_node(source) or not self.builder.G.has_node(target):
            return []
            
        try:
            # Collapse MultiGraph into simple undirected Graph to eliminate parallel edge combos
            undirected_view = nx.Graph(self.builder.G)
            
            # Direct BFS connectivity check
            if not nx.has_path(undirected_view, source, target):
                return []
                
            # Retrieve single shortest path (BFS) - guaranteed instant
            path = nx.shortest_path(undirected_view, source, target)
            
            resolved_paths = []
            steps = []
            for i in range(len(path) - 1):
                u, v = path[i], path[i+1]
                
                edges = self.builder.G.get_edge_data(u, v)
                if edges is None:
                    edges = self.builder.G.get_edge_data(v, u)
                    
                edge_details = []
                if edges:
                    for key, data in edges.items():
                        d = dict(data)
                        d["txn_id"] = key
                        edge_details.append(d)
                        
                steps.append({
                    "from": u,
                    "to": v,
                    "from_type": self.builder.G.nodes[u].get("type"),
                    "to_type": self.builder.G.nodes[v].get("type"),
                    "connections": edge_details
                })
            resolved_paths.append(steps)
            return resolved_paths
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            logger.error("Pathfinder exception: %s", str(e))
            return []

    def get_neighbors_at_hop(self, source: str, max_hops: int = 4) -> Dict[str, List[Dict[str, Any]]]:
        """
        Runs BFS from the source account up to max_hops to discover downstream fund flows.
        """
        results = {}
        if not self.builder.G.has_node(source):
            return results
            
        # Extract direct transaction graph representation
        tx_sub = nx.DiGraph()
        for u, v, key, data in self.builder.G.edges(data=True, keys=True):
            if data.get("type") == "TRANSFER":
                tx_sub.add_edge(u, v, amount=data["amount"], timestamp=data["timestamp"], txn_id=key)
                
        if not tx_sub.has_node(source):
            return results

        # Simple BFS with hop limits
        import collections
        queue = collections.deque([(source, 0)])
        visited = {source}
        
        while queue:
            node, depth = queue.popleft()
            if depth >= max_hops:
                continue
                
            for neighbor in tx_sub.successors(node):
                if neighbor not in visited:
                    visited.add(neighbor)
                    edge_data = tx_sub.get_edge_data(node, neighbor)
                    
                    hop_key = f"hop_{depth+1}"
                    if hop_key not in results:
                        results[hop_key] = []
                        
                    results[hop_key].append({
                        "account_id": neighbor,
                        "parent": node,
                        "amount": edge_data["amount"],
                        "timestamp": edge_data["timestamp"],
                        "txn_id": edge_data["txn_id"]
                    })
                    queue.append((neighbor, depth + 1))
        return results
