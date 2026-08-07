import queue
import threading
import json
import time
from typing import Optional, List, Dict, Any
from utils.logger import setup_logger
from database.db_manager import DatabaseManager
from ingestion.stream_listener import StreamListener
from ingestion.entity_parser import EntityParser
import config

logger = setup_logger("ingest_service", "ingest.log")

class IngestionService:
    """
    Coordinates the multi-threaded Ingestion Pipeline:
    StreamListener (Producer) -> queue.Queue -> Consumer -> DatabaseManager.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.queue = queue.Queue(maxsize=config.QUEUE_MAX_SIZE)
        self.listener = StreamListener(self.queue)
        self.parser = EntityParser()
        self.running = False
        
        self.producer_thread: Optional[threading.Thread] = None
        self.consumer_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            if self.running:
                logger.warning("Ingestion pipeline already running.")
                return
            self.running = True
            
            # Start Listener (Producer Thread)
            self.producer_thread = threading.Thread(
                target=self.listener.start_listening, 
                name="StreamProducer", 
                daemon=True
            )
            self.producer_thread.start()
            
            # Start Consumer (Consumer Thread)
            self.consumer_thread = threading.Thread(
                target=self._consume_queue, 
                name="StreamConsumer", 
                daemon=True
            )
            self.consumer_thread.start()
            logger.info("Multi-threaded Ingestion Pipeline initialized and started.")

    def stop(self) -> None:
        with self._lock:
            if not self.running:
                logger.warning("Ingestion pipeline is not running.")
                return
            self.running = False
            
            self.listener.stop_listening()
            
            logger.info("Ingestion threads stopping...")
            if self.producer_thread:
                self.producer_thread.join(timeout=2.0)
            if self.consumer_thread:
                self.consumer_thread.join(timeout=2.0)
                
            self.producer_thread = None
            self.consumer_thread = None
            logger.info("Ingestion Pipeline safely stopped.")

    def _consume_queue(self) -> None:
        while self.running:
            try:
                # Wait for queue lines
                line_str = self.queue.get(block=True, timeout=1.0)
                tx_data = json.loads(line_str)
                self._process_record(tx_data)
                self.queue.task_done()
            except queue.Empty:
                continue
            except json.JSONDecodeError:
                logger.error("Failed to decode queue item as JSON.")
            except Exception as e:
                logger.error("Consumer thread exception: %s", str(e))

    def _process_record(self, tx: Dict[str, Any]) -> None:
        # Save raw transaction
        self.db.insert_transaction(tx)
        
        from_id = tx.get("from_id")
        to_id = tx.get("to_acct_id")
        if not from_id or not to_id:
            return
            
        # Update normalized profile nodes
        from_type = "customer" if from_id.startswith("CUST-") else "external"
        to_type = "customer" if to_id.startswith("CUST-") else "external"
        
        self.db.update_entity_enrichment(
            entity_id=from_id,
            name=tx.get("from_acct_name", from_id),
            entity_type=from_type,
            risk_score=0.0,
            confidence_score=1.0,
            enriched_info={"last_bal": tx.get("from_acct_bal")}
        )
        
        self.db.update_entity_enrichment(
            entity_id=to_id,
            name=tx.get("to_acct_name", to_id),
            entity_type=to_type,
            risk_score=0.0,
            confidence_score=1.0,
            enriched_info={}
        )

        # Direct topological associations
        dev = tx.get("device_id")
        ip = tx.get("ip_address")
        loc = tx.get("location")
        
        if dev:
            self.db.add_entity_relationship(from_id, "device", dev, confidence=1.0)
        if ip:
            self.db.add_entity_relationship(from_id, "ip", ip, confidence=1.0)
        if loc:
            self.db.add_entity_relationship(from_id, "location", loc, confidence=1.0)

        # Regex entities extraction from notes
        note = tx.get("note", "")
        if note:
            extracted = self.parser.parse_memo(note)
            for email in extracted["email"]:
                self.db.add_entity_relationship(from_id, "email", email, confidence=0.8)
                self.db.add_entity_relationship(to_id, "email", email, confidence=0.8)
            for phone in extracted["phone"]:
                self.db.add_entity_relationship(from_id, "phone", phone, confidence=0.7)
                self.db.add_entity_relationship(to_id, "phone", phone, confidence=0.7)
            for upi in extracted["upi"]:
                self.db.add_entity_relationship(from_id, "upi", upi, confidence=0.9)
                self.db.add_entity_relationship(to_id, "upi", upi, confidence=0.9)
            for card in extracted["card"]:
                self.db.add_entity_relationship(from_id, "card", card, confidence=0.85)
                self.db.add_entity_relationship(to_id, "card", card, confidence=0.85)
            for wallet in extracted["wallet"]:
                self.db.add_entity_relationship(from_id, "wallet", wallet, confidence=0.95)
                self.db.add_entity_relationship(to_id, "wallet", wallet, confidence=0.95)
            for merchant in extracted["merchant"]:
                self.db.add_entity_relationship(to_id, "merchant", merchant, confidence=0.75)
            for org in extracted["org"]:
                self.db.add_entity_relationship(from_id, "org", org, confidence=0.8)
                self.db.add_entity_relationship(to_id, "org", org, confidence=0.8)
