"""Creatives Workflow - Child Workflow that runs creative generation activities in parallel"""
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities.creative_activities import (
        run_sms_writer_activity,
        run_image_generation_activity,
        run_email_generation_activity,
    )

@workflow.defn
class CreativesWorkflow:

    @workflow.run
    async def run(self, campaign_id: str, user_input: str = "", feedback: str = "") -> dict:
        workflow.logger.info(f"Starting CreativesWorkflow for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")

        # Execute all creative activities in parallel using asyncio.gather
        sms_result, image_result, email_result = await workflow.asyncio.gather(
            workflow.execute_activity(
                run_sms_writer_activity,
                args=[campaign_id, user_input, feedback],
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            ),
            workflow.execute_activity(
                run_image_generation_activity,
                args=[campaign_id, user_input, feedback],
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            ),
            workflow.execute_activity(
                run_email_generation_activity,
                args=[campaign_id, user_input, feedback],
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            ),
        )

        result = {
            "sms": sms_result,
            "images": image_result,
            "email": email_result,
        }

        workflow.logger.info(f"CreativesWorkflow completed for campaign: {campaign_id}")
        return result