import streamlit as st
import pandas as pd
import logging
from datetime import datetime

# 1. System Configurations
import config
from utils.logger import setup_logger
from database.db_manager import DatabaseManager
from ingestion.ingest import IngestionService
from graph.graph_builder import GraphBuilder
from graph.graph_export import GraphExporter
from graph.graph_visualizer import GraphVisualizer

# 2. Retrievers & Risk Scorer
from retrieval.graph_retriever import GraphRetriever
from retrieval.vector_retriever import VectorRetriever
from retrieval.hybrid_retriever import HybridRetriever
from risk.scoring import RiskScorer

# 3. Agents
from llm.llm_manager import LLMManager
from agents.planner_agent import PlannerAgent
from agents.graph_agent import GraphAgent
from agents.vector_agent import VectorAgent
from agents.risk_agent import RiskAgent
from agents.entity_agent import EntityAgent
from agents.timeline_agent import TimelineAgent
from agents.memory_agent import MemoryAgent
from agents.explanation_agent import ExplanationAgent

# 4. Modular UI and Plotting components
import ui.dashboard as dashboard_ui
import ui.timeline as timeline_ui
import ui.chat as chat_ui
import ui.analytics as analytics_ui
import ui.explorer as explorer_ui
from reports.report_generator import ReportGenerator

# Initialize System Logger
logger = setup_logger("app_main", "app.log")

# Setup page layout
st.set_page_config(
    page_title="Financial Risk Intelligence Hub",
    page_icon="🛡️",
    layout="wide"
)

