import streamlit as st
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
from typing import Dict, Any, List
from risk.scoring import RiskScorer

def render_entity_explorer(scorer: RiskScorer) -> None:
    st.markdown("## 🔍 Suspicious Entity Explorer & Evidence Graph")
    st.markdown("---")
    
    # Pre-populate some suspicious accounts
    accounts = [n for n, attr in scorer.builder.G.nodes(data=True) if attr.get("type") == "account"]
    default_acct = "CUST-00050" if "CUST-00050" in accounts else (accounts[0] if accounts else "")
    
    col_input, col_info = st.columns([1, 2])
    with col_input:
        target_acct = st.text_input("Enter Target Account ID to Investigate:", value=default_acct).strip().upper()
        
    if not target_acct:
        st.info("Please enter a valid Account ID to load evidence.")
        return
        
    if not scorer.builder.G.has_node(target_acct):
        st.error(f"Account ID `{target_acct}` does not exist in the active Knowledge Graph.")
        return
        
    # --- CALCULATE SCORECARD BREAKDOWN ---
    scorecard = scorer.calculate_score(target_acct)
    risk_score = scorecard.get("risk_score", 0.0)
    confidence = scorecard.get("confidence", 0.90)
    reasons = scorecard.get("triggered_rules", [])
    
    col1, col2 = st.columns([2, 3])
    
    # Column 1: Risk Score Breakdown
    with col1:
        st.markdown(f"### 📊 Risk Score Breakdown: `{target_acct}`")
        
        st.markdown(
            f"<div class='glass-card' style='text-align:center; border-left:5px solid {'#F85149' if risk_score >= 70 else '#FF9E64' if risk_score >= 40 else '#39D353'};'>"
            f"<span style='font-size:14px; color:#8B949E;'>Composite Risk Rating</span><br/>"
            f"<span style='font-size:36px; font-weight:bold; color:{'#F85149' if risk_score >= 70 else '#FF9E64' if risk_score >= 40 else '#39D353'};'>{risk_score:.1f}/100</span><br/>"
            f"<span style='font-size:12px; color:#8B949E;'>Confidence Score: {confidence:.2f}</span>"
            f"</div>",
            unsafe_allow_html=True
        )
        
        st.markdown("#### Risk Dimension Weights")
        
        # Calculate heuristics for visual indicators
        in_degree = scorer.builder.G.in_degree(target_acct)
        out_degree = scorer.builder.G.out_degree(target_acct)
        
        # 1. Centrality Weight (0-100 scale)
        cent_val = min(100.0, (in_degree + out_degree) * 10)
        st.write(f"🌐 **Direct Connections density:** {in_degree + out_degree} links")
        st.progress(int(cent_val))
        
        # 2. Transaction Velocity (0-100 scale based on edges count)
        velocity_val = min(100.0, out_degree * 15)
        st.write(f"⚡ **Velocity Frequency:** {out_degree} transfers out")
        st.progress(int(velocity_val))
        
        # 3. Compliance Warnings
        st.markdown("#### Triggered Rules List")
        if reasons:
            for rule in reasons:
                severity = "badge-critical" if "circular" in rule.lower() or "structuring" in rule.lower() else "badge-warning"
                st.markdown(f"- <span class='{severity}'>{rule}</span>", unsafe_allow_html=True)
        else:
            st.markdown("🟢 No automated compliance rule flags triggered.")
            
    # Column 2: Evidence Graph Viewer
    with col2:
        st.markdown("### 🕸️ Interactive Local Evidence Graph")
        st.markdown("Displays the local ego-network (1-hop neighbors) representing device sharing, IP footprints, and immediate transaction counterparties. Zoom/Pan to explore.")
        
        # Build ego-network using networkx
        G = scorer.builder.G
        neighbors = list(G.neighbors(target_acct))
        in_neighbors = [u for u, v in G.in_edges(target_acct)]
        ego_nodes = list(set([target_acct] + neighbors + in_neighbors))
        
        # Build node objects for vis.js
        vis_nodes = []
        vis_edges = []
        
        for node in ego_nodes:
            attr = G.nodes[node]
            ntype = attr.get("type", "account")
            label = node
            
            # Config based on type & risk
            if ntype == "account":
                scorecard_n = scorer.calculate_score(node)
                score = scorecard_n.get("risk_score", 0.0)
                
                # Color code risk
                if score >= 70.0:
                    color = {"background": "#F85149", "border": "#FF7B72", "highlight": {"background": "#FF7B72", "border": "#FF9E64"}}
                elif score >= 40.0:
                    color = {"background": "#FF9E64", "border": "#FFAE74", "highlight": {"background": "#FFAE74", "border": "#FFC084"}}
                else:
                    color = {"background": "#39D353", "border": "#56E373", "highlight": {"background": "#56E373", "border": "#75F090"}}
                
                size = 28 if node == target_acct else 20
                shape = "dot"
                title = f"<b>Account:</b> {node}<br/><b>Risk Score:</b> {score:.1f}/100<br/><b>Type:</b> Account Holder"
            else:
                color = {"background": "#1F6FEB", "border": "#58A6FF", "highlight": {"background": "#58A6FF", "border": "#79C0FF"}}
                size = 15
                
                # Shapes for attributes
                if ntype == "device":
                    shape = "triangle"
                    label = f"Device\n{node}"
                elif ntype == "ip":
                    shape = "diamond"
                    label = f"IP\n{node}"
                elif ntype == "wallet":
                    shape = "star"
                    label = f"Wallet\n{node}"
                elif ntype == "card":
                    shape = "hexagon"
                    label = f"Card\n{node}"
                else:
                    shape = "square"
                    label = f"Link\n{node}"
                    
                title = f"<b>Linked Attribute:</b> {node}<br/><b>Type:</b> {ntype.upper()}"
                
            vis_nodes.append({
                "id": node,
                "label": label,
                "shape": shape,
                "size": size,
                "color": color,
                "title": title,
                "font": {"color": "#C9D1D9", "size": 10, "face": "Courier New"}
            })
            
        # Build edge objects
        for u, v, key, data in G.subgraph(ego_nodes).edges(data=True, keys=True):
            etype = data.get("type", "link")
            amount = data.get("amount")
            
            if etype == "TRANSFER":
                label = f"${amount:,.0f}"
                color = {"color": "#FF9E64", "highlight": "#FFAE74"}
                width = 2
                arrows = "to"
                title = f"<b>Transfer:</b> ${amount:,.2f}<br/><b>Time:</b> {data.get('timestamp')}<br/><b>Note:</b> {data.get('note', '')}"
            else:
                label = etype.upper()
                color = {"color": "#8B949E", "highlight": "#C9D1D9"}
                width = 1
                arrows = ""
                title = f"<b>Topological Link:</b> {etype.upper()}"
                
            vis_edges.append({
                "from": u,
                "to": v,
                "label": label,
                "color": color,
                "width": width,
                "arrows": arrows,
                "title": title,
                "font": {"color": "#8B949E", "size": 8, "align": "middle"}
            })
            
        # Render vis.js network via HTML component
        import json
        import streamlit.components.v1 as components
        
        nodes_json = json.dumps(vis_nodes)
        edges_json = json.dumps(vis_edges)
        
        vis_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
            <style type="text/css">
                #mynetwork {{
                    width: 100%;
                    height: 480px;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    background-color: #0b0f19;
                    border-radius: 12px;
                }}
                /* Tooltip custom styling */
                div.vis-tooltip {{
                    background-color: rgba(22, 27, 34, 0.95) !important;
                    border: 1px solid #30363d !important;
                    color: #c9d1d9 !important;
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif !important;
                    padding: 8px !important;
                    border-radius: 6px !important;
                    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.5) !important;
                }}
            </style>
        </head>
        <body>
            <div id="mynetwork"></div>
            <script type="text/javascript">
                var container = document.getElementById('mynetwork');
                var data = {{
                    nodes: new vis.DataSet({nodes_json}),
                    edges: new vis.DataSet({edges_json})
                }};
                var options = {{
                    nodes: {{
                        borderWidth: 2,
                        shadow: true,
                        font: {{
                            multi: true
                        }}
                    }},
                    edges: {{
                        shadow: true,
                        smooth: {{
                            type: 'dynamic'
                        }}
                    }},
                    physics: {{
                        barnesHut: {{
                            gravitationalConstant: -1800,
                            centralGravity: 0.3,
                            springLength: 90,
                            springConstant: 0.04,
                            damping: 0.09,
                            avoidOverlap: 0.15
                        }},
                        stabilization: {{
                            iterations: 100
                        }}
                    }},
                    interaction: {{
                        hover: true,
                        tooltipDelay: 100
                    }}
                }};
                var network = new vis.Network(container, data, options);
            </script>
        </body>
        </html>
        """
        components.html(vis_html, height=500)
