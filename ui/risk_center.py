import streamlit as st
import pandas as pd
import plotly.express as px
from typing import Dict, Any, List
from risk.scoring import RiskScorer

def render_risk_center(scorer: RiskScorer) -> None:
    st.markdown("## 🚨 AML Risk Analysis & Fraud Heatmap")
    st.markdown("---")

    # Fetch alerts
    circs = scorer.circular.detect()
    structs = scorer.structuring.detect()
    fans = scorer.fan.detect()
    shared = scorer.builder.detect_shared_entity_links()

    # Cards layout
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"<div class='glass-card' style='border-color:#F85149;'>"
            f"<div class='kpi-title' style='color:#F85149;'>Circular Loops</div>"
            f"<div class='kpi-value'>{len(circs)}</div>"
            f"</div>",
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(
            f"<div class='glass-card' style='border-color:#FF9E64;'>"
            f"<div class='kpi-title' style='color:#FF9E64;'>Structuring alerts</div>"
            f"<div class='kpi-value'>{len(structs)}</div>"
            f"</div>",
            unsafe_allow_html=True
        )
    with c3:
        st.markdown(
            f"<div class='glass-card' style='border-color:#FFD60A;'>"
            f"<div class='kpi-title' style='color:#FFD60A;'>Fan-In/Out Hubs</div>"
            f"<div class='kpi-value'>{len(fans)}</div>"
            f"</div>",
            unsafe_allow_html=True
        )
    with c4:
        st.markdown(
            f"<div class='glass-card' style='border-color:#58A6FF;'>"
            f"<div class='kpi-title' style='color:#58A6FF;'>Shared Entities</div>"
            f"<div class='kpi-value'>{len(shared)}</div>"
            f"</div>",
            unsafe_allow_html=True
        )

    # --- FRAUD HEATMAP BUBBLE PLOT ---
    st.markdown("### 🗺️ Network Fraud Heatmap")
    st.markdown("Visualizes accounts based on Outward Transaction Count (X), Average Transaction Amount (Y), and total volume (bubble size). Node color represents the computed composite Risk Score.")

    # Calculate statistics for each account node in the graph
    accounts = [n for n, attr in scorer.builder.G.nodes(data=True) if attr.get("type") == "account"]
    
    records = []
    for acct in accounts:
        # Outward transactions details
        out_edges = [scorer.builder.G.get_edge_data(u, v) for u, v in scorer.builder.G.out_edges(acct)]
        txs_data = [d for e in out_edges for k, d in e.items() if d.get("type") == "TRANSFER"]
        
        tx_count = len(txs_data)
        if tx_count == 0:
            continue
            
        avg_amount = sum(tx["amount"] for tx in txs_data) / tx_count
        total_vol = sum(tx["amount"] for tx in txs_data)
        
        # Calculate risk score
        scorecard = scorer.calculate_score(acct)
        risk_score = scorecard.get("risk_score", 0.0)
        
        records.append({
            "account_id": acct,
            "outward_tx_count": tx_count,
            "avg_tx_amount": avg_amount,
            "total_volume": total_vol,
            "risk_score": risk_score
        })

    if records:
        df = pd.DataFrame(records)
        
        # Draw Plotly Scatter Bubble Chart
        fig = px.scatter(
            df,
            x="outward_tx_count",
            y="avg_tx_amount",
            size="total_volume",
            color="risk_score",
            color_continuous_scale="Reds",
            hover_name="account_id",
            labels={
                "outward_tx_count": "Outward Transaction Frequency (Count)",
                "avg_tx_amount": "Average Transaction Value ($)",
                "total_volume": "Total Transaction Volume ($)",
                "risk_score": "Composite Risk Score (0-100)"
            },
            title="Entity Risk vs. Velocity Bubble Map"
        )
        
        # Style Plotly for Dark Theme
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(17, 22, 34, 0.65)",
            plot_bgcolor="rgba(17, 22, 34, 0.65)",
            font_color="#E6EDF2"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No transaction stats available to plot fraud heatmap.")
