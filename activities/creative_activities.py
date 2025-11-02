from temporalio import activity

@activity.defn
async def run_sms_writer_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to write SMS content"""
    activity.logger.info(f"[SMS Writer] Starting to write SMS content for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[SMS Writer] Completed SMS content for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message

@activity.defn
async def run_image_generation_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to generate images"""
    activity.logger.info(f"[Image Generation] Starting to generate images for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[Image Generation] Completed images for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message

@activity.defn
async def run_email_generation_activity(campaign_id: str, user_input: str = "", feedback: str = "") -> str:
    """Activity to generate email content"""
    activity.logger.info(f"[Email Generation] Starting to generate email content for campaign: {campaign_id}. User input: {user_input} Feedback: {feedback}")
    message = f"[Email Generation] Completed email content for campaign: {campaign_id}. User input: {user_input}. Feedback: {feedback}"
    activity.logger.info(message)
    return message