# Custom Stylesheet inject (Glassmorphism + hover transitions + AML badging)
st.markdown("""
<style>
    /* Global Background Adjustments */
    .stApp {
        background-color: #06090F !important;
        color: #E6EDF2 !important;
    }
    
    /* Sidebar styling background overrides */
    section[data-testid="stSidebar"] {
        background-color: #0B0E14 !important;
        border-right: 1px solid #1E232B;
    }
    
    /* Metric / Glass Card containers */
    .glass-card {
        background: rgba(15, 20, 30, 0.75);
        border: 1px solid #1E232B;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 15px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .glass-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(88, 166, 255, 0.15);
    }
    
    /* Text settings inside metric cards */
    .kpi-title {
        font-size: 12px;
        color: #8B949E;
        font-weight: bold;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .kpi-value {
        font-size: 28px;
        font-weight: 700;
        color: #58A6FF;
        margin-top: 5px;
    }
    .kpi-trend {
        font-size: 11px;
        color: #39D353;
        margin-top: 5px;
    }
    
    /* Alarm boxes details */
    .alert-card {
        background-color: rgba(248, 81, 73, 0.05);
        border: 1px solid rgba(248, 81, 73, 0.3);
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 12px;
    }
    
    /* Badges Delineations */
    .badge-critical {
        background-color: rgba(248, 81, 73, 0.15);
        color: #F85149;
        border: 1px solid #F85149;
        border-radius: 4px;
        padding: 2px 8px;
        font-size: 11px;
        font-weight: bold;
    }
    .badge-warning {
        background-color: rgba(255, 158, 100, 0.15);
        color: #FF9E64;
        border: 1px solid #FF9E64;
        border-radius: 4px;
        padding: 2px 8px;
        font-size: 11px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# 5. Service Initializations and Caching
@st.cache_resource
def init_enterprise_services() -> tuple:
    # Force cache invalidation after package update v3
    db = DatabaseManager()
    builder = GraphBuilder(db)
    exporter = GraphExporter(builder)
    vis = GraphVisualizer(builder)
    
    # Retrievers
    g_retriever = GraphRetriever(builder)
    v_retriever = VectorRetriever(db)
    scorer = RiskScorer(builder)
    h_retriever = HybridRetriever(g_retriever, v_retriever, scorer)
    
    # LLM & Agents
    llm = LLMManager()
    planner = PlannerAgent()
    g_agent = GraphAgent(g_retriever)
    v_agent = VectorAgent(v_retriever)
    r_agent = RiskAgent(scorer)
    e_agent = EntityAgent(db, llm)
    t_agent = TimelineAgent(db)
    m_agent = MemoryAgent(db)
    x_agent = ExplanationAgent(llm)
    
    # Exporter helper
    rep = ReportGenerator(db, exporter)
    
    return db, builder, exporter, vis, h_retriever, planner, g_agent, v_agent, r_agent, e_agent, t_agent, m_agent, x_agent, rep

db, builder, exporter, vis, retriever, planner, g_agent, v_agent, r_agent, e_agent, t_agent, m_agent, x_agent, report_gen = init_enterprise_services()

# Start stream ingestion background threads
if "ingestion_service" not in st.session_state:
    service = IngestionService(db)
    service.start()
    st.session_state["ingestion_service"] = service
    st.session_state["ingestion_running"] = True

# Precompute stats for KPI badges with session state caching (moved before sidebar to support AI Copilot recommendations)
if "circular_alerts" not in st.session_state:
    st.session_state["circular_alerts"] = r_agent.scorer.circular.detect()
if "structuring_alerts" not in st.session_state:
    st.session_state["structuring_alerts"] = r_agent.scorer.structuring.detect()
if "shared_footprints" not in st.session_state:
    st.session_state["shared_footprints"] = builder.detect_shared_entity_links()
if "total_txs" not in st.session_state:
    st.session_state["total_txs"] = len(db.fetch_all_transactions())

circular_alerts = st.session_state["circular_alerts"]
structuring_alerts = st.session_state["structuring_alerts"]
shared_footprints = st.session_state["shared_footprints"]
total_txs = st.session_state["total_txs"]

# --- SIDEBAR ENTERPRISE LAYOUT ---
with st.sidebar:
    st.image("https://img.icons8.com/color/120/shield.png", width=60)
    st.markdown("### 🛡️ Financial Risk Intelligence")
    
    st.markdown("---")
    # Navigation menu
    nav = st.radio(
        "Navigation",
        [
            "🏠 Dashboard",
            "📡 Live Feed",
            "🕒 Timeline Replay",
            "🕸 Knowledge Graph",
            "🔍 Entity Explorer",
            "🤖 Investigation Agent",
            "⚠ Risk Center",
            "📊 Analytics",
            "📁 Investigation History",
            "⚙ Settings"
        ]
    )

    st.markdown("---")
    st.markdown("##### System Status Indicators")
    
    # Status badges
    ingest_active = st.checkbox("Live Ingestion Status", value=st.session_state.get("ingestion_running", True))
    if ingest_active != st.session_state.get("ingestion_running", True):
        st.session_state["ingestion_running"] = ingest_active
        if ingest_active:
            st.session_state["ingestion_service"].start()
            st.success("Ingestion pipeline resumed.")
        else:
            st.session_state["ingestion_service"].stop()
            st.warning("Ingestion pipeline paused.")
            
    st.markdown("🟢 **Background Workers:** Active")
    st.markdown("🟢 **Graph Sync Status:** Synced")
    st.markdown("🟢 **Embedding Status:** Cache Active")
    st.markdown("🟢 **Database Status:** SQLite WAL")

    # Global Operations buttons
    st.markdown("---")
    if st.button("🔄 Sync Graph", use_container_width=True):
        builder.rebuild_graph()
        # Persist scores to DB
        r_agent.scorer.persist_scores_to_db()
        # Force re-computation of alerts on sync
        st.session_state["circular_alerts"] = r_agent.scorer.circular.detect()
        st.session_state["structuring_alerts"] = r_agent.scorer.structuring.detect()
        st.session_state["shared_footprints"] = builder.detect_shared_entity_links()
        st.session_state["total_txs"] = len(db.fetch_all_transactions())
        st.success("Graph topologies synchronized & alerts re-evaluated!")
        st.rerun()
        
    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()

    # --- AI COPAILOT PANEL ---
    st.markdown("---")
    st.markdown("### 🤖 FIU AI Copilot")
    with st.expander("💡 Case Recommendations", expanded=True):
        circ_target = circular_alerts[0]['path'][0] if circular_alerts else "None"
        struct_target = structuring_alerts[0]['from_id'] if structuring_alerts else "None"
        st.markdown(
            f"- **Circular Loop Exposure:** High loop detected. Prioritize tracing paths starting at `{circ_target}`.\n"
            f"- **Structuring Risk:** `{struct_target}` is flagged. Review transactional timing.\n"
            f"- **Footprint Overlaps:** {len(shared_footprints)} device/IP overlaps logged."
        )

total_entities = len(builder.G.nodes)
total_edges = len(builder.G.edges)

# --- NAVIGATION ROUTING ---

# PAGE 1: 🏠 DASHBOARD
if nav == "🏠 Dashboard":
    st.markdown("## 🏠 Compliance Dashboard Hub")
    st.markdown("---")
    
    # KPI Grid Row
    dashboard_ui.draw_kpi_cards(total_txs, total_entities, len(structuring_alerts), len(circular_alerts))
    
    # Content Row
    col1, col2 = st.columns([3, 2])
    with col1:
        st.markdown("### Real-time Ledger Stream")
        recent = db.fetch_recent_transactions(15)
        if recent:
            df_recent = pd.DataFrame(recent)
            st.dataframe(
                df_recent[["txn_id", "from_id", "to_acct_id", "amount", "channel", "note", "txn_timestamp"]],
                use_container_width=True
            )
        else:
            st.info("No transaction ledgers populated yet.")
            
    with col2:
        dashboard_ui.render_recent_alerts(circular_alerts, structuring_alerts, shared_footprints)

    # Preview Map Row
    st.markdown("---")
    st.markdown("### Graph Topology Preview")
    import streamlit.components.v1 as components
    html_code = vis.render_subgraph_to_vis(["CUST-00050", "EXT-147304"])
    components.html(html_code, height=500)

# PAGE 2: 📡 LIVE FEED
elif nav == "📡 Live Feed":
    st.markdown("## 📡 Live Ingestion Stream ledger")
    st.markdown("---")
    
    # Filtering Row
    col1, col2, col3 = st.columns(3)
    with col1:
        search_id = st.text_input("Filter by Account ID or Note:")
    with col2:
        min_val, max_val = st.slider("Filter by Amount Range ($):", 0.0, 100000.0, (0.0, 100000.0))
    with col3:
        channels_list = ["All", "web_portal", "wire_transfer", "atm", "pos_terminal"]
        channel_sel = st.selectbox("Filter by Channel:", channels_list)

    # Process filters on full ledger
    all_txs = db.fetch_all_transactions()
    if all_txs:
        df_full = pd.DataFrame(all_txs)
        
        # Apply filters
        if search_id:
            df_full = df_full[
                df_full["from_id"].str.contains(search_id, case=False, na=False) |
                df_full["to_acct_id"].str.contains(search_id, case=False, na=False) |
                df_full["note"].str.contains(search_id, case=False, na=False)
            ]
        df_full = df_full[(df_full["amount"] >= min_val) & (df_full["amount"] <= max_val)]
        if channel_sel != "All":
            df_full = df_full[df_full["channel"] == channel_sel]
            
        # Draw table
        if not df_full.empty:
            st.dataframe(
                df_full[["txn_id", "from_id", "from_acct_name", "to_acct_id", "to_acct_name", "amount", "channel", "note", "txn_timestamp"]],
                use_container_width=True
            )
        else:
            st.warning("No records matched the filter query.")
    else:
        st.info("Database is empty. Start Ingestion status on the sidebar.")

# PAGE 3: 🕒 TIMELINE REPLAY
elif nav == "🕒 Timeline Replay":
    timeline_ui.render_timeline_page(db)

# PAGE 4: 🕸 KNOWLEDGE GRAPH
elif nav == "🕸 Knowledge Graph":
    st.markdown("## 🕸️ Transaction Knowledge Graph Explorer")
    st.markdown("---")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        focus_input = st.text_input("Enter Account IDs to visualize (comma separated):", value="CUST-00050, EXT-147304")
        focus_list = [f.strip().upper() for f in focus_input.split(",") if f.strip()]
        
        import streamlit.components.v1 as components
        html_code = vis.render_subgraph_to_vis(focus_list)
        components.html(html_code, height=500)
        
    with col2:
        st.markdown("#### Topological Link details")
        if focus_list:
            for node in focus_list:
                if builder.G.has_node(node):
                    st.markdown(f"**Account: `{node}`**")
                    st.markdown(f"- **Degree:** {builder.G.degree(node)}")
                    st.markdown(f"- **Type:** {builder.G.nodes[node].get('type')}")
                    st.markdown(f"- **Risk score:** {builder.G.nodes[node].get('risk_score', 0.0):.1f}")
                    st.markdown("---")
                else:
                    st.warning(f"Node `{node}` not found in graph.")

# PAGE 5: 🔍 ENTITY EXPLORER
elif nav == "🔍 Entity Explorer":
    explorer_ui.render_entity_explorer(r_agent.scorer)

# PAGE 6: 🤖 INVESTIGATION AGENT
elif nav == "🤖 Investigation Agent":
    chat_ui.render_agent_chat(planner, retriever, x_agent, m_agent)

# PAGE 5: ⚠ RISK CENTER
elif nav == "⚠ Risk Center":
    risk_ui.render_risk_center(r_agent.scorer)

# PAGE 6: 📊 ANALYTICS
elif nav == "📊 Analytics":
    analytics_ui.render_analytics(builder, db)

# PAGE 7: 📁 INVESTIGATION HISTORY
elif nav == "📁 Investigation History":
    st.markdown("## 📁 Compliance Investigation Logs")
    st.markdown("---")
    
    logs = m_agent.fetch_recent_cases(30)
    if logs:
        for item in logs:
            with st.expander(f"🕒 `{item['investigated_at']}` | Query: **{item['query']}**"):
                st.markdown(f"**Aggregate Risk Score:** {item['risk_score']:.1f}/100 | **Confidence:** {item['confidence']:.2f}")
                st.markdown(item["response"])
    else:
        st.info("No query cases audited in historical logs.")

# PAGE 8: ⚙ SETTINGS
elif nav == "⚙ Settings":
    st.markdown("## ⚙️ Platform Settings & Heuristics Thresholds")
    st.markdown("---")
    
    st.markdown("##### Configuration Parameters")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"- **Database Path:** `{config.DB_PATH}`")
        st.markdown(f"- **Live Stream URL:** `{config.STREAM_URL}`")
        st.markdown(f"- **Sentence Transformer Model:** `{config.EMBEDDING_MODEL_NAME}`")
    with col2:
        st.markdown(f"- **Structuring Threshold Limit:** `${config.STRUCTURING_THRESHOLD:,.2f}`")
        st.markdown(f"- **High-Value Transaction Limit:** `${config.HIGH_VALUE_THRESHOLD:,.2f}`")
        st.markdown(f"- **Semantic Similarity Minimum Margin:** `{config.SIMILARITY_THRESHOLD}`")

# --- DELIVERABLES EXPORTER PANEL ---
st.markdown("---")
st.markdown("### 📥 Deliverables & Report Exporter")
col1, col2, col3, col4 = st.columns(4)

with col1:
    gexf_path = str(config.GRAPH_GEXF_PATH)
    exporter.export_gexf(gexf_path)
    with open(gexf_path, "r", encoding="utf-8") as f:
        gexf_val = f.read()
    st.download_button("📥 graph.gexf (Gephi Network)", gexf_val, file_name="graph.gexf", mime="application/xml", use_container_width=True)
    
with col2:
    json_path = str(config.GRAPH_JSON_PATH)
    exporter.export_json(json_path)
    with open(json_path, "r", encoding="utf-8") as f:
        json_val = f.read()
    st.download_button("📥 graph.json (D3 force-directed)", json_val, file_name="graph.json", mime="application/json", use_container_width=True)

with col3:
    csv_bytes = report_gen.export_csv_ledger()
    if csv_bytes:
        st.download_button("📥 transactions.csv (Excel Ledger)", csv_bytes, file_name="transactions.csv", mime="text/csv", use_container_width=True)
        
with col4:
    pdf_query = st.text_input("Enter query for PDF export:", value="Show path from Account CUST-00050 to Account EXT-147304")
    if st.button("📑 Compile Report PDF", use_container_width=True):
        plan = planner.plan(pdf_query)
        ctx = retriever.retrieve_context(plan["search_term"] or pdf_query, plan["source_acct"], plan["target_acct"])
        report = x_agent.explain_case(pdf_query, ctx)
        r_score = ctx.get("risk_profile", {}).get("risk_score", 0.0)
        conf = ctx.get("risk_profile", {}).get("confidence", 1.0)
        
        pdf_bytes = report_gen.export_pdf_report(pdf_query, report, r_score, conf)
        st.download_button("📥 Download Investigation PDF", pdf_bytes, file_name="FIU_Compliance_Report.pdf", mime="application/pdf", use_container_width=True)

# --- SYSTEM FOOTER ---
st.markdown("---")
st.markdown(
    f"<div style='display:flex; justify-content:space-between; font-size:11px; color:#8B949E;'>"
    f"<span><strong>SQLite Ingress:</strong> WAL Active</span>"
    f"<span><strong>Embedding Cache:</strong> Persistent (all-MiniLM-L6-v2)</span>"
    f"<span><strong>LLM Configuration:</strong> {'Gemini API Key Active' if config.GEMINI_API_KEY else 'Heuristic offline fallback'}</span>"
    f"<span><strong>Graph Size:</strong> {total_entities} nodes / {total_edges} edges</span>"
    f"<span><strong>Last Sync:</strong> {datetime.now().strftime('%H:%M:%S')}</span>"
    f"</div>",
    unsafe_allow_html=True
)
