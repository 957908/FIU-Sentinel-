# 🕵️ FIU-Sentinel: Financial Risk Intelligence Platform

An enterprise-grade, multi-agent GraphRAG platform designed for Financial Intelligence Units (FIU) to ingest streaming transaction feeds, traverse network topologies, evaluate risk scorecards, and run explainable natural-language investigations.

FIU-Sentinel mimics the interface and capabilities of commercial intelligence tools like Palantir and Chainalysis to detect complex money laundering schemes.

---

## 🌟 Core Features

* **🕸️ Animated Knowledge Graph Explorer:** A physics-animated, force-directed network graph built on **vis.js** that color-codes risk levels (Green/Orange/Red) and maps IP, device, and wallet sharing.
* **🤖 Multi-Agent GraphRAG Orchestration:** A planner-coordinator agent that decomposes user questions into tasks, queries specialized domain agents (Graph, Vector, Risk, Timeline), and compiles markdown case reports.
* **⚡ Highly Optimized Algorithmic Risk Solvers:**
  * **Circular Flow Detector:** Identifies cyclic laundering loops using Strongly Connected Components (SCC) partitioning and DFS search.
  * **Structuring Scanner:** Vectorized sliding-window analysis to identify transaction splitting below the $10,000 regulatory reporting threshold.
  * **Fan-In / Fan-Out Hubs:** Degree-centrality algorithms to identify consolidation points and smurfing structures.
* **🔍 Two-Stage Hybrid Retrieval:** Stage 1 filters candidate transactions using fast SQL substring indexing, while Stage 2 applies semantic dense vector search (SentenceTransformers `all-MiniLM-L6-v2`) only over the candidates, preventing CPU latency.
* **📟 Standalone CLI Query Interface:** A lightweight command-line tool `query.py` to run the agentic orchestration loop offline.

---

## 🏗️ Project Layout

```
hackthon3/
  ├── app.py                   # Main Streamlit UI dashboard
  ├── query.py                 # Standalone CLI agent query interface
  ├── config.py                # System-wide configuration variables
  ├── requirements.txt         # Package dependencies list
  ├── README.md                # System documentation
  ├── ARCHITECTURE.md          # Structural architectural specifications
  ├── SYSTEM_DESIGN.md         # Database relational schema design
  ├── INSTALL.md               # Quick start deployment guide
  ├── docs/
  │   └── architecture.svg     # Programmatically generated block diagram
  ├── database/
  │   ├── db_manager.py        # WAL-mode connection pools and query layer
  │   └── schema.sql           # Tables and optimization indexes DDL
  ├── ingestion/
  │   ├── ingest.py            # Stream ingestion lifecycle manager
  │   ├── stream_listener.py   # Reconnecting TCP feed producer thread
  │   └── entity_parser.py     # Regex/heuristic contacts extractor
  ├── graph/
  │   ├── graph_builder.py     # Heterogeneous NetworkX graph loader
  │   ├── graph_export.py      # GEXF and JSON formats writer
  │   └── graph_visualizer.py  # vis.js HTML graph renderer
  ├── retrieval/
  │   ├── graph_retriever.py   # BFS shortest path traverser
  │   ├── vector_retriever.py  # Cosine memo matcher with candidate pre-filtering
  │   └── hybrid_retriever.py  # Context merger (Graph + NLP note retrieval)
  ├── agents/
  │   ├── planner_agent.py     # Query planner and intent parser
  │   ├── graph_agent.py       # Structural path retriever agent wrapper
  │   ├── vector_agent.py      # NLP note matching agent wrapper
  │   ├── risk_agent.py        # AML rules auditor agent wrapper
  │   ├── entity_agent.py      # Identity classification agent wrapper
  │   ├── timeline_agent.py    # Ledger chronology compiler agent wrapper
  │   ├── memory_agent.py      # Case history and conversation manager agent
  │   └── explanation_agent.py # Markdown report synthesis agent wrapper
  ├── risk/
  │   ├── structuring.py       # Vectorized structuring detector (< $10K)
  │   ├── circular_flow.py     # Fast cycle loops detector (SCC + DFS solver)
  │   ├── fan_in_out.py        # Hubs detector (aggregation and distribution)
  │   ├── centrality.py        # Node centralities (PageRank, degree) checker
  │   ├── velocity.py          # sliding window frequency spike analyzer
  │   └── scoring.py           # Combined risk and confidence score scorecard
  └── ui/
      ├── dashboard.py         # Metrics dashboard and anomaly tables
      ├── timeline.py          # Interactive chronological sequence renderer
      └── chat.py              # Investigator chatbot tab wrapper
```

---

## 🚀 Quick Start Guide

### 1. Installation
Clone the repository and install the dependencies:
```bash
pip install -r requirements.txt
```

### 2. Seed Data and Compute Risk Ratings
Run the database population script. This will connect to the live transaction stream, parse entities, run topological risk models, and write all computed risk scores directly into the SQLite database tables:
```bash
python populate_db.py
```

### 3. Run Standalone CLI Agent Queries
Query the platform directly from the command line using standard ASCII text formatting:
```bash
python query.py -q "Show the fund flow between Account A CUST-00872 and Account C CUST-00883"
```

### 4. Start the Investigator Dashboard
Launch the interactive Streamlit dashboard:
```bash
streamlit run app.py
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser to explore the dashboard.
