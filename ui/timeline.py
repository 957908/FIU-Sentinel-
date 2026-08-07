import streamlit as st
import pandas as pd
import time
from typing import List, Dict, Any
from database.db_manager import DatabaseManager

def render_timeline_page(db: DatabaseManager) -> None:
    st.markdown("## 🕒 Chronological Fund Flow Replay")
    st.markdown("---")
    st.markdown("Select a transaction window and use the slider to replay the fund flow sequence chronologically.")
    
    txs = db.fetch_all_transactions()
    if not txs:
        st.info("No transaction ledger records populated yet.")
        return
        
    df = pd.DataFrame(txs).sort_values(by="txn_timestamp").reset_index(drop=True)
    total_steps = len(df)
    
    # 1. Slider control
    step = st.slider("Select Replay Step:", 1, min(total_steps, 50), min(total_steps, 20))
    
    # Slice dataframe up to selected step
    sub_df = df.iloc[:step]
    
    # Play animation checkbox
    if st.checkbox("▶ Auto Replay (Playback Animation)"):
        play_speed = st.slider("Playback Speed (seconds per step):", 0.1, 2.0, 0.5)
        progress_bar = st.progress(0)
        
        # We run a loop to animate steps up to the selected value
        status_text = st.empty()
        for idx in range(step):
            progress_bar.progress((idx + 1) / step)
            row = df.iloc[idx]
            status_text.markdown(
                f"### Step {idx+1}: `{row['from_id']}` ➔ `{row['to_acct_id']}`\n"
                f"**Amount:** `${row['amount']:,.2f}` | **Timestamp:** `{row['txn_timestamp']}`"
            )
            time.sleep(play_speed)
            
    st.markdown("### Reconstructed Flow History")
    for idx, row in sub_df.iterrows():
        direction_arrow = "➔"
        st.markdown(
            f"""
            <div style='background-color:#161B22; padding:10px 15px; border-radius:6px; border-left:4px solid #10B981; margin-bottom:8px;'>
                <span style='color:#8B949E; font-size:11px;'>Step {idx+1} | {row['txn_timestamp']}</span><br/>
                <strong style='color:#58A6FF;'>{row['from_id']}</strong> {direction_arrow} 
                <strong style='color:#FF9E64;'>{row['to_acct_id']}</strong><br/>
                <span style='font-size:14px; font-weight:bold;'>Amount: ${row['amount']:,.2f}</span> | 
                <span style='font-size:12px; color:#8B949E;'>Channel: {row['channel']} | Note: <em>{row['note']}</em></span>
            </div>
            """,
            unsafe_allow_html=True
        )

def render_chronological_timeline(timeline: List[Dict[str, Any]], account_id: str) -> None:
    """
    Renders chronological sequence list in Streamlit.
    """
    if not timeline:
        st.info("No transaction timeline events found for the specified account.")
        return
        
    st.markdown(f"### Reconstructed Transaction Sequence for **{account_id}**")
    for item in timeline:
        direction_color = "#39D353" if item["direction"] == "IN" else "#FF7B72"
        st.markdown(
            f"📅 `{item['timestamp']}` | "
            f"<span style='color:{direction_color}; font-weight:bold;'>{item['direction']}</span> | "
            f"**${item['amount']:,.2f}** | "
            f"Counterparty: `{item['to'] if item['direction'] == 'OUT' else item['from']}` | "
            f"Note: *{item['note']}*",
            unsafe_allow_html=True
        )
