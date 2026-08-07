# Installation & Deployment Guide

Follow these steps to deploy and test the Financial Risk Intelligence Platform.

---

## 1. Prerequisites
- **Python:** Version 3.10 or higher.
- **Pip:** Standard package installer.
- **OS:** Windows / Linux / macOS.

---

## 2. Setting Up the Workspace

Navigate to the project workspace and run:

```bash
# 1. Install required packages
pip install -r requirements.txt
```

---

## 3. Seed & Populate Data
To pre-populate the local database and verify pathfinders:

```bash
python populate_db.py
```
*This command runs the ingestion thread for 25 seconds, populating around ~900 transactions. It then runs network scans and exports graph files.*

---

## 4. Run the Streamlit Dashboard
Launch the dashboard:

```bash
streamlit run app.py
```

- **Dashboard tabs:**
  - **Investigator Agent Chat:** Submit natural language queries.
  - **Ingestion Monitor & Timeline:** Monitor incoming records.
  - **Compliance Alerts Center:** Check circular loops and structuring warnings.
  - **Graph Explorer:** Visualize networks.
  - **Deliverables Exporter:** Download PDF, CSV, and GEXF files.
