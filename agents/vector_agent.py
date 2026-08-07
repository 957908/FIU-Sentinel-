from typing import List, Dict, Any
from retrieval.vector_retriever import VectorRetriever

class VectorAgent:
    """
    Vector Agent: Resolves transaction note context using semantic searches.
    """
    def __init__(self, retriever: VectorRetriever):
        self.retriever = retriever

    def retrieve_memos(self, query: str) -> List[Dict[str, Any]]:
        return self.retriever.retrieve_similar_transactions(query)
