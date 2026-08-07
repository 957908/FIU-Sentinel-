# System Design & Database Schema Spec

This document details the database definitions, indexing strategies, and graph schemas designed for the platform.

---

## 1. Database Relations & Indices

All storage schemas are implemented in SQLite. Write-Ahead Logging (WAL) is enabled by default to facilitate concurrent reads and writes:

### Schema Structures:
- **`transactions`**: Primary ledger containing transaction metadata (`txn_id`, `amount`, `channel`, `note`, `txn_timestamp`).
- **`entities`**: Normalized master table mapping account nodes, types, composite risk flags, and classification details.
- **`entity_relationships`**: Mapping tables creating link connections between accounts and devices, IPs, locations, or verified emails.
- **`embedding_cache`**: Caches calculated note hashes to optimize semantic vector lookups.
- **`risk_alerts`**: Audit logging ledger capturing triggered rules.
- **`investigation_history`**: Audit trail of queries and synthesized reports.
- **`agent_memory`**: Stores agent conversation contexts.

### Optimization Indexes:
- `idx_txn_from` & `idx_txn_to`: Speeds up Directed BFS / DFS hops traversals.
- `idx_txn_timestamp`: Speeds up time-series velocity scans.
- `idx_rel_lookup`: Resolves shared device/IP footprints.

---

## 2. Knowledge Graph Schema Design

The NetworkX knowledge graph is modeled as a Heterogeneous Multi-Directed Graph:

```
                  TRANSFER (directed)
       Account ────────────────────────► Account
          │                                 │
          │ USES_WALLET                     │ SHARED_IP
          ▼                                 ▼
       Wallet                              IP
```

### Nodes:
1. **`Account`**: Node representing account entities. Attributes: `type="account"`, `name`, `risk_score`.
2. **Link Nodes**: Devices, IPs, Locations, Emails, UPIs, Crypto Wallets. Attribute: `type="device"`, `type="ip"`, etc.

### Ededges:
1. **`TRANSFER` (Directed):** Directed from sender to receiver. Attributes: `amount`, `timestamp`, `note`, `channel`.
2. **Link Edges (Undirected):** Connects accounts to shared identifiers (e.g. `SHARED_DEVICE`, `SHARED_IP`, `OWNS_CARD`, `USES_WALLET`).
