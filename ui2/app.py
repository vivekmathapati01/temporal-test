"""
This is your main file. It's now much cleaner and acts as an "orchestrator" or "controller." It manages state and calls functions from the other two files.
"""
# app.py

import streamlit as st
from streamlit import fragment
import time
import sys
import os
from datetime import datetime

# --- Path Setup ---
# This is still needed if your modules are in a parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# --- Service/UI Imports ---
# Import *after* path setup
import temporal_service
import ui_components


def create_campaign_id():
    """Generates a unique campaign ID."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    epoch = int(time.time())
    return f"ura-marketing-{current_date}-{epoch}"


def initialize_session_state():
    """Initializes all necessary session state keys."""
    if "campaign_id" not in st.session_state or st.session_state.get("workflow_complete"):
        st.session_state.campaign_id = create_campaign_id()
        st.session_state["workflow_handle"] = None
        st.session_state["workflow_complete"] = False
        st.session_state["client"] = None
        st.session_state["user_input"] = ""
        st.session_state["last_action"] = ""


@fragment(run_every="3s")
def workflow_progress_monitor():
    """
    Fragment that monitors workflow progress.
    This fragment queries Temporal and calls UI components to render.
    """
    handle = st.session_state["workflow_handle"]
    if not handle:
        st.warning("Workflow handle not found.")
        return

    # 1. Query Data
    progress = temporal_service.query_progress(handle)
    if not progress:
        st.warning("Could not query workflow progress...")
        return

    # 2. Render Results
    ui_components.display_results(progress)

    # 3. Render HITL Form
    ui_components.display_hitl_form(handle, progress)

    # 4. Render Status
    ui_components.display_workflow_status(handle, progress, st.session_state.campaign_id)

    # 5. Manage State
    if progress['status'] not in ['running', 'waiting_for_approval']:
        st.session_state["workflow_complete"] = True
        if progress['status'] == 'completed':
            st.success("🎉 Workflow completed successfully!")
            # Optionally get final result:
            # result = temporal_service.get_result(handle)
            # st.json(result)
        else:
            st.error("Workflow failed or was rejected.")
        st.rerun()  # Rerun the whole page to show completion message


# --- Main App ---

st.set_page_config(page_title="Aura Campaign Launcher", layout="centered")
st.title("Aura Campaign — Temporal Runner")

initialize_session_state()

# --- 1. Main User Input Form ---
user_input = st.text_area(
    label="Initial Campaign Brief:",
    placeholder="e.g., 'Launch a campaign for a new credit card targeting young professionals...'",
    value=st.session_state["user_input"],
    height=150
)

start_button = st.button(
    "Start Campaign Workflow",
    disabled=st.session_state.get("workflow_handle") is not None,
    type="primary"
)

if start_button:
    if not user_input:
        st.warning("Please provide an initial campaign brief.")
    else:
        st.session_state["user_input"] = user_input
        with st.spinner("Starting workflow..."):
            client, handle = temporal_service.start_workflow(
                st.session_state.campaign_id,
                user_input
            )
            if handle:
                st.session_state["client"] = client
                st.session_state["workflow_handle"] = handle
                st.rerun()  # Rerun to show the progress monitor
            else:
                st.error("Failed to start workflow.")

# --- 2. Workflow Monitoring Section ---
if st.session_state.get("workflow_handle") and not st.session_state.get("workflow_complete"):
    st.divider()
    st.subheader("Workflow Progress")
    workflow_progress_monitor()

elif st.session_state.get("workflow_complete"):
    st.info("✅ Workflow has completed.")
    if st.session_state["last_action"]:
        st.info(f"Last action: {st.session_state['last_action']}")
    if st.button("Start New Campaign"):
        # Clear state and rerun
        st.session_state["workflow_complete"] = True  # This will trigger re-init
        st.rerun()