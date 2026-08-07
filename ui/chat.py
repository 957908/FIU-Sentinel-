import streamlit as st
from typing import Dict, Any, List
from agents.planner_agent import PlannerAgent
from retrieval.hybrid_retriever import HybridRetriever
from agents.explanation_agent import ExplanationAgent
from agents.memory_agent import MemoryAgent

def render_agent_chat(planner: PlannerAgent, retriever: HybridRetriever, explainer: ExplanationAgent, memory: MemoryAgent) -> None:
    """
    Renders the investigator's interactive multi-agent chat interface.
    """
    st.markdown("## 🤖 Multi-Agent GraphRAG Investigation Agent")
    st.markdown("---")
    
    # Prompt presets/quick clicks
    st.markdown("##### Quick Inquest Templates")
    col1, col2, col3 = st.columns(3)
    
    preset_query = None
    with col1:
        if st.button("🔎 Trace flow between CUST-00856 & CUST-00259", use_container_width=True):
            preset_query = "Show the fund flow between Account CUST-00856 and Account CUST-00259"
    with col2:
        if st.button("🔎 Check structuring loops on CUST-00050", use_container_width=True):
            preset_query = "Show suspicious structuring loops or activities on Account CUST-00050"
    with col3:
        if st.button("🔎 Check circular cycles on CUST-00972", use_container_width=True):
            preset_query = "Find circular loops or cyclic flow starting at Account CUST-00972"

    query_val = preset_query if preset_query else "Show the fund flow between Account CUST-00050 and Account EXT-147304"
    
    query = st.text_input("Enter compliance query / account investigation:", value=query_val, key="chat_agent_query_input")
    
    if st.button("🚀 Coordinate Agent Inquest", key="submit_chat_agent_query", use_container_width=True):
        with st.spinner("Planner coordinating sub-agents for structural and vector retrieval..."):
            
            # 1. Intent Decompositions
            plan = planner.plan(query)
            
            # 2. Extract Evidence
            context = retriever.retrieve_context(
                query=plan["search_term"] or query,
                source_acct=plan["source_acct"],
                target_acct=plan["target_acct"]
            )
            
            # 3. Explanation synthesis
            final_report = explainer.explain_case(query, context)
            
            # 4. Save to history memory
            risk_score = context.get("risk_profile", {}).get("risk_score", 0.0)
            confidence = context.get("risk_profile", {}).get("confidence", 1.0)
            memory.save_case_history(query, final_report, risk_score, confidence)
            
            # --- UI SCORECARDS ROW ---
            st.markdown("---")
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.markdown(
                    f"<div class='glass-card'>"
                    f"<div class='kpi-title'>Aggregate Risk Rating</div>"
                    f"<div class='kpi-value' style='color:{'#F85149' if risk_score >= 70 else '#FF9E64' if risk_score >= 40 else '#39D353'};'>{risk_score:.1f}/100</div>"
                    f"</div>",
                    unsafe_allow_html=True
                )
            with m2:
                st.markdown(
                    f"<div class='glass-card'>"
                    f"<div class='kpi-title'>Path Confidence</div>"
                    f"<div class='kpi-value'>{confidence:.2f}</div>"
                    f"</div>",
                    unsafe_allow_html=True
                )
            with m3:
                st.markdown(
                    f"<div class='glass-card'>"
                    f"<div class='kpi-title'>Shortest Hops</div>"
                    f"<div class='kpi-value'>{len(context.get('graph_evidence', {}).get('paths', []))}</div>"
                    f"</div>",
                    unsafe_allow_html=True
                )
            with m4:
                st.markdown(
                    f"<div class='glass-card'>"
                    f"<div class='kpi-title'>Rules Triggered</div>"
                    f"<div class='kpi-value' style='color:#FF9E64;'>{len(context.get('risk_profile', {}).get('triggered_rules', []))}</div>"
                    f"</div>",
                    unsafe_allow_html=True
                )

            # Display final report
            st.markdown("### 📋 Executive Intelligence Case Summary")
            st.markdown(final_report)
            
            # Render paths columns
            paths = context.get("graph_evidence", {}).get("paths", [])
            if paths:
                st.markdown("### 🕸️ Visual Network Hops Map")
                for p_idx, path in enumerate(paths):
                    st.markdown(f"**Path Trail option {p_idx+1}:**")
                    cols = st.columns(len(path) + 1)
                    
                    cols[0].info(f"📍 {path[0]['from']}")
                    for step_idx, step in enumerate(path):
                        conn = step["connections"][0] if step["connections"] else {}
                        if conn.get("type") == "TRANSFER":
                            cols[step_idx+1].markdown(f"➡️ **${conn.get('amount'):,.2f}**\n*(TXN: {conn.get('txn_id')[:8]})*")
                        else:
                            cols[step_idx+1].markdown(f"🖇️ **Shared {conn.get('link_type', 'Link')}**")
                        cols[step_idx+1].info(f"📍 {step['to']}")
