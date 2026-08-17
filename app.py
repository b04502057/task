import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

# Page Configuration
st.set_page_config(page_title="Personal Task & History Tracker", page_icon="📝", layout="wide")
st.title("📝 Personal Task & History Tracker")

# Google Sheets Connection
conn = st.connection("gsheets", type=GSheetsConnection)

try:
    df = conn.read(worksheet=0, ttl=0, usecols=list(range(6)))
    df = df.fillna("")
except Exception as e:
    st.error(f"Failed to connect to Google Sheets. Please check your settings and permissions: {e}")
    st.stop()

# Ensure expected schema
expected_columns = ["id", "task", "category", "created_at", "status", "completed_at"]
if df.empty or list(df.columns) != expected_columns:
    df = pd.DataFrame(columns=expected_columns)

# --- Sidebar: Add Task ---
st.sidebar.header("🙌 Add New Task")
with st.sidebar.form(key="add_task_form", clear_on_submit=True):
    task_input = st.text_input("Task Description")
    category_input = st.selectbox("Category", ["Work", "Study", "Confidential", "Urgent", "Other"])
    submit_button = st.form_submit_button("Add Task", type="primary")

    if submit_button and task_input:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # Calculate new ID
        if not df.empty and pd.to_numeric(df["id"], errors='coerce').notna().any():
            new_id = int(pd.to_numeric(df["id"]).max()) + 1
        else:
            new_id = 1
        
        new_row = pd.DataFrame([{
            "id": new_id,
            "task": task_input,
            "category": category_input,
            "created_at": now,
            "status": "Pending",
            "completed_at": ""
        }])
        
        updated_df = pd.concat([df, new_row], ignore_index=True)
        conn.update(worksheet=0, data=updated_df)
        st.cache_data.clear()
        st.sidebar.success("Task added successfully!")
        st.rerun()

# --- Main Tabs ---
tab1, tab2 = st.tabs(["📌 Pending Tasks", "📜 History & Analytics"])

with tab1:
    st.subheader("Tasks To Do")
    # Supports both English "Pending" and legacy "待處理"
    pending = df[df["status"].isin(["Pending", "待處理"])].sort_values(by="id", ascending=False)
    
    if pending.empty:
        st.info("No pending tasks right now. Time to relax!")
    else:
        for index, row in pending.iterrows():
            col1, col2, col3 = st.columns([5, 2, 1])
            col1.write(f"**[{row['category']}]** {row['task']}")
            col2.caption(f"Created: {row['created_at']}")
            if col3.button("Complete", key=f"done_{row['id']}"):
                now = datetime.now().strftime("%Y-%m-%d %H:%M")
                df.loc[df["id"] == row["id"], "status"] = "Completed"
                df.loc[df["id"] == row["id"], "completed_at"] = now
                
                conn.update(worksheet=0, data=df)
                st.cache_data.clear()
                st.rerun()

with tab2:
    st.subheader("Completion History")
    # Supports both English "Completed" and legacy "已完成"
    history = df[df["status"].isin(["Completed", "已完成"])].sort_values(by="completed_at", ascending=False)
    
    total_count = len(df)
    completed_count = len(history)
    
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Tasks", total_count)
    m2.metric("Completed Tasks", completed_count)
    m3.metric("Completion Rate", f"{(completed_count/total_count*100) if total_count > 0 else 0:.1f}%")
    
    st.divider()
    if history.empty:
        st.write("No completed tasks recorded yet.")
    else:
        for index, row in history.iterrows():
            st.success(f"✅ **[{row['category']}]** {row['task']}  \n*Created: {row['created_at']} | Completed: {row['completed_at']}*")