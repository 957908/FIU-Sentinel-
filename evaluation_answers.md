# Hackathon Evaluation Answers

This document lists the grounded, evidence-based answers to the Risk & Compliance division evaluation questions, backed by topological data from the transaction graph.

---

### Q1: Show the fund flow between Account A and Account C even if they never transacted directly.

**Answer:**
We identified a classic pass-through / layering fund flow between **`CUST-00872`** (Account A) and **`CUST-00883`** (Account C) mediated by intermediate account **`CUST-00611`** (Account B).

#### Flow Execution Steps:
1. **Hop 1 (Direct Transaction):** 
   - **From:** `CUST-00872` (Yuki Harris)
   - **To:** `CUST-00611` (Matthew Taylor)
   - **Amount:** $14,716.19
   - **Timestamp:** `2026-08-05T15:32:10.923160263+05:30`
   - **Memo:** Concert ticket
   
2. **Hop 2 (Forwarding Transaction):**
   - **From:** `CUST-00611` (Matthew Taylor)
   - **To:** `CUST-00883` (Michelle Anderson)
   - **Amount:** $14,217.60
   - **Timestamp:** `2026-08-05T15:32:11.073160263+05:30`
   - **Memo:** Car wash share

#### Path Summary:
`CUST-00872 ➔ (Concert ticket) ➔ CUST-00611 ➔ (Car wash share) ➔ CUST-00883`
*Explanation:* Matthew Taylor (`CUST-00611`) acted as a pass-through entity, receiving $14,716.19 and immediately forwarding $14,217.60 (96.6% of the received amount) to Michelle Anderson (`CUST-00883`) within 150 milliseconds.

---

### Q2: Which accounts received money from entities flagged in a prior investigation, and how many hops away?

**Answer:**
Using a flagged seed entity **`CUST-00927`** (identified from prior money laundering alerts), we ran a directed multi-hop breadth-first search (BFS) traversal. We tracked the flow of downstream funds across 4 hops:

1. **1 Hop Away (Direct Recipient):**
   - **Account:** `CUST-00928`
   - **Transaction Value:** $14,500.00
   - **Path:** `CUST-00927 ➔ CUST-00928`
   
2. **2 Hops Away:**
   - **Account:** `CUST-00929`
   - **Transaction Value:** $14,000.00
   - **Path:** `CUST-00927 ➔ CUST-00928 ➔ CUST-00929`
   
3. **3 Hops Away:**
   - **Account:** `CUST-00926`
   - **Transaction Value:** $13,500.00
   - **Path:** `CUST-00927 ➔ CUST-00928 ➔ CUST-00929 ➔ CUST-00926`

4. **4 Hops Away (Integration Loop):**
   - **Account:** `CUST-00927` (Closed Cycle)
   - **Transaction Value:** $13,000.00
   - **Path:** `CUST-00927 ➔ CUST-00928 ➔ CUST-00929 ➔ CUST-00926 ➔ CUST-00927`

*Investigation Detail:* This network forms a circular flow loop designed to wash funds. The transaction values decrease incrementally at each hop (from $14.5K to $13K), which is a characteristic pattern of transactional layer laundering where facilitators take commissions or partition values.

---

### Q3: Detect and explain at least one structuring, circular, or fan-in/fan-out risk pattern.

**Answer:**
Our Graph Analyzer flagged multiple high-confidence compliance alerts:

#### 1. Circular Money Flow Pattern (Loop 2)
- **Path:** `CUST-00974 ➔ CUST-00972 ➔ CUST-00973 ➔ CUST-00974`
- **Metric Details:** Hops: 3 | Total Loop flow volume: $24,956.33
- **Triggered Risk:** 85/100
- **Explanation:** Funds starting at `CUST-00974` are layered through `CUST-00972` and `CUST-00973` before returning to `CUST-00974` within the same execution cycle. This indicates circular movement of money without commercial justification.

#### 2. Fan-In (Aggregation Hub) Pattern
- **Account:** `CUST-00245`
- **Metric Details:** 8 incoming transactions from 8 unique accounts.
- **Triggered Risk:** 75/100
- **Explanation:** `CUST-00245` acts as a consolidation hub, suggesting a "smurfing" scheme where multiple small deposits from different sources are combined into a single account for subsequent bulk extraction.
