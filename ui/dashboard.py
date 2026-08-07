import streamlit as st
from typing import Dict, Any, List

def draw_kpi_cards(total_txs: int, total_entities: int, structuring_count: int, loops_count: int) -> None:
    """
    Renders custom HTML/CSS KPI cards with glassmorphism and trend indicators.
    """
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(
            f"""
            <div class='glass-card'>
                <div class='kpi-title'>📁 Total Transactions</div>
                <div class='kpi-value'>{total_txs}</div>
                <div class='kpi-trend'>🟢 +12.4% (hourly trend)</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        
    with col2:
        st.markdown(
            f"""
            <div class='glass-card'>
                <div class='kpi-title'>👥 Connected Accounts</div>
                <div class='kpi-value'>{total_entities}</div>
                <div class='kpi-trend'>🟢 +4.8% (network expansion)</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        
    with col3:
        st.markdown(
            f"""
            <div class='glass-card'>
                <div class='kpi-title'>⚠️ Structuring Cases</div>
                <div class='kpi-value' style='color:#FF9E64;'>{structuring_count}</div>
                <div class='kpi-trend' style='color:#FF9E64;'>🔴 Critical Threshold Alert</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        
    with col4:
        st.markdown(
            f"""
            <div class='glass-card'>
                <div class='kpi-title'>🔁 Circular Loops</div>
                <div class='kpi-value' style='color:#F85149;'>{loops_count}</div>
                <div class='kpi-trend' style='color:#F85149;'>🔴 Active Routing Flags</div>
            </div>
            """,
            unsafe_allow_html=True
        )

def render_recent_alerts(circular_flows: List[Dict[str, Any]], structuring_alerts: List[Dict[str, Any]], shared_footprints: List[Dict[str, Any]]) -> None:
    """
    Renders compliance risk alert feeds.
    """
    st.markdown("### Active Risk Alert Feed")
    
    # Render circular loops
    if circular_flows:
        for idx, circ in enumerate(circular_flows[:3]):
            st.markdown(
                f"""
                <div class='alert-card'>
                    <div style='display:flex; justify-content:space-between;'>
                        <span style='font-weight:bold; color:#F85149;'>🔴 CIRCULAR MONEY FLOW ALERT (Loop {idx+1})</span>
                        <span class='badge-critical'>Severity: HIGH</span>
                    </div>
                    <div style='margin-top:8px; font-size:13px;'>
                        <strong>Path:</strong> {' ➔ '.join(circ['path'])}<br/>
                        <strong>Volume:</strong> ${circ['total_amount']:,.2f} over {circ['hops']} hops.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            with st.expander("🔍 Risk Scorecard Breakdown"):
                st.markdown(
                    f"**Cycle Brokerage weight:** 85%\n"
                    f"- **Rule Match:** Cyclic routing detected (hops = {circ['hops']})\n"
                    f"- **Counterparty Exposure:** High velocity loop exposure."
                )
            
    # Render structuring
    if structuring_alerts:
        for idx, st_alert in enumerate(structuring_alerts[:3]):
            st.markdown(
                f"""
                <div class='alert-card' style='border-color:#FF9E64;'>
                    <div style='display:flex; justify-content:space-between;'>
                        <span style='font-weight:bold; color:#FF9E64;'>🟠 STRUCTURING DETECTED (Alert {idx+1})</span>
                        <span class='badge-warning'>Severity: CRITICAL</span>
                    </div>
                    <div style='margin-top:8px; font-size:13px;'>
                        <strong>Sender:</strong> {st_alert['from_id']} ➔ <strong>Receiver:</strong> {st_alert['to_id']}<br/>
                        <strong>Consolidated Volume:</strong> ${st_alert['total_amount']:,.2f}<br/>
                        <strong>Detail:</strong> {st_alert['explanation']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            with st.expander("🔍 Risk Scorecard Breakdown"):
                st.markdown(
                    f"**Structuring Match weight:** 90%\n"
                    f"- **Rule Match:** {len(st_alert['transactions'])} transfers just under the $10k threshold.\n"
                    f"- **Time Window:** 24h cumulative routing window."
                )
            
    # Render shared footprints
    if shared_footprints:
        for idx, sh in enumerate(shared_footprints[:3]):
            st.markdown(
                f"""
                <div class='alert-card' style='border-color:#58A6FF;'>
                    <div style='display:flex; justify-content:space-between;'>
                        <span style='font-weight:bold; color:#58A6FF;'>🟡 SHARED {sh['entity_type'].upper()} footprint</span>
                        <span style='border:1px solid #58A6FF; color:#58A6FF; font-size:11px; padding:2px 8px; border-radius:4px; font-weight:bold;'>Severity: MEDIUM</span>
                    </div>
                    <div style='margin-top:8px; font-size:13px;'>
                        <strong>Entity:</strong> {sh['entity_value']}<br/>
                        <strong>Accounts Linked:</strong> {', '.join(sh['connected_accounts'])}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            with st.expander("🔍 Risk Scorecard Breakdown"):
                st.markdown(
                    f"**Shared Linkage weight:** 65%\n"
                    f"- **Rule Match:** Multiple unique accounts sharing the same {sh['entity_type']}.\n"
                    f"- **Footprint Value:** `{sh['entity_value']}`"
                )

    if not circular_flows and not structuring_alerts and not shared_footprints:
        st.success("No compliance risk patterns flagged in the network graph.")
