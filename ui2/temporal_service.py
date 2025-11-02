"""
This file will contain all your Temporal client logic. It's the "backend" service for your Streamlit app. Notice how we use @st.cache_resource to create a single, shared Temporal client.
"""

# temporal_service.py

import asyncio
import streamlit as st
import nest_asyncio
from temporalio.client import Client, WorkflowHandle
from workflows.aura_campaign_workflow import AuraCampaignWorkflow

# Apply nest_asyncio once, here in the service module
nest_asyncio.apply()


@st.cache_resource
def get_temporal_client() -> Client:
    """
    Creates and caches a connection to the Temporal client.
    This function is run only once.
    """
    try:
        # asyncio.run() is safe to use here because @st.cache_resource
        # ensures it only runs once at the start, not during a rerun.
        client = asyncio.run(Client.connect("localhost:7233"))
        return client
    except Exception as e:
        st.error(f"Failed to connect to Temporal: {e}")
        return None


async def _start_workflow_async(client: Client, campaign_id: str, user_input: str) -> WorkflowHandle:
    """Async helper to start the workflow."""
    return await client.start_workflow(
        AuraCampaignWorkflow.run,
        args=[campaign_id, user_input],
        id=f"aura-campaign-{campaign_id}",
        task_queue="aura-campaign-task-queue",
    )


async def _query_progress_async(handle: WorkflowHandle) -> dict | None:
    """Async helper to query the workflow."""
    try:
        return await handle.query("get_progress")
    except Exception as e:
        st.error(f"Error querying workflow progress: {e}")
        return None


async def _send_signal_async(handle: WorkflowHandle, signal_name: str, *args) -> bool:
    """Async helper to send a signal."""
    try:
        await handle.signal(signal_name, *args)
        return True
    except Exception as e:
        st.error(f"Error sending signal '{signal_name}': {e}")
        return False


async def _get_result_async(handle: WorkflowHandle):
    """Async helper to get the workflow result."""
    try:
        # Use a short timeout to avoid blocking if result isn't ready
        return await asyncio.wait_for(handle.result(), timeout=0.1)
    except asyncio.TimeoutError:
        return "Workflow result not yet available."
    except Exception as e:
        return f"Workflow failed: {e}"


# --- Synchronous Wrappers for Streamlit ---
# These run the async functions using asyncio.run()

def start_workflow(campaign_id: str, user_input: str) -> tuple[Client | None, WorkflowHandle | None]:
    """Synchronous wrapper to start workflow."""
    client = get_temporal_client()
    if not client:
        return None, None

    try:
        handle = asyncio.run(_start_workflow_async(client, campaign_id, user_input))
        return client, handle
    except Exception as e:
        st.error(f"Failed to start workflow: {e}")
        return client, None


def query_progress(handle: WorkflowHandle) -> dict | None:
    """Synchronous wrapper to query progress."""
    if not handle:
        return None
    return asyncio.run(_query_progress_async(handle))


def send_signal(handle: WorkflowHandle, signal_name: str, *args) -> bool:
    """Synchronous wrapper to send a signal."""
    if not handle:
        return False
    return asyncio.run(_send_signal_async(handle, signal_name, *args))


def get_result(handle: WorkflowHandle):
    """Synchronous wrapper to get the final result."""
    if not handle:
        return "Invalid workflow handle."
    return asyncio.run(_get_result_async(handle))