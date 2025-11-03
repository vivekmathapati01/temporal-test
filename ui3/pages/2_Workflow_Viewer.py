"""
Workflow Viewer Page
View details and real-time progress of a selected workflow.
"""

import sys
import os
import nest_asyncio
import streamlit as st
from streamlit import fragment

# Ensure nested asyncio loop works in Streamlit
nest_asyncio.apply()

# Add project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from ui3.temporal_service import (
    get_workflow_handle,
    query_progress,
    terminate_workflow,
    cancel_workflow,
    send_signal
)
from ui3.ui_components import (
    render_research_results,
    render_last_action,
    render_prompts_results,
    render_creatives_results,
    render_approval_form,
    render_viewer_workflow_status,
    check_and_display_completion
)
from config.temporal_config import get_temporal_config

# Load configuration
config = get_temporal_config()

# Page configuration
st.set_page_config(page_title="Workflow Viewer", page_icon="👁️", layout="wide")

# Check if a workflow is selected
if 'selected_workflow_id' not in st.session_state:
    st.warning("No workflow selected. Please select a workflow from the dashboard.")
    if st.button("← Go to Dashboard"):
        st.switch_page("workflow_dashboard.py")
    st.stop()

workflow_id = st.session_state['selected_workflow_id']
run_id = st.session_state.get('selected_workflow_run_id')

st.title(f"👁️ Workflow Viewer: {workflow_id}")

# Navigation
col1, col2 = st.columns([1, 5])
with col1:
    if st.button("← Dashboard"):
        st.switch_page("workflow_dashboard.py")

st.divider()

# Get workflow handle
with st.spinner("Loading workflow..."):
    handle = get_workflow_handle(workflow_id, run_id)

if not handle:
    st.error("Failed to load workflow handle.")
    st.stop()

# Workflow actions
st.subheader("Workflow Actions")
col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("🔄 Refresh Now", use_container_width=True):
        st.rerun()

with col2:
    temporal_url = f"{config.temporal_ui_url}/namespaces/{config.namespace}/workflows/{workflow_id}/{run_id if run_id else ''}"
    st.link_button("🌐 Open in Temporal UI", temporal_url, use_container_width=True)

with col3:
    if st.button("🛑 Terminate Workflow", use_container_width=True, type="secondary"):
        if terminate_workflow(workflow_id, run_id, "Terminated from viewer"):
            st.success("Workflow terminated!")
            st.rerun()

with col4:
    if st.button("⚠️ Cancel Workflow", use_container_width=True, type="secondary"):
        if cancel_workflow(workflow_id, run_id):
            st.success("Workflow canceled!")
            st.rerun()

st.divider()


@fragment(run_every=f"{config.poll_interval_seconds}s")
def workflow_viewer_monitor(handle):
    """
    Fragment that monitors and displays workflow progress.
    Auto-refreshes based on config.

    Args:
        handle: Workflow handle to monitor
    """
    progress = query_progress(handle)

    if not progress:
        st.warning("Could not query workflow progress...")
        st.info("This workflow may not support the 'get_progress' query, or it has completed.")
        return

    # Render all UI components
    render_viewer_workflow_status(handle, progress, workflow_id)
    st.divider()

    render_research_results(progress)
    render_last_action()
    render_prompts_results(progress)
    render_creatives_results(progress)

    # Approval form
    render_approval_form(handle, progress)

    # Check completion
    check_and_display_completion(handle, progress)


# Main viewer
try:
    workflow_viewer_monitor(handle)
except Exception as e:
    st.error(f"Error monitoring workflow: {e}")
    st.exception(e)

# Footer
st.markdown("---")
st.caption(f"Workflow ID: `{workflow_id}`")
if run_id:
    st.caption(f"Run ID: `{run_id}`")