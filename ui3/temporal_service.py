"""
Temporal service layer for Aura Campaign Workflow.
Contains all Temporal client logic for connecting, starting workflows, querying, and signaling.
"""

import asyncio
import time
import streamlit as st
from datetime import datetime
from temporalio.client import Client
from workflows.aura_campaign_workflow import AuraCampaignWorkflow
from config.temporal_config import get_temporal_config

# Load configuration
config = get_temporal_config()


def create_campaign_id() -> str:
    """Generates a unique campaign ID."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    epoch = int(time.time())
    return f"ura-marketing-{current_date}-{epoch}"


@st.cache_resource
def get_temporal_client():
    """
    Get a cached Temporal client connection.
    Uses @st.cache_resource to create a single, shared client across reruns.
    """
    async def _connect():
        return await Client.connect(config.server_address, namespace=config.namespace)

    return asyncio.run(_connect())


async def start_workflow_async(campaign_id: str, initial_user_input: str = "") -> tuple:
    """
    Connect to Temporal and start AuraCampaignWorkflow.

    Args:
        campaign_id: Unique campaign identifier
        initial_user_input: Initial user input to pass to the workflow

    Returns:
        Tuple of (client, workflow_handle)
    """
    client = await Client.connect(config.server_address, namespace=config.namespace)
    handle = await client.start_workflow(
        AuraCampaignWorkflow.run,
        args=[campaign_id, initial_user_input],
        id=f"{config.workflow_id_prefix}-{campaign_id}",
        task_queue=config.campaign_task_queue,
    )
    return client, handle


def start_workflow(campaign_id: str, initial_user_input: str = ""):
    """
    Synchronous wrapper to start workflow.
    Updates session state with client and handle.

    Args:
        campaign_id: Unique campaign identifier
        initial_user_input: Initial user input to pass to the workflow

    Returns:
        Workflow handle
    """
    client, handle = asyncio.run(start_workflow_async(campaign_id, initial_user_input))
    st.session_state["client"] = client
    st.session_state["workflow_handle"] = handle
    st.session_state["workflow_complete"] = False
    return handle


async def query_progress_async(handle) -> dict:
    """
    Query workflow for progress using the get_progress query.

    Args:
        handle: Workflow handle

    Returns:
        Progress dictionary or None if query fails
    """
    try:
        return await handle.query("get_progress")
    except Exception as e:
        st.error(f"Error querying workflow progress: {e}")
        return None


def query_progress(handle) -> dict:
    """Synchronous wrapper to query workflow progress."""
    return asyncio.run(query_progress_async(handle))


async def send_signal_async(handle, signal_name: str, *args) -> bool:
    """
    Send a signal to the workflow.

    Args:
        handle: Workflow handle
        signal_name: Name of the signal to send
        *args: Signal arguments

    Returns:
        True if successful, False otherwise
    """
    try:
        await handle.signal(signal_name, *args)
        return True
    except Exception as e:
        st.error(f"Error sending signal '{signal_name}': {e}")
        return False


def send_signal(handle, signal_name: str, *args) -> bool:
    """Synchronous wrapper to send a signal to the workflow."""
    return asyncio.run(send_signal_async(handle, signal_name, *args))


async def check_workflow_completion(handle, timeout: float = 0.1):
    """
    Check if workflow has completed.

    Args:
        handle: Workflow handle
        timeout: Timeout in seconds for checking completion

    Returns:
        Workflow result if complete, None if still running

    Raises:
        Exception if workflow failed
    """
    return await asyncio.wait_for(handle.result(), timeout=timeout)


async def list_workflows_async(page_size: int = 100):
    """
    List all workflows from Temporal server.

    Args:
        page_size: Number of workflows to fetch per page

    Returns:
        List of workflow execution info
    """
    try:
        client = await Client.connect(config.server_address, namespace=config.namespace)
        workflows = []

        async for workflow in client.list_workflows():
            workflows.append({
                'id': workflow.id,
                'run_id': workflow.run_id,
                'workflow_type': workflow.workflow_type,
                'status': workflow.status.name,
                'start_time': workflow.start_time,
                'execution_time': workflow.execution_time,
                'close_time': workflow.close_time,
            })
            if len(workflows) >= page_size:
                break

        return workflows
    except Exception as e:
        st.error(f"Error listing workflows: {e}")
        return []


def list_workflows(page_size: int = 100):
    """Synchronous wrapper to list workflows."""
    return asyncio.run(list_workflows_async(page_size))


async def get_workflow_handle_async(workflow_id: str, run_id: str = None):
    """
    Get handle for an existing workflow.

    Args:
        workflow_id: Workflow ID
        run_id: Optional run ID

    Returns:
        Workflow handle
    """
    try:
        client = await Client.connect(config.server_address, namespace=config.namespace)
        handle = client.get_workflow_handle(workflow_id, run_id=run_id)
        return handle
    except Exception as e:
        st.error(f"Error getting workflow handle: {e}")
        return None


def get_workflow_handle(workflow_id: str, run_id: str = None):
    """Synchronous wrapper to get workflow handle."""
    return asyncio.run(get_workflow_handle_async(workflow_id, run_id))


async def terminate_workflow_async(workflow_id: str, run_id: str = None, reason: str = "Terminated by user"):
    """
    Terminate a running workflow.

    Args:
        workflow_id: Workflow ID
        run_id: Optional run ID
        reason: Reason for termination

    Returns:
        True if successful, False otherwise
    """
    try:
        client = await Client.connect(config.server_address, namespace=config.namespace)
        handle = client.get_workflow_handle(workflow_id, run_id=run_id)
        await handle.terminate(reason)
        return True
    except Exception as e:
        st.error(f"Error terminating workflow: {e}")
        return False


def terminate_workflow(workflow_id: str, run_id: str = None, reason: str = "Terminated by user"):
    """Synchronous wrapper to terminate workflow."""
    return asyncio.run(terminate_workflow_async(workflow_id, run_id, reason))


async def cancel_workflow_async(workflow_id: str, run_id: str = None):
    """
    Cancel a running workflow (graceful cancellation).

    Args:
        workflow_id: Workflow ID
        run_id: Optional run ID

    Returns:
        True if successful, False otherwise
    """
    try:
        client = await Client.connect(config.server_address, namespace=config.namespace)
        handle = client.get_workflow_handle(workflow_id, run_id=run_id)
        await handle.cancel()
        return True
    except Exception as e:
        st.error(f"Error canceling workflow: {e}")
        return False


def cancel_workflow(workflow_id: str, run_id: str = None):
    """Synchronous wrapper to cancel workflow."""
    return asyncio.run(cancel_workflow_async(workflow_id, run_id))