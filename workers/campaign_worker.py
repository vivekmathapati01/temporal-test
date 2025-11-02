"""Worker for running Aura Campaign Workflows"""
import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from temporalio.client import Client
from temporalio.worker import Worker

from workflows.aura_campaign_workflow import AuraCampaignWorkflow
from workflows.researcher_workflow import ResearcherWorkflow
from workflows.creative_workflow import CreativesWorkflow
from activities.creative_activities import (
    run_sms_writer_activity,
    run_image_generation_activity,
    run_email_generation_activity,
)
from activities.research_activities import (
    run_brief_writer_activity,
    run_concept_note_activity,
    run_insight_writer_activity,
)
from activities.prompt_activities import run_prompt_writer_activity
from config.temporal_config import get_temporal_config

# Load configuration
config = get_temporal_config()


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

async def main():
    """Start the Temporal worker"""
    # Connect to Temporal server using config
    client = await Client.connect(config.server_address, namespace=config.namespace)
    logger.info(f"Connected to Temporal server at {config.server_address}")
    logger.info(f"Using namespace: {config.namespace}")

    # Create worker
    worker = Worker(
        client,
        task_queue=config.campaign_task_queue,
        workflows=[
            AuraCampaignWorkflow,
            ResearcherWorkflow,
            CreativesWorkflow,
        ],
        activities=[
            run_brief_writer_activity,
            run_concept_note_activity,
            run_insight_writer_activity,
            run_prompt_writer_activity,
            run_sms_writer_activity,
            run_image_generation_activity,
            run_email_generation_activity,
        ],
    )

    logger.info(f"Worker started on task queue: {config.campaign_task_queue}")
    logger.info("Registered workflows: AuraCampaignWorkflow, ResearcherWorkflow, CreativesWorkflow")
    logger.info("Registered 7 activities")
    logger.info("Worker is running. Press Ctrl+C to stop.")

    # Run the worker
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())