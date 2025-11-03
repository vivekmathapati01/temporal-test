"""
UI components for Aura Campaign Workflow.
Contains all Streamlit UI rendering functions - expanders, forms, status displays, etc.
"""

import asyncio
import streamlit as st
from ui3.temporal_service import send_signal
from config.temporal_config import get_temporal_config

# Load configuration
config = get_temporal_config()


def render_research_results(progress: dict):
    """
    Render research results in expandable sections.

    Args:
        progress: Progress dictionary from workflow query
    """
    if progress.get("research"):
        with st.expander("Research Brief", expanded=False):
            st.write(progress["research"]["brief"])
        with st.expander("Research Concept", expanded=False):
            st.write(progress["research"]["concept"])
        with st.expander("Research Insights", expanded=False):
            st.write(progress["research"]["insights"])


def render_last_action():
    """Render the last human action (signal: comment) if available."""
    if "last_action" in st.session_state and st.session_state["last_action"]:
        st.info(st.session_state["last_action"])


def render_prompts_results(progress: dict):
    """
    Render prompt writer results in expandable section.

    Args:
        progress: Progress dictionary from workflow query
    """
    if progress.get("prompts"):
        with st.expander("Prompt Writer Result", expanded=False):
            st.write(progress["prompts"])


def render_creatives_results(progress: dict):
    """
    Render creatives results in expandable sections.

    Args:
        progress: Progress dictionary from workflow query
    """
    if progress.get("creatives"):
        with st.expander("Creatives Email", expanded=False):
            st.write(progress["creatives"]["email"])
        with st.expander("Creatives Images", expanded=False):
            st.write(progress["creatives"]["images"])
        with st.expander("Creatives SMS", expanded=False):
            st.write(progress["creatives"]["sms"])


def render_approval_form(handle, progress: dict):
    """
    Render human-in-the-loop approval form.

    Args:
        handle: Workflow handle
        progress: Progress dictionary from workflow query
    """
    if progress['status'] == 'waiting_for_approval':
        # Use a unique form key per workflow handle to avoid duplicate form key errors
        form_key = f"approval_form_{handle.id}"
        with st.form(form_key, clear_on_submit=True):
            action = st.radio("Choose action:", ("Approve", "Request Changes", "Reject"))
            comments = st.text_area("Comments/Feedback:", height=100)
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
                    st.warning("Please provide comments for changes/rejection.")

                if signal_name:
                    success = send_signal(handle, signal_name, comments)
                    if success:
                        st.success(f"✅ {action} submitted: {comments}")
                        st.session_state["last_action"] = f"{action}: {comments}"


def render_workflow_status(handle, progress: dict, campaign_id: str):
    """
    Render workflow status indicator with Temporal UI link for the main app.

    Args:
        handle: Workflow handle
        progress: Progress dictionary from workflow query
        campaign_id: Campaign ID
    """
    # Status indicator mapping
    status_map = {
        'running': ('running', '⏳'),
        'waiting_for_approval': ('running', '⏸️'),
        'completed': ('complete', '✅'),
        'failed': ('error', '❌')
    }
    state, icon = status_map.get(progress['status'], ('running', '⏳'))

    with st.status(f"{icon} Workflow status: {progress['status']}", expanded=True):
        temporal_url = f"{config.temporal_ui_url}/namespaces/{config.namespace}/workflows/{handle.id}"
        st.write(f"[View in Temporal UI]({temporal_url})")
        st.write(f"**Campaign ID:** {campaign_id}")


def render_viewer_workflow_status(handle, progress: dict, workflow_id: str):
    """
    Render workflow status indicator specifically for the viewer page.

    Args:
        handle: Workflow handle
        progress: Progress dictionary from workflow query
        workflow_id: The ID of the workflow being viewed.
    """
    # Status indicator mapping
    status_map = {
        'running': ('running', '⏳'),
        'waiting_for_approval': ('running', '⏸️'),
        'completed': ('complete', '✅'),
        'failed': ('error', '❌')
    }
    state, icon = status_map.get(progress['status'], ('running', '⏳'))

    with st.status(f"{icon} Workflow status: {progress['status']}", expanded=True):
        temporal_url = f"{config.temporal_ui_url}/namespaces/{config.namespace}/workflows/{handle.id}"
        st.write(f"[View in Temporal UI]({temporal_url})")
        st.write(f"**Workflow ID:** {workflow_id}")


def check_and_display_completion(handle, progress: dict):
    """
    Check for workflow completion and display appropriate message.

    Args:
        handle: Workflow handle
        progress: Progress dictionary from workflow query
    """
    if progress['status'] not in ['running', 'waiting_for_approval']:
        st.session_state["workflow_complete"] = True
        try:
            asyncio.run(asyncio.wait_for(handle.result(), timeout=0.1))
            st.success("🎉 Workflow completed successfully!")
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            st.error(f"Workflow failed: {e}")


def render_user_input_field() -> str:
    """
    Render user input text area for initial workflow input.

    Returns:
        User input text
    """
    if "user_input" not in st.session_state:
        st.session_state["user_input"] = ""

    return st.text_area(
        label="",
        placeholder="Initial user input (this will be passed to activities):",
        value=st.session_state["user_input"]
    )


def render_start_button() -> bool:
    """
    Render the start workflow button.

    Returns:
        True if button was clicked, False otherwise
    """
    return st.button(
        "Start Campaign Workflow",
        disabled=st.session_state.get("workflow_handle") is not None,
        type="primary"
    )


def render_completion_message():
    """Render workflow completion message with last action if available."""
    st.info("✅ Workflow has completed.")
    if "last_action" in st.session_state:
        st.info(f"Last action: {st.session_state['last_action']}")