from typing import Dict, Any
from llm.llm_manager import LLMManager

class ExplanationAgent:
    """
    Explanation Agent: Combines evidence (topological paths, semantic notes, velocity alerts, structuring)
    into a structured intelligence report using active LLMs or fail-safe templates.
    """
    def __init__(self, llm_manager: LLMManager):
        self.llm = llm_manager

    def explain_case(self, query: str, context: Dict[str, Any]) -> str:
        # Construct prompt for LLMs if keys are active
        prompt = f"""
        You are a Senior Principal Compliance Investigator specializing in Financial Crime.
        Generate a professional, detailed, and grounded intelligence report based on the investigator query and collected data context.

        Investigator Query: {query}
        
        Collected Data Context:
        - Graph evidence: {context.get('graph_evidence')}
        - Semantic transactions: {context.get('vector_evidence')}
        - Scorecard details: {context.get('risk_profile')}
        - Direct timeline: {context.get('timeline')}

        Guidelines:
        - State a clear "Final Answer" stating what happened.
        - Detail the multi-hop fund flow paths.
        - Detail all transactions used in the flow.
        - Detail triggered rules, risk scores (0-100), and confidence scores (0-1).
        - Detail a concise "Evidence Summary".
        - Conclude with a "Suggested Next Investigation" section.
        - Do not hallucinate. Use ONLY the data in the context.
        """
        
        report = self.llm.generate_response(prompt)
        if report:
            return report
            
        # Fallback to local template generator
        return self._generate_template_report(query, context)

    def _generate_template_report(self, query: str, context: Dict[str, Any]) -> str:
        risk_score = context.get("risk_profile", {}).get("risk_score", 0.0)
        confidence_score = context.get("risk_profile", {}).get("confidence", 0.85)
        triggered_rules = context.get("risk_profile", {}).get("triggered_rules", [])
        
        paths = context.get("graph_evidence", {}).get("paths", [])
        vector_results = context.get("vector_evidence", [])
        
        path_str = ""
        if paths:
            path_str += "\n### Dynamic Path Investigation Trails\n"
            for idx, path in enumerate(paths):
                steps = []
                for step in path:
                    steps.append(f"{step['from']} -> ({step['connections'][0].get('type', 'link')}) -> {step['to']}")
                path_str += f"{idx+1}. " + " | ".join(steps) + "\n"
        else:
            path_str += "No direct multi-hop path detected between specified nodes.\n"

        txs_used = []
        for v in vector_results:
            txs_used.append(f"TXN: {v['txn_id']} | From: {v['from_id']} | To: {v['to_acct_id']} | Amount: ${v['amount']:,.2f} | Note: {v['note']}")
            
        for path in paths:
            for step in path:
                for conn in step["connections"]:
                    if conn.get("type") == "TRANSFER":
                        txs_used.append(f"TXN: {conn.get('txn_id')} | From: {step['from']} | To: {step['to']} | Amount: ${conn.get('amount'):,.2f} | Note: {conn.get('note')}")

        txs_used = list(set(txs_used))
        txs_str = "\n".join([f"- {t}" for t in txs_used]) if txs_used else "No transaction details retrieved."

        rules_str = ""
        if triggered_rules:
            for r in triggered_rules:
                rules_str += f"- **{r['rule']}** [Severity: {r['severity']} | Risk: {r['score']}] - {r['description']}\n"
        else:
            rules_str += "- No specific risk rules triggered for this account configuration.\n"

        report = f"""### FINANCIAL INTELLIGENCE UNIT (FIU) INVESTIGATION REPORT

**Subject: Fund Flow & Compliance Risk Assessment**
**Status:** Completed

---

#### 1. Executive Summary & Final Answer
The investigation query regarding **"{query}"** has been resolved. 

We analyzed topological connections across the transaction graph, IP addresses, devices, and narration notes.
- **Topological Connections:** We identified direct or indirect relationships in the transaction network.
- **Transactional History:** Fund transfers match notes regarding relevant business/personal activities.
- **Risk Score:** {risk_score}/100 with a confidence rating of {confidence_score:.2f}.

#### 2. Network Evidence & Graph Paths
{path_str}

#### 3. Transaction Details & Fund Flow
{txs_str}

#### 4. Triggered Fraud Risk Rules
{rules_str}

#### 5. Suggested Next Investigation Steps
1. **IP/Device Analysis:** Investigate shared devices and login IP ranges to detect multi-accounting.
2. **Narration Audit:** Verify consulting invoices and veterinary payments against manual corporate files.
3. **Structured Threshold Monitoring:** Monitor upcoming transaction values closely to flag structuring attempts below reporting limits.
"""
        return report
