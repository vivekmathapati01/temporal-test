"""
Streamlit app to start AuraCampaignWorkflow and display progress + activity outputs.

- Text input + Submit button to start workflow
- Status placeholder updated while workflow runs (uses query get_approval_status)
- Final outputs shown in individual expanders (research, prompts, creatives)

Note: This file uses asyncio.run to call temporalio async client functions synchronously from Streamlit.
If your temporalio client API differs (method names like describe_workflow_execution), adapt accordingly.
"""

import time
import asyncio
import streamlit as st
import nest_asyncio
import sys
import os
from datetime import datetime

# Ensure nested asyncio loop works in Streamlit notebooks/process
nest_asyncio.apply()

# Add project root to the Python path.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Imports for Temporal client
from temporalio.client import Client

# Add import for the registered workflow class (use the callable instead of string)
from workflows.aura_campaign_workflow import AuraCampaignWorkflow

def create_campaign_id():
    """Generates a unique campaign ID."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    epoch = int(time.time())
    return f"ura-marketing-{current_date}-{epoch}"

st.set_page_config(page_title="Aura Campaign Launcher", layout="centered")

# UI
st.title("Aura Campaign — Temporal Runner")

# Generate and display the campaign ID
if "campaign_id" not in st.session_state or st.session_state.get("workflow_complete"):
    st.session_state.campaign_id = create_campaign_id()
    st.session_state["workflow_handle"] = None
    st.session_state["workflow_complete"] = False


campaign_id = st.text_input("Campaign ID", value=st.session_state.campaign_id, disabled=True)
start_button = st.button("Start Campaign Workflow", disabled=st.session_state.get("workflow_handle") is not None)

if "workflow_handle" not in st.session_state:
    st.session_state["workflow_handle"] = None
    st.session_state["client"] = None
    st.session_state["run_id"] = None
    st.session_state["workflow_complete"] = False

async def start_workflow_async(campaign_id: str):
    """Connect to Temporal and start AuraCampaignWorkflow; return (client, handle)."""
    client = await Client.connect("localhost:7233")
    # Start workflow using the registered workflow callable (not a string path)
    handle = await client.start_workflow(
        AuraCampaignWorkflow.run,
        args=[campaign_id],
        id=f"aura-campaign-{campaign_id}",
        task_queue="aura-campaign-task-queue",
    )
    return client, handle

def start_workflow(campaign_id: str):
    """Synchronous wrapper to start workflow via asyncio.run"""
    client, handle = asyncio.run(start_workflow_async(campaign_id))
    st.session_state["client"] = client
    st.session_state["workflow_handle"] = handle
    st.session_state["workflow_complete"] = False  # Reset completion flag
    # store run_id if available
    st.session_state["run_id"] = getattr(handle, "run_id", getattr(handle, "result_run_id", None))
    return handle

async def query_progress_async(handle):
    """Query workflow for progress using the get_progress query."""
    try:
        return await handle.query("get_progress")
    except Exception as e:
        st.error(f"Error querying workflow progress: {e}")
        return None

def send_signal(handle, signal_name: str, *args):
    """Synchronous wrapper to send a signal."""
    return asyncio.run(send_signal_async(handle, signal_name, *args))

async def send_signal_async(handle, signal_name: str, *args):
    """Send a signal to the workflow."""
    try:
        await handle.signal(signal_name, *args)
        st.success(f"Signal '{signal_name}' sent successfully.")
    except Exception as e:
        st.error(f"Error sending signal '{signal_name}': {e}")

def poll_and_display_progress(handle):
    """Poll the workflow for progress and display updates in the UI."""
    st.markdown(f"**Workflow started!** View in Temporal UI: [http://localhost:8080/namespaces/default/workflows/{handle.id}](http://localhost:8080/namespaces/default/workflows/{handle.id})")

    # Placeholders for dynamic content
    results_placeholder = st.empty()
    approval_placeholder = st.empty()
    status_placeholder = st.empty()

    # Query workflow for progress
    progress = asyncio.run(query_progress_async(handle))
    if not progress:
        status_placeholder.warning("Could not query workflow progress. Retrying...")
        time.sleep(5)
        st.rerun()
        return

    # Display results
    with results_placeholder.container():
        if progress.get("research"):
            with st.expander("Research Brief", expanded=True):
                st.write_stream(stream_text(progress["research"]["brief"]))
            with st.expander("Research Concept", expanded=True):
                st.write(progress["research"]["concept"])
            with st.expander("Research Insights", expanded=True):
                st.write(progress["research"]["insights"])

        if "last_action" in st.session_state:
            st.info(st.session_state["last_action"])
            del st.session_state["last_action"]

        if progress.get("prompts"):
            with st.expander("Prompt Writer Result", expanded=True):
                st.write(progress["prompts"])
        if progress.get("creatives"):
            with st.expander("Creatives Email", expanded=True):
                st.write(progress["creatives"]["email"])
            with st.expander("Creatives Images", expanded=True):
                st.write(progress["creatives"]["images"])
            with st.expander("Creatives SMS", expanded=True):
                st.write(progress["creatives"]["sms"])

    # Handle Human-in-the-loop for approval
    if progress['status'] == 'waiting_for_approval':
        with approval_placeholder.form("approval_form", clear_on_submit=True):
            st.subheader("Human Approval Required")
            st.write("Review the research results above and take an action.")
            action = st.radio("Choose action:", ("Approve", "Request Changes", "Reject"))
            comments = st.text_area("Comments/Feedback/Reason for Rejection:", height=100)
            submitted = st.form_submit_button("Submit Decision")

            if submitted:
                signal_name = ""
                if action == "Approve":
                    signal_name = "approved"
                    send_signal(handle, signal_name, comments)
                elif action == "Request Changes":
                    if not comments:
                        st.warning("Please provide feedback for the requested changes.")
                    else:
                        signal_name = "request_changes"
                        send_signal(handle, signal_name, comments)
                elif action == "Reject":
                    if not comments:
                        st.warning("Please provide a reason for rejection.")
                    else:
                        signal_name = "rejected"
                        send_signal(handle, signal_name, comments)

                if signal_name:
                    st.session_state["last_action"] = f"{signal_name}: {comments}"
                    # Brief pause to allow signal to be processed before next rerun
                    time.sleep(2)
                    st.rerun()

    status_placeholder.status(f"Workflow status: {progress['status']}", expanded=True)

    # Check for workflow completion
    if progress['status'] != 'waiting_for_approval':
        try:
            result = asyncio.run(asyncio.wait_for(handle.result(), timeout=0.1))
            st.session_state["workflow_complete"] = True
            status_placeholder.success("Workflow completed!")
        except asyncio.TimeoutError:
            # Not finished yet, schedule a rerun to poll again
            time.sleep(5)
            st.rerun()
        except Exception as e:
            status_placeholder.error(f"Workflow failed: {e}")
            st.session_state["workflow_complete"] = True

def stream_text(text: str):
    """Generates and yields text chunks with a delay."""
    for word in text.split(" "):
        yield word + " "
        time.sleep(0.02)

if start_button and not st.session_state.get("workflow_handle"):
    if not campaign_id:
        st.warning("Please enter a campaign id.")
    else:
        handle = start_workflow(campaign_id)
        poll_and_display_progress(handle)

if st.session_state.get("workflow_handle"):
    if not st.session_state.get("workflow_complete"):
        # poll_and_display_progress(st.session_state.get("workflow_handle"))
        poll_and_display_progress(st.session_state["workflow_handle"])
        print("hello")
    else:
        st.info("Workflow has completed.")
        # Optionally display final results here from handle.result() if needed
        if "last_action" in st.session_state:
            st.info(st.session_state["last_action"])
            del st.session_state["last_action"]