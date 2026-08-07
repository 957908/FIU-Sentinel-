import os
from pathlib import Path

# Paths Configuration
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "transactions.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
GRAPH_GEXF_PATH = BASE_DIR / "graph.gexf"
GRAPH_JSON_PATH = BASE_DIR / "graph.json"

# Ingestion Stream Configuration
STREAM_URL = "http://49.206.196.81:8005/consume"
STREAM_RECONNECT_DELAY = 2.0
QUEUE_MAX_SIZE = 1000

# Vector Retrieval Configuration
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
SIMILARITY_THRESHOLD = 0.3
MAX_RETRIEVED_TXS = 15

# Risk Evaluation Thresholds
STRUCTURING_THRESHOLD = 10000.0
STRUCTURING_RATIO = 0.75  # 75% of threshold or higher
VELOCITY_WINDOW_MINUTES = 5
VELOCITY_TX_LIMIT = 5
DORMANT_DAYS_THRESHOLD = 30
HIGH_VALUE_THRESHOLD = 50000.0

# LLM Configuration
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
TEMPERATURE = 0.2
