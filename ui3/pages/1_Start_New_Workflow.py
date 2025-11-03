"""
Start New Workflow Page
Allows users to start a new Aura Campaign Workflow.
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

# Import service and UI components
from ui3.temporal_service import (
    create_campaign_id,
    start_workflow,
    query_progress
)
from ui3.ui_components import (
    render_research_results,
    render_last_action,
    render_prompts_results,
    render_creatives_results,
    render_approval_form,
    render_workflow_status,
    check_and_display_completion,
    render_user_input_field,
    render_completion_message
)
from config.temporal_config import get_temporal_config

# Load configuration
config = get_temporal_config()

# Page configuration
st.set_page_config(page_title="Start New Workflow", page_icon="🚀", layout="centered")
st.title("🚀 Start New Campaign Workflow")


def initialize_session_state():
    """Initialize session state variables."""
    if "campaign_id" not in st.session_state or st.session_state.get("workflow_complete"):
        st.session_state.campaign_id = create_campaign_id()
        st.session_state["workflow_handle"] = None
        st.session_state["workflow_complete"] = False
        st.session_state["client"] = None


@fragment(run_every=f"{config.poll_interval_seconds}s")  # Auto-refresh from config
def workflow_progress_monitor(handle):
    """
    Fragment that monitors workflow progress.
    Only this part reruns, not the entire page!

    Args:
        handle: Workflow handle to monitor
    """
    progress = query_progress(handle)

    if not progress:
        st.warning("Could not query workflow progress...")
        return

    # Render all UI components
    render_research_results(progress)
    render_last_action()
    render_prompts_results(progress)
    render_creatives_results(progress)
    render_approval_form(handle, progress)
    render_workflow_status(handle, progress, st.session_state.campaign_id)
    check_and_display_completion(handle, progress)


def main():
    """Main application logic."""
    # Initialize session state
    initialize_session_state()

    # Get campaign ID from session state
    campaign_id = st.session_state.campaign_id

    # Render user input field
    user_input = render_user_input_field()

    # Render start button
    start_button = st.button(
        "Start Campaign Workflow",
        disabled=st.session_state.get("workflow_handle") is not None,
        type="primary"
    )

    # Handle workflow start
    if start_button:
        if not campaign_id:
            st.warning("Please enter a campaign ID.")
        else:
            st.session_state["user_input"] = user_input
            with st.spinner("Starting workflow..."):
                handle = start_workflow(campaign_id, user_input)
                if handle is None:
                    st.error("Failed to start workflow handle.")
                else:
                    st.success(f"Workflow started! ID: {campaign_id}")

    # Display progress monitor if workflow is running
    if st.session_state.get("workflow_handle") and not st.session_state.get("workflow_complete"):
        st.divider()
        workflow_progress_monitor(st.session_state["workflow_handle"])
    elif st.session_state.get("workflow_complete"):
        render_completion_message()

        # Option to return to dashboard
        if st.button("← Back to Dashboard"):
            st.switch_page("workflow_dashboard.py")


if __name__ == "__main__":
    main()