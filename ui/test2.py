"""
Streamlit app with improved UX using fragments for real-time updates.
Only the progress section reruns, not the entire page.
"""

import time
import asyncio
import streamlit as st
from streamlit import fragment
import nest_asyncio
import sys
import os
from datetime import datetime

nest_asyncio.apply()
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from temporalio.client import Client
from workflows.aura_campaign_workflow import AuraCampaignWorkflow

def create_campaign_id():
    """Generates a unique campaign ID."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    epoch = int(time.time())
    return f"ura-marketing-{current_date}-{epoch}"

st.set_page_config(page_title="Aura Campaign Launcher", layout="centered")
st.title("Aura Campaign — Temporal Runner")

# Initialize session state
if "campaign_id" not in st.session_state or st.session_state.get("workflow_complete"):
    st.session_state.campaign_id = create_campaign_id()
    st.session_state["workflow_handle"] = None
    st.session_state["workflow_complete"] = False
    st.session_state["client"] = None

async def start_workflow_async(campaign_id: str, user_input: str = ""):
    """Connect to Temporal and start AuraCampaignWorkflow."""
    client = await Client.connect("localhost:7233")
    handle = await client.start_workflow(
        AuraCampaignWorkflow.run,
        args=[campaign_id, user_input],
        id=f"aura-campaign-{campaign_id}",
        task_queue="aura-campaign-task-queue",
    )
    return client, handle

def start_workflow(campaign_id: str, user_input: str = ""):
    """Synchronous wrapper to start workflow."""
    client, handle = asyncio.run(start_workflow_async(campaign_id, user_input))
    st.session_state["client"] = client
    st.session_state["workflow_handle"] = handle
    st.session_state["workflow_complete"] = False
    return handle

async def query_progress_async(handle):
    """Query workflow for progress."""
    try:
        return await handle.query("get_progress")
    except Exception as e:
        st.error(f"Error querying workflow progress: {e}")
        return None

async def send_signal_async(handle, signal_name: str, *args):
    """Send a signal to the workflow."""
    try:
        await handle.signal(signal_name, *args)
        return True
    except Exception as e:
        st.error(f"Error sending signal '{signal_name}': {e}")
        return False

@fragment(run_every="3s")  # Auto-refresh every 3 seconds - only this section!
def workflow_progress_monitor(handle):
    """
    Fragment that monitors workflow progress.
    Only this part reruns, not the entire page!
    """
    progress = asyncio.run(query_progress_async(handle))

    if not progress:
        st.warning("Could not query workflow progress...")
        return

    # Display results as they become available
    if progress.get("research"):
        with st.expander("Research Brief", expanded=False):
            st.write(progress["research"]["brief"])
        with st.expander("Research Concept", expanded=False):
            st.write(progress["research"]["concept"])
        with st.expander("Research Insights", expanded=False):
            st.write(progress["research"]["insights"])

    # Show last human action (signal: comment) immediately after the research outputs
    if "last_action" in st.session_state and st.session_state["last_action"]:
        # Display as info and ensure it's shown after research expanders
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

    # Human-in-the-loop approval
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
                    success = asyncio.run(send_signal_async(handle, signal_name, comments))
                    if success:
                        st.success(f"✅ {action} submitted: {comments}")
                        st.session_state["last_action"] = f"{action}: {comments}"

    # Status indicator
    status_map = {
        'running': ('running', '⏳'),
        'waiting_for_approval': ('running', '⏸️'),
        'completed': ('complete', ''),
        'failed': ('error', '❌')
    }
    state, icon = status_map.get(progress['status'], ('running', '⏳'))

    with st.status(f"{icon} Workflow status: {progress['status']}",  expanded=True) as status_area:
        temporalurl = f"http://localhost:8080/namespaces/default/workflows/{handle.id}"
        st.write(f"[View in Temporal UI]({temporalurl})")
        campaign_id = st.session_state.campaign_id
        st.write(f"**Campaign ID:** {campaign_id}")

    # Check for completion
    if progress['status'] not in ['running', 'waiting_for_approval']:
        st.session_state["workflow_complete"] = True
        try:
            result = asyncio.run(asyncio.wait_for(handle.result(), timeout=0.1))
            st.success("🎉 Workflow completed successfully!")
        except asyncio.TimeoutError:
            pass
        except Exception as e:
            st.error(f"Workflow failed: {e}")

# Main UI - this part only runs once per interaction
# Use stored campaign_id from session state (we'll render it inside the workflow status area)
campaign_id = st.session_state.campaign_id

# New: initial user input provided by the user before starting workflow
if "user_input" not in st.session_state:
    st.session_state["user_input"] = ""

user_input = st.text_area(label="", placeholder="Initial user input (this will be passed to activities):", value=st.session_state["user_input"])

start_button = st.button(
    "Start Campaign Workflow",
    disabled=st.session_state.get("workflow_handle") is not None,
    type="primary"
)

if start_button:
    if not campaign_id:
        st.warning("Please enter a campaign ID.")
    else:
        st.session_state["user_input"] = user_input
        with st.spinner("Starting workflow..."):
            # Pass user_input into workflow run
            handle = start_workflow(campaign_id, user_input)
            # If start_workflow had an arg for user_input, it would be passed here. The underlying start_workflow_async uses AuraCampaignWorkflow.run args list.
            # Workaround: restart the handle with user_input by directly starting with args including user_input
            if handle is None:
                st.error("Failed to start workflow handle.")

# Display progress monitor if workflow is running
if st.session_state.get("workflow_handle") and not st.session_state.get("workflow_complete"):
    st.divider()
    workflow_progress_monitor(st.session_state["workflow_handle"])
elif st.session_state.get("workflow_complete"):
    st.info("✅ Workflow has completed.")
    if "last_action" in st.session_state:
        st.info(f"Last action: {st.session_state['last_action']}")