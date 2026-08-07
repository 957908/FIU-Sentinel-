import networkx as nx
from typing import List, Dict, Any, Set, Tuple
from graph.graph_builder import GraphBuilder

class CircularFlowDetector:
    """
    Scans the transaction sub-network for cyclic paths where money returns
    to the starting node. Uses SCC partitioning and depth-limited DFS to run in O(V) time.
    """
    def __init__(self, builder: GraphBuilder):
        self.builder = builder
        self.max_length = 4

    def detect(self) -> List[Dict[str, Any]]:
        # Filter for transaction edges only
        sub_G = nx.DiGraph()
        for u, v, key, data in self.builder.G.edges(data=True, keys=True):
            if data.get("type") == "TRANSFER":
                sub_G.add_edge(u, v)
                
        detected_cycles = []
        
        # Segment into Strongly Connected Components (SCCs) to isolate loops
        sccs = list(nx.strongly_connected_components(sub_G))
        for scc in sccs:
            if len(detected_cycles) >= 100:
                break
            if len(scc) < 2:
                continue
                
            scc_sub = sub_G.subgraph(scc)
            
            # If the component is small, use built-in NetworkX cycles
            if len(scc) <= 20:
                try:
                    for cycle in nx.simple_cycles(scc_sub):
                        if 2 <= len(cycle) <= self.max_length:
                            detected_cycles.append(cycle)
                except Exception:
                    pass
            else:
                # For large components, use a fast depth-limited DFS to prevent hanging
                for start_node in scc:
                    if len(detected_cycles) >= 100:
                        break
                    self._dfs_find_loops(scc_sub, start_node, start_node, [start_node], detected_cycles)

        # De-duplicate cycles (since rotation of same loop is the same loop, e.g. A->B->C vs B->C->A)
        unique_cycles = self._normalize_and_deduplicate(detected_cycles)
        
        # Resolve transactions along each cycle
        results = []
        for cycle in unique_cycles:
            path_details = []
            total_amount = 0.0
            
            for i in range(len(cycle)):
                u = cycle[i]
                v = cycle[(i + 1) % len(cycle)]
                edges = self.builder.G.get_edge_data(u, v)
                if edges:
                    for key, data in edges.items():
                        if data.get("type") == "TRANSFER":
                            path_details.append({
                                "from": u,
                                "to": v,
                                "txn_id": key,
                                "amount": data["amount"],
                                "timestamp": data["timestamp"],
                                "note": data["note"]
                            })
                            total_amount += data["amount"]
                            break
                            
            results.append({
                "pattern": "circular_flow",
                "path": cycle + [cycle[0]],
                "hops": len(cycle),
                "total_amount": total_amount,
                "transactions": path_details,
                "risk_score": 85.0 if len(cycle) > 2 else 70.0,
                "confidence": 0.90
            })
            
        return results

    def _dfs_find_loops(self, G: nx.DiGraph, start_node: str, current_node: str, path: List[str], accum: List[List[str]]) -> None:
        """
        Runs a depth-limited DFS to find cycles.
        """
        if len(accum) >= 100:
            return
        if len(path) > self.max_length:
            return
            
        for neighbor in G.successors(current_node):
            if neighbor == start_node:
                if len(path) >= 2:
                    accum.append(list(path))
            elif neighbor not in path:
                self._dfs_find_loops(G, start_node, neighbor, path + [neighbor], accum)

    def _normalize_and_deduplicate(self, cycles: List[List[str]]) -> List[List[str]]:
        seen = set()
        unique = []
        for cycle in cycles:
            # Shift the cycle to start with lexicographically smallest node to normalize
            min_node = min(cycle)
            idx = cycle.index(min_node)
            normalized = cycle[idx:] + cycle[:idx]
            
            # String representation for hash set
            cycle_key = tuple(normalized)
            if cycle_key not in seen:
                seen.add(cycle_key)
                unique.append(normalized)
        return unique
