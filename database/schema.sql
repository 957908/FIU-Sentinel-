-- Database Schema definition for Financial Risk Intelligence Platform

-- 1. Transactions Ledger
CREATE TABLE IF NOT EXISTS transactions (
    txn_id TEXT PRIMARY KEY,
    from_id TEXT NOT NULL,
    from_acct_name TEXT,
    from_acct_bal REAL,
    to_acct_id TEXT NOT NULL,
    to_acct_name TEXT,
    amount REAL NOT NULL,
    channel TEXT,
    device_id TEXT,
    ip_address TEXT,
    location TEXT,
    note TEXT,
    txn_timestamp TEXT NOT NULL,
    system_timestamp TEXT NOT NULL,
    risk_score REAL DEFAULT 0.0,
    risk_flags TEXT DEFAULT '[]'
);

-- 2. Entities & Accounts Normalized
CREATE TABLE IF NOT EXISTS entities (
    entity_id TEXT PRIMARY KEY,
    name TEXT,
    entity_type TEXT, -- 'customer', 'merchant', 'external'
    risk_score REAL DEFAULT 0.0,
    confidence_score REAL DEFAULT 1.0,
    enriched_info TEXT, -- JSON attributes
    updated_at TEXT
);

-- 3. Heterogeneous Connections
CREATE TABLE IF NOT EXISTS entity_relationships (
    entity_id TEXT NOT NULL,
    rel_type TEXT NOT NULL, -- 'device', 'ip', 'location', 'email', 'phone', 'upi', 'wallet', 'card', 'org'
    rel_value TEXT NOT NULL,
    confidence REAL DEFAULT 1.0,
    updated_at TEXT,
    PRIMARY KEY (entity_id, rel_type, rel_value),
    FOREIGN KEY (entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE
);

-- 4. Text Embeddings Cache
CREATE TABLE IF NOT EXISTS embedding_cache (
    text_hash TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    embedding BLOB NOT NULL
);

-- 5. Compliance Risk Alerts Audits
CREATE TABLE IF NOT EXISTS risk_alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id TEXT NOT NULL,
    rule_name TEXT NOT NULL,
    severity TEXT NOT NULL, -- 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    risk_score REAL NOT NULL,
    confidence REAL DEFAULT 1.0,
    description TEXT,
    detected_at TEXT NOT NULL,
    FOREIGN KEY (entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE
);

-- 6. Investigation History Logs
CREATE TABLE IF NOT EXISTS investigation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    risk_score REAL,
    confidence REAL,
    investigated_at TEXT NOT NULL
);

-- 7. Agent Memory States
CREATE TABLE IF NOT EXISTS agent_memory (
    memory_key TEXT PRIMARY KEY,
    memory_val TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Optimization Indices for fast graph traversals
CREATE INDEX IF NOT EXISTS idx_txn_from ON transactions(from_id);
CREATE INDEX IF NOT EXISTS idx_txn_to ON transactions(to_acct_id);
CREATE INDEX IF NOT EXISTS idx_txn_timestamp ON transactions(txn_timestamp);
CREATE INDEX IF NOT EXISTS idx_txn_risk ON transactions(risk_score);
CREATE INDEX IF NOT EXISTS idx_rel_lookup ON entity_relationships(rel_type, rel_value);
CREATE INDEX IF NOT EXISTS idx_alerts_entity ON risk_alerts(entity_id);
