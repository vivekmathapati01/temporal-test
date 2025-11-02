"""
This file contains all your st.expander, st.form, st.status, etc. functions. It just takes data and renders it.
"""

# ui_components.py

import streamlit as st
from temporalio.client import WorkflowHandle
import temporal_service # Import our new service

def display_results(progress: dict):
    """Renders all the result expanders based on progress."""
    if progress.get("research"):
        with st.expander("Research Brief", expanded=False):
            st.write(progress["research"]["brief"])
        with st.expander("Research Concept", expanded=False):
            st.write(progress["research"]["concept"])
        with st.expander("Research Insights", expanded=False):
            st.write(progress["research"]["insights"])

    if "last_action" in st.session_state and st.session_state["last_action"]:
        st.info(st.session_state["last_action"])

    if progress.get("prompts"):
        with st.expander("Prompt Writer Result", expanded=False):
            st.write(progress["prompts"])

    if progress.get("creatives"):
        with st.expander("Creatives Email", expanded=False):
            st.write(progress["creatives"]["email"])
        with st.expander("Creatives Images", expanded=False):
            st.write(progress["creatives"]["images"])
        with st.expander("Creatives SMS", expanded=False):
            st.write(progress["creatives"]["sms"])

def display_hitl_form(handle: WorkflowHandle, progress: dict):
    """Renders the Human-in-the-Loop approval form."""
    if progress['status'] != 'waiting_for_approval':
        return

    form_key = f"approval_form_{handle.id}"
    with st.form(form_key, clear_on_submit=True):
        st.write("**Human-in-the-Loop Approval**")
        action = st.radio("Choose action:", ("Approve", "Request Changes", "Reject"))
        comments = st.text_area("Comments/Feedback:", height=100, placeholder="Comments required for 'Request Changes' or 'Reject'")
        submitted = st.form_submit_button("Submit Decision")

        if submitted:
            signal_name = None
            if action == "Approve":
                signal_name = "approved"
            elif action == "Request Changes" and comments:
                signal_name = "request_changes"
            elif action == "Reject" and comments:
                signal_name = "rejected"
            else:
                st.warning("Please provide comments for 'Request Changes' or 'Reject'.")

            if signal_name:
                # Call the service to send the signal
                success = temporal_service.send_signal(handle, signal_name, comments)
                if success:
                    st.success(f"✅ {action} submitted: {comments}")
                    st.session_state["last_action"] = f"{action}: {comments}"

def display_workflow_status(handle: WorkflowHandle, progress: dict, campaign_id: str):
    """Renders the st.status box."""
    status_map = {
        'running': ('running', '⏳'),
        'waiting_for_approval': ('running', '⏸️'),
        'completed': ('complete', '✅'),
        'failed': ('error', '❌')
    }
    state, icon = status_map.get(progress['status'], ('running', '⏳'))
    status_text = f"{icon} Workflow status: {progress['status']}"

    with st.status(status_text, expanded=True) as status_area:
        temporalurl = f"http://localhost:8080/namespaces/default/workflows/{handle.id}"
        st.write(f"[View in Temporal UI]({temporalurl})")
        st.write(f"**Campaign ID:** {campaign_id}")