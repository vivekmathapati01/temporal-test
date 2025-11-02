"""Prompt writing activity"""
import asyncio
from temporalio import activity
from temporalio import activity

@activity.defn
async def run_prompt_writer_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to write prompts for the campaign"""
    activity.logger.info(f"[Prompt Writer] Starting to write prompts for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[Prompt Writer] Completed prompts for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message
