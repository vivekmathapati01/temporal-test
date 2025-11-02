"""Researcher Workflow - Child Workflow that runs research activities in parallel"""
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities.research_activities import (
        run_brief_writer_activity,
        run_concept_note_activity,
        run_insight_writer_activity,
    )

@workflow.defn
class ResearcherWorkflow:
    """Child workflow that executes research activities in parallel"""

    @workflow.run
    async def run(self, campaign_id: str, user_input: str = "", feedback: str = "") -> dict:
        workflow.logger.info(f"Starting ResearcherWorkflow for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")

        # Execute all research activities in parallel using asyncio.gather
        brief_result, concept_result, insight_result = await workflow.asyncio.gather(
            workflow.execute_activity(
                run_brief_writer_activity,
                args=[campaign_id, user_input, feedback],
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            ),
            workflow.execute_activity(
                run_concept_note_activity,
                args=[campaign_id, user_input, feedback],
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            ),
            workflow.execute_activity(
                run_insight_writer_activity,
                args=[campaign_id, user_input, feedback],
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            ),
        )

        result = {
            "brief": brief_result,
            "concept": concept_result,
            "insights": insight_result,
        }

        workflow.logger.info(f"ResearcherWorkflow completed for campaign: {campaign_id}")
        return result