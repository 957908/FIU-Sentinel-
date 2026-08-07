import streamlit as st
import pandas as pd
import plotly.express as px
import networkx as nx
from typing import Dict, Any, List
from graph.graph_builder import GraphBuilder
from database.db_manager import DatabaseManager

def render_analytics(builder: GraphBuilder, db: DatabaseManager) -> None:
    st.markdown("## 📊 Network Analytics & Centrality Distributions")
    st.markdown("---")

    txs = db.fetch_all_transactions()
    if not txs:
        st.info("No transaction ledger records populated yet.")
        return

    df = pd.DataFrame(txs)
    df["txn_timestamp"] = pd.to_datetime(df["txn_timestamp"])
    
    # 1. Timeline Chart (Transactions count grouped by minute)
    st.subheader("📈 Ingestion Velocity (Transactions Per Minute)")
    df_min = df.groupby(df["txn_timestamp"].dt.to_period("Min")).size().reset_index(name="count")
    df_min["txn_timestamp"] = df_min["txn_timestamp"].dt.to_timestamp()
    
    fig_time = px.line(
        df_min, x="txn_timestamp", y="count",
        labels={"txn_timestamp": "Timestamp", "count": "Tx Count"},
        title="Transaction Volumes Over Time"
    )
    fig_time.update_layout(template="plotly_dark", paper_bgcolor="rgba(17, 22, 34, 0.65)", plot_bgcolor="rgba(17, 22, 34, 0.65)")
    st.plotly_chart(fig_time, use_container_width=True)

    # 2. Columns Row for distribution checks
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("💳 Channel Breakdown")
        df_channel = df.groupby("channel").size().reset_index(name="count")
        fig_channel = px.pie(
            df_channel, values="count", names="channel",
            hole=0.4, title="Transaction Delivery Channels"
        )
        fig_channel.update_layout(template="plotly_dark", paper_bgcolor="rgba(17, 22, 34, 0.65)")
        st.plotly_chart(fig_channel, use_container_width=True)
        
    with col2:
        st.subheader("💰 Transaction Value Distribution")
        fig_amt = px.histogram(
            df, x="amount", nbins=50,
            labels={"amount": "Amount ($)", "count": "Frequency"},
            title="Histogram of Transaction Amounts"
        )
        fig_amt.update_layout(template="plotly_dark", paper_bgcolor="rgba(17, 22, 34, 0.65)", plot_bgcolor="rgba(17, 22, 34, 0.65)")
        st.plotly_chart(fig_amt, use_container_width=True)

    # 3. Graph Centrality Distributions
    st.markdown("---")
    st.subheader("🕸️ Centrality Index (Degree vs. Betweenness)")
    st.markdown("Plots degree centrality (connections density) against betweenness centrality (brokerage role). Accounts in the top right quadrant are critical network brokers.")
    
    # Calculate Network Centralities
    tx_sub = nx.DiGraph()
    for u, v, key, data in builder.G.edges(data=True, keys=True):
        if data.get("type") == "TRANSFER":
            tx_sub.add_edge(u, v)
            
    if len(tx_sub.nodes) > 1:
        deg_cent = nx.degree_centrality(tx_sub)
        bet_cent = nx.betweenness_centrality(tx_sub)
        
        records = []
        for node in tx_sub.nodes:
            records.append({
                "account_id": node,
                "degree_centrality": deg_cent.get(node, 0.0),
                "betweenness_centrality": bet_cent.get(node, 0.0),
                "node_degree": tx_sub.degree(node)
            })
            
        df_cent = pd.DataFrame(records)
        fig_cent = px.scatter(
            df_cent, x="degree_centrality", y="betweenness_centrality",
            size="node_degree", hover_name="account_id",
            labels={
                "degree_centrality": "Degree Centrality (Direct Links)",
                "betweenness_centrality": "Betweenness Centrality (Bridge Links)",
                "node_degree": "Degree"
            },
            title="Topological Centrality Mapping"
        )
        fig_cent.update_layout(template="plotly_dark", paper_bgcolor="rgba(17, 22, 34, 0.65)", plot_bgcolor="rgba(17, 22, 34, 0.65)")
        st.plotly_chart(fig_cent, use_container_width=True)
    else:
        st.info("Insufficient graph size to plot centrality metrics.")
