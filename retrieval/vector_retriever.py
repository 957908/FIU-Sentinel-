import numpy as np
import hashlib
import logging
from typing import List, Dict, Any
from database.db_manager import DatabaseManager
from utils.logger import setup_logger
from utils.helpers import get_text_hash
import config

logger = setup_logger("vector_retriever", "retriever.log")

class VectorRetriever:
    """
    Translates text queries into vector representations and performs similarity
    queries over transaction narration memos.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.model = None
        self.in_memory_cache: Dict[str, np.ndarray] = {}
        self._initialize_model()

    def _initialize_model(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
            # Suppress sentence transformer logging
            logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
            self.model = SentenceTransformer(config.EMBEDDING_MODEL_NAME)
            logger.info("Local SentenceTransformer model '%s' loaded successfully.", config.EMBEDDING_MODEL_NAME)
        except Exception as e:
            logger.error("Failed to load local model: %s. Falling back to keyword search vectorizer.", str(e))
            self.model = None

    def get_embedding(self, text: str) -> np.ndarray:
        if not text:
            return np.zeros(384 if self.model else 128, dtype=np.float32)
            
        text_hash = get_text_hash(text)
        
        # 1. In-memory check
        if text_hash in self.in_memory_cache:
            return self.in_memory_cache[text_hash]
            
        # 2. SQLite check
        cached_blob = self.db.get_embedding_from_cache(text_hash)
        if cached_blob:
            embedding = np.frombuffer(cached_blob, dtype=np.float32)
            self.in_memory_cache[text_hash] = embedding
            return embedding

        # 3. Compute vector
        if self.model:
            try:
                embedding = self.model.encode(text, convert_to_numpy=True).astype(np.float32)
            except Exception as e:
                logger.error("Embedding generation failed: %s", str(e))
                embedding = self._fallback_vectorize(text)
        else:
            embedding = self._fallback_vectorize(text)

        # 4. Save caches
        self.in_memory_cache[text_hash] = embedding
        self.db.save_embedding_to_cache(text_hash, text, embedding.tobytes())
        return embedding

    def _fallback_vectorize(self, text: str) -> np.ndarray:
        """
        Creates a normalized pseudo-embedding vector using hash codes.
        """
        vec = np.zeros(128, dtype=np.float32)
        words = text.lower().split()
        if not words:
            return vec
        for word in words:
            idx = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16) % 128
            vec[idx] += 1.0
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec

    def retrieve_similar_transactions(self, query: str, threshold: float = config.SIMILARITY_THRESHOLD, limit: int = config.MAX_RETRIEVED_TXS) -> List[Dict[str, Any]]:
        """
        Optimized hybrid retrieval: Stage 1 filters candidate transactions using 
        token-based SQL LIKE search, then Stage 2 computes dense similarities.
        """
        # Parse search words (longer than 2 characters, ignoring common noise)
        words = [w.strip().lower() for w in query.split() if len(w.strip()) > 2 and w.lower() not in ["show", "the", "fund", "flow", "between", "account"]]
        
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        if words:
            # Stage 1: Fast SQL string matching candidate filter
            like_clauses = " OR ".join(["note LIKE ?" for _ in words])
            params = [f"%{w}%" for w in words]
            cursor.execute(
                f"SELECT txn_id, from_id, from_acct_name, to_acct_id, to_acct_name, amount, note, txn_timestamp, risk_score, risk_flags FROM transactions WHERE {like_clauses} LIMIT 500;",
                params
            )
        else:
            # Fallback candidate pool
            cursor.execute(
                "SELECT txn_id, from_id, from_acct_name, to_acct_id, to_acct_name, amount, note, txn_timestamp, risk_score, risk_flags FROM transactions ORDER BY txn_timestamp DESC LIMIT 200;"
            )
            
        columns = [col[0] for col in cursor.description]
        txs = [dict(zip(columns, row)) for row in cursor.fetchall()]
        conn.close()
        
        if not txs:
            return []
            
        # Stage 2: Calculate similarities only over candidate pool
        query_vector = self.get_embedding(query)
        scored = []
        for tx in txs:
            note = tx.get("note", "")
            if not note:
                continue
                
            note_vector = self.get_embedding(note)
            dot = np.dot(query_vector, note_vector)
            norm_q = np.linalg.norm(query_vector)
            norm_n = np.linalg.norm(note_vector)
            
            sim = 0.0
            if norm_q > 0 and norm_n > 0:
                sim = float(dot / (norm_q * norm_n))
                
            if sim >= threshold:
                tx_copy = dict(tx)
                tx_copy["similarity_score"] = sim
                scored.append(tx_copy)
                
        scored.sort(key=lambda x: x["similarity_score"], reverse=True)
        return scored[:limit]
