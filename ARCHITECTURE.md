# System Architecture Specification

This document details the software architecture patterns, design decisions, and data processing lifecycles implemented in the platform.

---

## 1. Modular Decoupling

The platform follows a layered **Clean Architecture** model, enforcing separation of concerns between ingestion protocols, storage managers, topological graph processing, semantic vector search, and agentic reasoning coordinators:

```
┌────────────────────────────────────────────────────────┐
│                   Presentation Layer                   │
│         ui/dashboard.py, ui/timeline.py, ui/chat.py    │
└───────────────────────────┬────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────┐
│                Orchestration Agent Layer               │
│               agents/planner_agent.py etc.             │
└───────────────────────────┬────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────┐
│             Topological & Semantic Engines             │
│            graph_builder.py, vector_retriever.py     │
└───────────────────────────┬────────────────────────────┘
                            ▼
┌────────────────────────────────────────────────────────┐
│                  Storage Schema Layer                  │
│                database/db_manager.py                  │
└────────────────────────────────────────────────────────┘
```

- **Data Isolation:** All operations interact with the database via `DatabaseManager` interfaces. Direct raw SQL execution is isolated.
- **Dependency Flow:** Higher-level agent decisions depend on retrieve abstractions. Retrieval mechanisms are decoupled from concrete database drivers.

---

## 2. Event-Driven Ingestion

The streaming pipeline operates on a Producer-Consumer pattern:

1. **Producer Thread (`StreamListener`):** Connects to the HTTP transaction feed. Runs a read loop and pushes raw JSON payloads into a thread-safe `queue.Queue`.
2. **Consumer Thread (`IngestionService`):** Pulls from the queue, executes normalized regex parsers via `EntityParser`, and updates the SQLite DB.
3. **Write-Ahead Logging (WAL):** SQLite WAL is active, allowing continuous database inserts in the background while queries are executed by investigators.

---

## 3. Cooperative Multi-Agent Coordination

Natural language investigator queries undergo a structured, explainable agentic coordination loop:

```
Investigator Query ➔ PlannerAgent (Route Intent)
                        │
                        ├─➔ GraphAgent (Traversal shortest paths)
                        ├─➔ VectorAgent (Semantic narration matching)
                        ├─➔ RiskAgent (AML scorecard heuristics)
                        ├─➔ EntityAgent (Normalization)
                        ├─➔ TimelineAgent (Chronological ledger log)
                        │
                        ▼
                 ExplanationAgent (Merge context & synthesize report)
```

1. **Planner Agent:** Formulates the plan, parsing targets and intent.
2. **Specialized Agents:** Execute tool routines asynchronously to fetch structural nodes and vector values.
3. **Memory Agent:** Caches the results and queries in SQLite to persist investigation history.
4. **Explanation Agent:** Synthesizes the final grounded compliance response.
