"""Aura Campaign Workflow - Parent workflow orchestrating the campaign generation process"""
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities.prompt_activities import run_prompt_writer_activity
    from workflows.researcher_workflow import ResearcherWorkflow
    from workflows.creative_workflow import CreativesWorkflow


@dataclass
class ApprovalState:
    """State management for workflow approval process"""
    decision: Optional[str] = None  # Can be: "approved", "rejected", "feedback"
    feedback_message: str = ""
    retry_count: int = 0
    max_retries: int = 3
    timeout_hours: int = 24


@dataclass
class WorkflowState:
    """State management for the parent workflow"""
    research_results: Optional[dict] = None
    prompt_result: Optional[str] = None
    creatives_results: Optional[dict] = None
    status: str = "started"


@workflow.defn
class AuraCampaignWorkflow:
    """Parent workflow that orchestrates the entire campaign generation process.

    Flow:
    1. Run ResearcherWorkflow (child) in parallel
    2. Wait for human approval
    3. Run run_prompt_writer_activity (simple activity)
    4. Run CreativesWorkflow (child) in parallel
    """

    def __init__(self) -> None:
        self._approval_state = ApprovalState()
        self._workflow_state = WorkflowState()

    def _set_decision(self, decision: str, message: str = "") -> None:
        """Helper to set decision and log the action"""
        self._approval_state.decision = decision
        self._approval_state.feedback_message = message
        self._workflow_state.status = f"decision: {decision}"
        workflow.logger.info(f"Decision set to '{decision}' with message: {message}")

    def _workflow_id(self, name: str, campaign_id: str, attempt: int = None) -> str:
        """Generate workflow IDs"""
        base_id = f"{name}-workflow-{campaign_id}"
        return f"{base_id}-attempt-{attempt}" if attempt is not None else base_id

    @workflow.signal
    async def approved(self, comments: str = "") -> None:
        """Signal to approve the research results and continue workflow"""
        self._set_decision("approved", comments)

    @workflow.signal
    async def rejected(self, reason: str = "") -> None:
        """Signal to reject the research and abort workflow"""
        self._set_decision("rejected", message=reason)

    @workflow.signal
    async def request_changes(self, feedback: str) -> None:
        """Signal to provide feedback and re-run research workflow"""
        self._set_decision("feedback", message=feedback)

    @workflow.query
    def get_approval_status(self) -> dict:
        """Query to check current decision status"""
        return {
            "decision": self._approval_state.decision,
            "feedback_message": self._approval_state.feedback_message,
            "retry_count": self._approval_state.retry_count,
            "waiting_for_approval": self._approval_state.decision is None,
        }

    @workflow.query
    def get_progress(self) -> dict:
        """Query to get the current progress of the workflow."""
        return {
            "status": self._workflow_state.status,
            "research": self._workflow_state.research_results,
            "prompts": self._workflow_state.prompt_result,
            "creatives": self._workflow_state.creatives_results,
            "approval_status": self.get_approval_status(),
        }

    @workflow.run
    async def run(self, campaign_id: str, user_input: str = "") -> dict:
        """Execute the complete Aura Campaign workflow."""
        workflow.logger.info(f"Starting AuraCampaignWorkflow for campaign: {campaign_id} with user_input: {user_input}")
        self._workflow_state.status = "started"
        research_results = None

        # Loop for research phase with feedback support
        while self._approval_state.retry_count <= self._approval_state.max_retries:
            # Step 1: Execute ResearcherWorkflow
            self._workflow_state.status = f"running_research (attempt {self._approval_state.retry_count + 1})"
            workflow.logger.info(
                f"Step 1: Starting ResearcherWorkflow (attempt {self._approval_state.retry_count + 1}/{self._approval_state.max_retries})")

            if self._approval_state.retry_count > 0:
                workflow.logger.info(f"Previous feedback: {self._approval_state.feedback_message}")

            research_results = await workflow.execute_child_workflow(
                ResearcherWorkflow.run,
                args=[campaign_id, user_input, self._approval_state.feedback_message],
                id=self._workflow_id("researcher", campaign_id, self._approval_state.retry_count),
                task_queue="aura-campaign-task-queue",
                retry_policy=RetryPolicy(maximum_attempts=5),
            )
            self._workflow_state.research_results = research_results
            workflow.logger.info("ResearcherWorkflow completed")

            # Step 2: Wait for human decision (approve/reject/feedback)
            self._workflow_state.status = "waiting_for_approval"
            workflow.logger.info("Step 2: Waiting for human decision (approve/reject/feedback)...")
            workflow.logger.info(f"Research Results: {research_results}")

            # Wait for any decision signal with timeout
            await workflow.wait_condition(
                lambda: self._approval_state.decision is not None,
                timeout=timedelta(hours=self._approval_state.timeout_hours)
            )

            # Step 3: Handle decision
            if self._approval_state.decision == "approved":
                workflow.logger.info(f"Research Approved! Comments: {self._approval_state.feedback_message}")
                break  # Exit loop and continue to next steps

            elif self._approval_state.decision == "rejected":
                workflow.logger.info(f"Research rejected! Reason: {self._approval_state.feedback_message}")
                self._workflow_state.status = "rejected"
                return {
                    "campaign_id": campaign_id,
                    "status": "rejected",
                    "reason": self._approval_state.feedback_message,
                    "research": research_results,
                    "retry_count": self._approval_state.retry_count,
                }

            elif self._approval_state.decision == "feedback":
                workflow.logger.info(f"Feedback received: {self._approval_state.feedback_message}")

                # Increment and check retry limit
                self._approval_state.retry_count += 1

                if self._approval_state.retry_count > self._approval_state.max_retries:
                    workflow.logger.error(f"Max retries ({self._approval_state.max_retries}) exceeded!")
                    self._workflow_state.status = "failed"
                    return {
                        "campaign_id": campaign_id,
                        "status": "failed",
                        "reason": "Max retries exceeded",
                        "research": research_results,
                        "retry_count": self._approval_state.retry_count,
                    }

                # Reset decision and re-run research
                workflow.logger.info("Re-running research with feedback...")
                self._approval_state.decision = None
                continue

        # Step 4: Execute prompt writer activity (only if approved)
        self._workflow_state.status = "running_prompt_writer"
        workflow.logger.info("Step 3: Starting prompt writer activity")
        prompt_result = await workflow.execute_activity(
            run_prompt_writer_activity,
            args=[campaign_id, user_input, self._approval_state.feedback_message],
            start_to_close_timeout=timedelta(seconds=60),
            heartbeat_timeout=timedelta(seconds=5),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        self._workflow_state.prompt_result = prompt_result
        workflow.logger.info("Prompt writer activity completed")

        # Step 5: Execute CreativesWorkflow as a child workflow
        self._workflow_state.status = "running_creatives"
        workflow.logger.info("Step 4: Starting CreativesWorkflow (child)")
        creatives_results = await workflow.execute_child_workflow(
            CreativesWorkflow.run,
            args=[campaign_id, user_input, self._approval_state.feedback_message],
            id=self._workflow_id(name="creatives", campaign_id=campaign_id),
            task_queue="aura-campaign-task-queue",
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        self._workflow_state.creatives_results = creatives_results
        workflow.logger.info("CreativesWorkflow completed")

        # Compile final results
        self._workflow_state.status = "completed"
        final_result = {
            "campaign_id": campaign_id,
            "research": research_results,
            "prompts": prompt_result,
            "creatives": creatives_results,
            "status": "completed",
            "retry_count": self._approval_state.retry_count,
            "approval_comments": self._approval_state.feedback_message,
        }
        return final_result
