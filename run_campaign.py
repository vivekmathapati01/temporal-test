"""Client script to trigger the Aura Campaign Workflow"""
import asyncio
import logging
import sys
from pathlib import Path
from datetime import timedelta

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from temporalio.client import Client
from workflows.aura_campaign_workflow import AuraCampaignWorkflow

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

async def main():
    """Trigger the Aura Campaign Workflow"""
    # Connect to Temporal server
    client = await Client.connect("localhost:7233")
    logger.info("Connected to Temporal server at localhost:7233")

    # Define campaign ID
    campaign_id = "campaign-2024-001"

    # Start the workflow
    logger.info(f"Starting AuraCampaignWorkflow for campaign: {campaign_id}")

    handle = await client.start_workflow(
        AuraCampaignWorkflow.run,
        campaign_id,
        id=f"aura-campaign-{campaign_id}",
        task_queue="aura-campaign-task-queue",
        execution_timeout=timedelta(minutes=10),
    )

    logger.info(f"Workflow started with ID: {handle.id}")
    logger.info(f"Workflow Run ID: {handle.result_run_id}")
    logger.info(f"View in Temporal UI: http://localhost:8080/namespaces/default/workflows/{handle.id}")

    # Wait for workflow to complete and get the result
    logger.info("Waiting for workflow to complete...")

    last_status = None
    while True:
        await asyncio.sleep(2)
        progress = await handle.query(AuraCampaignWorkflow.get_progress)
        if progress["status"] != last_status:
            logger.info(f"Workflow status: {progress['status']}")
            if progress["research"]:
                logger.info(f"  Research: {progress['research']}")
            if progress["prompts"]:
                logger.info(f"  Prompts: {progress['prompts']}")
            if progress["creatives"]:
                logger.info(f"  Creatives: {progress['creatives']}")
            last_status = progress["status"]
        try:
            result = await asyncio.wait_for(handle.result(), timeout=0.1)
            break
        except asyncio.TimeoutError:
            pass

    # Print the result
    logger.info("=" * 80)
    logger.info(f"WORKFLOW FINISHED: {result['status'].upper()}")
    logger.info("=" * 80)
    logger.info(f"Campaign ID: {result['campaign_id']}")
    logger.info(f"Status: {result['status']}")

    logger.info("Research Results:")
    for key, value in result['research'].items():
        logger.info(f" - {key}: {value}")

    if result['status'] == 'completed':
        logger.info(f"Prompt Result: {result['prompts']}")
        logger.info("Creatives Results:")
        for key, value in result['creatives'].items():
            logger.info(f" - {key}: {value}")
    else:
        logger.info(f"Reason: {result.get('reason', 'N/A')}")
        logger.info(f"Retry Count: {result.get('retry_count', 0)}")

    logger.info("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())