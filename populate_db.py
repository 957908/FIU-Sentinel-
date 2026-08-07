import time
import logging
from database.db_manager import DatabaseManager
from ingestion.ingest import IngestionService
from graph.graph_builder import GraphBuilder
from graph.graph_export import GraphExporter
from risk.scoring import RiskScorer
import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("populate_db")

def main():
    db = DatabaseManager()
    ingest = IngestionService(db)
    
    logger.info("Starting modular ingestion service pipeline...")
    ingest.start()
    
    logger.info("Ingesting streaming transactions from feed for 25 seconds...")
    time.sleep(25.0)
    
    logger.info("Stopping modular ingestion service...")
    ingest.stop()
    
    # Run graph builder and scoring
    logger.info("Building heterogeneous Knowledge Graph from DB...")
    builder = GraphBuilder(db)
    scorer = RiskScorer(builder)
    exporter = GraphExporter(builder)
    
    # Retrieve DB metrics
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM transactions")
    tx_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM entities")
    entity_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM entity_relationships")
    rel_count = cursor.fetchone()[0]
    conn.close()
    
    logger.info(f"DB Summary: {tx_count} transactions, {entity_count} entities, {rel_count} relationships.")
    
    # Run risk models
    structs = scorer.structuring.detect()
    circs = scorer.circular.detect()
    hubs = scorer.fan.detect()
    
    logger.info(f"Anomalies detected: Structuring: {len(structs)} | Circular Flow: {len(circs)} | Hubs: {len(hubs)}")
    
    # Persist risk scorecard values and alerts back to SQLite tables
    logger.info("Persisting computed risk scores and active warnings to SQLite database...")
    scorer.persist_scores_to_db()
    
    # Export GEXF and JSON deliverables
    logger.info("Exporting Knowledge Graph to GEXF and JSON deliverables...")
    exporter.export_gexf(str(config.GRAPH_GEXF_PATH))
    exporter.export_json(str(config.GRAPH_JSON_PATH))
    logger.info("Seed data population and deliverables export complete.")

if __name__ == "__main__":
    main()
