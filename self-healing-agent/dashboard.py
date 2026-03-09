import streamlit as st
import json
import os
import pandas as pd

st.set_page_config(page_title="Agent Dashboard", layout="wide", page_icon="🤖")

st.title("🤖 Self-Healing Developer Agent - Mission Control")
st.markdown("Monitor intercepted errors, LLM analysis, and automatically applied fixes.")

history_file = "history.json"

def load_data():
    if not os.path.exists(history_file):
        return []
    try:
        with open(history_file, "r") as f:
            content = f.read()
            if content.strip():
                return json.loads(content)
    except Exception as e:
        st.error(f"Error reading history: {e}")
    return []

history_data = load_data()

if not history_data:
    st.info("No agent history found. Run commands through `python main.py` to see them appear here!")
else:
    df = pd.DataFrame(history_data)
    
    # Calculate metrics
    total_runs = len(df)
    successful_runs = len(df[df["status"] == "Success"])
    healed_runs = len(df[df["status"].str.startswith("Healed")])
    failed_fixes = len(df[df["status"] == "Failed to apply fix"])
    rejected_fixes = len(df[df["status"] == "Rejected by User"])
    errors_detected = total_runs - successful_runs

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Executions", total_runs)
    col2.metric("Errors Detected", errors_detected)
    col3.metric("Successfully Auto-Healed", healed_runs)
    col4.metric("User Rejections", rejected_fixes)

    st.subheader("Recent Activity Log")
    
    # Reverse to show newest first
    df = df.iloc[::-1].reset_index(drop=True)
    
    # Simple display table
    display_df = df[["timestamp", "command", "status", "fix"]]
    st.dataframe(display_df, use_container_width=True)

    st.subheader("Detailed Error Reports")
    for i, row in df.iterrows():
        if row["status"] != "Success":
            with st.expander(f"[{row['timestamp']}] Command: {row['command']} ({row['status']})"):
                st.code(row["error"], language="bash")
                if row["fix"]:
                    st.markdown("**Suggested Fix Applied:**")
                    st.code(row["fix"], language="bash")
