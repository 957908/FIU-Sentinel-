from typing import Dict, Any, List
from retrieval.graph_retriever import GraphRetriever

class GraphAgent:
    """
    Graph Agent: Executes graph queries, extracts topological connections, and hop mappings.
    """
    def __init__(self, retriever: GraphRetriever):
        self.retriever = retriever

    def retrieve_graph_evidence(self, source: str, target: str) -> Dict[str, Any]:
        paths = self.retriever.find_shortest_path(source, target)
        hops_flow = self.retriever.get_neighbors_at_hop(source, max_hops=4)
        
        return {
            "paths": paths,
            "hops_flow": hops_flow
        }
