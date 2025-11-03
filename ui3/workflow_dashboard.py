"""
Home page - Workflow Dashboard
Lists all Temporal workflows with their status.
"""

import sys
import os
import nest_asyncio
import streamlit as st
from datetime import datetime

# Ensure nested asyncio loop works in Streamlit
nest_asyncio.apply()

# Add project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ui3.temporal_service import list_workflows, terminate_workflow, cancel_workflow
from config.temporal_config import get_temporal_config

# Load configuration
config = get_temporal_config()

# Page configuration
st.set_page_config(
    page_title="Workflow Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Aura Campaign Workflow Dashboard")

# Add navigation info
st.markdown("""
Welcome to the Workflow Management Dashboard!

Use the sidebar to:
- **🚀 Start New Workflow** - Launch a new campaign workflow
- **📊 Dashboard** - View all workflows (this page)
""")

st.divider()

# Refresh button
col1, col2, col3 = st.columns([1, 1, 4])
with col1:
    if st.button("🔄 Refresh", type="primary"):
        st.rerun()
with col2:
    auto_refresh = st.checkbox("Auto-refresh (10s)", value=False)

st.divider()

# Fetch workflows
with st.spinner("Loading workflows..."):
    workflows = list_workflows(page_size=100)

if not workflows:
    st.info("No workflows found. Start a new workflow from the sidebar!")
else:
    st.success(f"Found {len(workflows)} workflow(s)")

    # Filter options
    st.subheader("Filters")
    col1, col2, col3 = st.columns(3)

    with col1:
        status_filter = st.multiselect(
            "Filter by Status",
            options=list(set([w['status'] for w in workflows])),
            default=None
        )

    with col2:
        workflow_type_filter = st.multiselect(
            "Filter by Type",
            options=list(set([w['workflow_type'] for w in workflows])),
            default=None
        )

    with col3:
        search_query = st.text_input("Search by Workflow ID", "")

    # Apply filters
    filtered_workflows = workflows
    if status_filter:
        filtered_workflows = [w for w in filtered_workflows if w['status'] in status_filter]
    if workflow_type_filter:
        filtered_workflows = [w for w in filtered_workflows if w['workflow_type'] in workflow_type_filter]
    if search_query:
        filtered_workflows = [w for w in filtered_workflows if search_query.lower() in w['id'].lower()]

    st.divider()

    # Display workflows in a table format
    st.subheader(f"Workflows ({len(filtered_workflows)})")

    for idx, workflow in enumerate(filtered_workflows):
        with st.container():
            # Status emoji
            status_emoji = {
                'RUNNING': '🟢',
                'COMPLETED': '✅',
                'FAILED': '❌',
                'TERMINATED': '🛑',
                'CANCELED': '⚠️',
                'TIMED_OUT': '⏱️',
                'CONTINUED_AS_NEW': '🔄'
            }.get(workflow['status'], '⚪')

            # Workflow header
            col1, col2, col3, col4 = st.columns([3, 2, 2, 2])

            with col1:
                st.markdown(f"### {status_emoji} {workflow['id']}")
                st.caption(f"Type: {workflow['workflow_type']}")

            with col2:
                st.metric("Status", workflow['status'])

            with col3:
                if workflow['start_time']:
                    start_time_str = workflow['start_time'].strftime("%Y-%m-%d %H:%M:%S")
                    st.caption(f"Started: {start_time_str}")
                if workflow['close_time']:
                    close_time_str = workflow['close_time'].strftime("%Y-%m-%d %H:%M:%S")
                    st.caption(f"Completed: {close_time_str}")

            with col4:
                # Action buttons
                view_button = st.button(
                    "👁️ View Details",
                    key=f"view_{workflow['id']}_{idx}",
                    use_container_width=True
                )

                if view_button:
                    # Store workflow ID in session state and switch page
                    st.session_state['selected_workflow_id'] = workflow['id']
                    st.session_state['selected_workflow_run_id'] = workflow['run_id']
                    st.switch_page("pages/2_Workflow_Viewer.py")

                # Terminate/Cancel buttons for running workflows
                if workflow['status'] == 'RUNNING':
                    col_a, col_b = st.columns(2)
                    with col_a:
                        if st.button("🛑 Terminate", key=f"terminate_{workflow['id']}_{idx}", use_container_width=True):
                            if terminate_workflow(workflow['id'], workflow['run_id'], "Terminated from dashboard"):
                                st.success(f"Terminated workflow: {workflow['id']}")
                                st.rerun()
                    with col_b:
                        if st.button("⚠️ Cancel", key=f"cancel_{workflow['id']}_{idx}", use_container_width=True):
                            if cancel_workflow(workflow['id'], workflow['run_id']):
                                st.success(f"Canceled workflow: {workflow['id']}")
                                st.rerun()

            # Workflow details expander
            with st.expander("More Details"):
                detail_col1, detail_col2 = st.columns(2)
                with detail_col1:
                    st.write(f"**Workflow ID:** `{workflow['id']}`")
                    st.write(f"**Run ID:** `{workflow['run_id']}`")
                with detail_col2:
                    # Calculate duration
                    if workflow['start_time']:
                        if workflow['close_time']:
                            # Completed workflow
                            duration = (workflow['close_time'] - workflow['start_time']).total_seconds()
                            st.write(f"**Duration:** {duration:.2f}s")
                        elif workflow['status'] == 'RUNNING':
                            # Running workflow
                            from datetime import datetime, timezone
                            current_time = datetime.now(timezone.utc)
                            duration = (current_time - workflow['start_time']).total_seconds()
                            st.write(f"**Running for:** {duration:.2f}s")

                    # Link to Temporal UI
                    temporal_url = f"{config.temporal_ui_url}/namespaces/{config.namespace}/workflows/{workflow['id']}/{workflow['run_id']}"
                    st.markdown(f"[View in Temporal UI →]({temporal_url})")

        st.divider()

# Auto-refresh functionality
if auto_refresh:
    import time
    time.sleep(10)
    st.rerun()

# Footer
st.markdown("---")
st.caption(f"Connected to: {config.server_address} | Namespace: {config.namespace}")