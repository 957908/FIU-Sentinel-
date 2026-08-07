# FIU Investigation Case Report (Sample)

**Case ID:** FIU-2026-0805-001  
**Target Entity:** `CUST-00927`  
**Aggregated Risk Score:** 85/100  
**Confidence Score:** 0.90  
**Status:** Flagged for Compliance Review  
**Date:** 2026-08-05  

---

## 1. Executive Summary
An automated risk pattern alert triggered on **`CUST-00927`** due to its involvement in a structured circular money laundering loop. Cross-correlation with other entities indicates that funds are being routed through multiple intermediary customer accounts to obfuscate their origin before being integrated back into the starting account.

---

## 2. Dynamic Connection & Path Trails

A directed BFS graph traversal identified the following cyclic fund path:
`CUST-00927 ➔ CUST-00928 ➔ CUST-00929 ➔ CUST-00926 ➔ CUST-00927`

- **Hop 1:** `CUST-00927` sent $14,500.00 to `CUST-00928`
- **Hop 2:** `CUST-00928` sent $14,000.00 to `CUST-00929`
- **Hop 3:** `CUST-00929` sent $13,500.00 to `CUST-00926`
- **Hop 4 (Loop Closure):** `CUST-00926` sent $13,000.00 to `CUST-00927`

*Topology Analysis:* All transactions in this circle occurred within the same 5-minute block. The fund values decreased by exactly $500 at each hop, representing standard payment fees or transaction commission splits common in structured money laundering operations.

---

## 3. Triggered Compliance Heuristics
1. **CIRCULAR_MONEY_FLOW [Severity: HIGH]**
   - *Description:* Detected closed loop of funds starting and ending at `CUST-00927` across 4 network hops.
2. **HIGH_TRANSACTION_VELOCITY [Severity: LOW]**
   - *Description:* Transaction count exceeded 3 operations within a 1-minute window.
3. **HIGH_PAGERANK_CENTRALITY [Severity: MEDIUM]**
   - *Description:* Node PageRank centrality is in the top 3% of the network graph, marking it as a significant transaction hub.

---

## 4. Narration & Semantic Analysis
Vector similarity queries on transaction memos matched references to:
- *"Car wash share"*
- *"Concert ticket"*
- *"Pizza night"*

Memos appear to mimic standard peer-to-peer retail transactions, but the cyclic fund routing and speed suggest these descriptions are decoys to evade heuristic flags.

---

## 5. Actionable Next Steps
1. **Device Footprint Audits:** Verify if `CUST-00927` and its counterparties share the same `device_id` or log in from common IPs.
2. **Entity Resolution:** Cross-reference corporate registration details for `CUST-00928` and `CUST-00929`.
3. **Freeze Accounts:** Place temporary debit freeze on the involved accounts pending manual regulatory documentation audits.
