"""Research-related activities for the Researcher Workflow"""
import asyncio
from temporalio import activity

@activity.defn
async def run_brief_writer_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to write a brief for the campaign"""
    activity.logger.info(f"[Brief Writer] Starting to write brief for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[Brief Writer] Completed brief for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message

@activity.defn
async def run_concept_note_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to create a concept note"""
    activity.logger.info(f"[Concept Note] Starting to create concept note for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[Concept Note] Completed concept note for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message

@activity.defn
async def run_insight_writer_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to generate insights"""
    activity.logger.info(f"[Insight Writer] Starting to generate insights for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[Insight Writer] Completed insights for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message