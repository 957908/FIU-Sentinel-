import sqlite3
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from utils.logger import setup_logger
import config

logger = setup_logger("db_manager", "db.log")

class DatabaseManager:
    """
    Manages SQLite connection pooling, WAL setup, transactional reads/writes,
    and auditing tables for compliance histories and agent memory.
    """
    def __init__(self, db_path: str = str(config.DB_PATH)):
        self.db_path = db_path
        self._initialize_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize_db(self) -> None:
        """
        Executes schema.sql if database is not initialized.
        """
        conn = self.get_connection()
        try:
            # Try reading schema path from file
            schema_file = config.SCHEMA_PATH
            if schema_file.exists():
                with open(schema_file, "r") as f:
                    schema_sql = f.read()
                with conn:
                    conn.executescript(schema_sql)
                logger.info("Database initialized using schema.sql at: %s", self.db_path)
            else:
                logger.error("schema.sql not found at %s. Falling back to inline setup.", schema_file)
        except Exception as e:
            logger.critical("Failed to initialize database: %s", str(e))
            raise e
        finally:
            conn.close()

    def insert_transaction(self, tx: Dict[str, Any]) -> bool:
        conn = self.get_connection()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO transactions (
                        txn_id, from_id, from_acct_name, from_acct_bal, to_acct_id, to_acct_name,
                        amount, channel, device_id, ip_address, location, note, txn_timestamp, system_timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(txn_id) DO NOTHING
                    """,
                    (
                        tx.get("txn_id"),
                        tx.get("from_id"),
                        tx.get("from_acct_name"),
                        tx.get("from_acct_bal"),
                        tx.get("to_acct_id"),
                        tx.get("to_acct_name"),
                        tx.get("amount"),
                        tx.get("channel"),
                        tx.get("device_id"),
                        tx.get("ip_address"),
                        tx.get("location"),
                        tx.get("note"),
                        tx.get("txn_timestamp"),
                        tx.get("system_timestamp")
                    )
                )
            return True
        except Exception as e:
            logger.error("Error inserting transaction %s: %s", tx.get("txn_id"), str(e))
            return False
        finally:
            conn.close()

    def insert_transactions_batch(self, txs: List[Dict[str, Any]]) -> int:
        conn = self.get_connection()
        inserted = 0
        try:
            with conn:
                cursor = conn.cursor()
                for tx in txs:
                    cursor.execute(
                        """
                        INSERT OR IGNORE INTO transactions (
                            txn_id, from_id, from_acct_name, from_acct_bal, to_acct_id, to_acct_name,
                            amount, channel, device_id, ip_address, location, note, txn_timestamp, system_timestamp
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            tx.get("txn_id"),
                            tx.get("from_id"),
                            tx.get("from_acct_name"),
                            tx.get("from_acct_bal"),
                            tx.get("to_acct_id"),
                            tx.get("to_acct_name"),
                            tx.get("amount"),
                            tx.get("channel"),
                            tx.get("device_id"),
                            tx.get("ip_address"),
                            tx.get("location"),
                            tx.get("note"),
                            tx.get("txn_timestamp"),
                            tx.get("system_timestamp")
                        )
                    )
                    if cursor.rowcount > 0:
                        inserted += 1
            return inserted
        except Exception as e:
            logger.error("Error batch inserting transactions: %s", str(e))
            return 0
        finally:
            conn.close()

    def fetch_all_transactions(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions ORDER BY txn_timestamp DESC")
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def fetch_recent_transactions(self, limit: int = 100) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions ORDER BY txn_timestamp DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_entity_enrichment(self, entity_id: str, name: str, entity_type: str, risk_score: float, confidence_score: float, enriched_info: Dict[str, Any]) -> None:
        conn = self.get_connection()
        now = datetime.now().isoformat()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO entities (entity_id, name, entity_type, risk_score, confidence_score, enriched_info, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(entity_id) DO UPDATE SET
                        name=excluded.name,
                        entity_type=excluded.entity_type,
                        risk_score=excluded.risk_score,
                        confidence_score=excluded.confidence_score,
                        enriched_info=excluded.enriched_info,
                        updated_at=excluded.updated_at
                    """,
                    (entity_id, name, entity_type, risk_score, confidence_score, json.dumps(enriched_info), now)
                )
        finally:
            conn.close()

    def add_entity_relationship(self, entity_id: str, rel_type: str, rel_value: str, confidence: float = 1.0) -> None:
        if not rel_value or rel_value.strip() == "":
            return
        conn = self.get_connection()
        now = datetime.now().isoformat()
        try:
            with conn:
                # Ensure entity node shell exists
                conn.execute(
                    """
                    INSERT INTO entities (entity_id, name, entity_type, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(entity_id) DO NOTHING
                    """,
                    (entity_id, entity_id, "customer" if entity_id.startswith("CUST-") else "external", now)
                )
                conn.execute(
                    """
                    INSERT INTO entity_relationships (entity_id, rel_type, rel_value, confidence, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(entity_id, rel_type, rel_value) DO UPDATE SET
                        confidence=excluded.confidence,
                        updated_at=excluded.updated_at
                    """,
                    (entity_id, rel_type, rel_value, confidence, now)
                )
        except Exception as e:
            logger.error("Failed to add relationship: %s", str(e))
        finally:
            conn.close()

    def get_entity_profile(self, entity_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM entities WHERE entity_id = ?", (entity_id,))
            row = cursor.fetchone()
            if not row:
                return None
            profile = dict(row)
            
            # Fetch relationships
            cursor.execute("SELECT rel_type, rel_value, confidence FROM entity_relationships WHERE entity_id = ?", (entity_id,))
            relationships = {}
            for rel in cursor.fetchall():
                rel_type = rel["rel_type"]
                if rel_type not in relationships:
                    relationships[rel_type] = []
                relationships[rel_type].append({"value": rel["rel_value"], "confidence": rel["confidence"]})
            
            profile["relationships"] = relationships
            return profile
        finally:
            conn.close()

    # Embedding Cache methods
    def get_embedding_from_cache(self, text_hash: str) -> Optional[bytes]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT embedding FROM embedding_cache WHERE text_hash = ?", (text_hash,))
            row = cursor.fetchone()
            return row["embedding"] if row else None
        finally:
            conn.close()

    def save_embedding_to_cache(self, text_hash: str, text: str, embedding: bytes) -> None:
        conn = self.get_connection()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO embedding_cache (text_hash, text, embedding) VALUES (?, ?, ?) ON CONFLICT(text_hash) DO NOTHING",
                    (text_hash, text, embedding)
                )
        finally:
            conn.close()

    # Compliance Risk Alerts methods
    def log_risk_alert(self, entity_id: str, rule_name: str, severity: str, risk_score: float, confidence: float, description: str) -> None:
        conn = self.get_connection()
        now = datetime.now().isoformat()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO risk_alerts (entity_id, rule_name, severity, risk_score, confidence, description, detected_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (entity_id, rule_name, severity, risk_score, confidence, description, now)
                )
        except Exception as e:
            logger.error("Failed to log alert: %s", str(e))
        finally:
            conn.close()

    def fetch_all_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM risk_alerts ORDER BY detected_at DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    # Investigation History logs
    def log_investigation(self, query: str, response: str, risk_score: float, confidence: float) -> None:
        conn = self.get_connection()
        now = datetime.now().isoformat()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO investigation_history (query, response, risk_score, confidence, investigated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (query, response, risk_score, confidence, now)
                )
        finally:
            conn.close()

    def fetch_investigation_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM investigation_history ORDER BY investigated_at DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    # Agent Memory methods
    def get_agent_memory(self, key: str) -> Optional[str]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT memory_val FROM agent_memory WHERE memory_key = ?", (key,))
            row = cursor.fetchone()
            return row["memory_val"] if row else None
        finally:
            conn.close()

    def save_agent_memory(self, key: str, value: str) -> None:
        conn = self.get_connection()
        now = datetime.now().isoformat()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO agent_memory (memory_key, memory_val, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(memory_key) DO UPDATE SET memory_val=excluded.memory_val, updated_at=excluded.updated_at
                    """,
                    (key, value, now)
                )
        finally:
            conn.close()
