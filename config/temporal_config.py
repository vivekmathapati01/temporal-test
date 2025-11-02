"""
Centralized Temporal configuration management.
Supports environment-specific settings via environment variables or config files.
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class TemporalConfig:
    """Temporal server and workflow configuration."""

    # Server connection
    server_address: str
    namespace: str

    # Task queues
    campaign_task_queue: str

    # Workflow settings
    workflow_id_prefix: str
    campaign_id_format: str

    # Timeouts (in seconds)
    workflow_execution_timeout: int
    workflow_run_timeout: int
    workflow_task_timeout: int

    # Retry policy
    max_attempts: int
    initial_interval: int
    backoff_coefficient: float
    maximum_interval: int

    # UI settings
    temporal_ui_url: str

    # Polling settings
    poll_interval_seconds: int


def get_config(environment: Optional[str] = None) -> TemporalConfig:
    """
    Get Temporal configuration based on environment.

    Priority:
    1. Environment variables
    2. Environment-specific defaults
    3. General defaults

    Args:
        environment: Environment name ('dev', 'staging', 'prod').
                    Defaults to ENVIRONMENT env var or 'dev'.

    Returns:
        TemporalConfig instance
    """
    env = environment or os.getenv("ENVIRONMENT", "dev")

    # Base configuration with defaults
    if env == "prod":
        config = _get_production_config()
    elif env == "staging":
        config = _get_staging_config()
    else:  # dev
        config = _get_development_config()

    # Override with environment variables if present
    config = _override_with_env_vars(config)

    return config


def _get_development_config() -> TemporalConfig:
    """Development environment configuration."""
    return TemporalConfig(
        # Server
        server_address="localhost:7233",
        namespace="default",

        # Task queues
        campaign_task_queue="aura-campaign-task-queue",

        # Workflow settings
        workflow_id_prefix="aura-campaign",
        campaign_id_format="ura-marketing-{date}-{epoch}",

        # Timeouts (more lenient for dev)
        workflow_execution_timeout=3600,  # 1 hour
        workflow_run_timeout=1800,  # 30 minutes
        workflow_task_timeout=10,  # 10 seconds

        # Retry policy
        max_attempts=3,
        initial_interval=1,
        backoff_coefficient=2.0,
        maximum_interval=100,

        # UI
        temporal_ui_url="http://localhost:8080",

        # Polling
        poll_interval_seconds=3,
    )


def _get_staging_config() -> TemporalConfig:
    """Staging environment configuration."""
    return TemporalConfig(
        # Server
        server_address=os.getenv("TEMPORAL_SERVER", "staging-temporal.example.com:7233"),
        namespace="staging",

        # Task queues
        campaign_task_queue="aura-campaign-task-queue-staging",

        # Workflow settings
        workflow_id_prefix="aura-campaign-staging",
        campaign_id_format="ura-marketing-{date}-{epoch}",

        # Timeouts
        workflow_execution_timeout=3600,
        workflow_run_timeout=1800,
        workflow_task_timeout=10,

        # Retry policy
        max_attempts=3,
        initial_interval=1,
        backoff_coefficient=2.0,
        maximum_interval=100,

        # UI
        temporal_ui_url=os.getenv("TEMPORAL_UI_URL", "https://staging-temporal-ui.example.com"),

        # Polling
        poll_interval_seconds=5,
    )


def _get_production_config() -> TemporalConfig:
    """Production environment configuration."""
    return TemporalConfig(
        # Server
        server_address=os.getenv("TEMPORAL_SERVER", "prod-temporal.example.com:7233"),
        namespace="production",

        # Task queues
        campaign_task_queue="aura-campaign-task-queue-prod",

        # Workflow settings
        workflow_id_prefix="aura-campaign-prod",
        campaign_id_format="ura-marketing-{date}-{epoch}",

        # Timeouts (stricter for prod)
        workflow_execution_timeout=1800,  # 30 minutes
        workflow_run_timeout=900,  # 15 minutes
        workflow_task_timeout=5,  # 5 seconds

        # Retry policy
        max_attempts=5,
        initial_interval=1,
        backoff_coefficient=2.0,
        maximum_interval=300,

        # UI
        temporal_ui_url=os.getenv("TEMPORAL_UI_URL", "https://temporal-ui.example.com"),

        # Polling
        poll_interval_seconds=5,
    )


def _override_with_env_vars(config: TemporalConfig) -> TemporalConfig:
    """
    Override configuration with environment variables if present.

    Args:
        config: Base configuration

    Returns:
        Updated configuration
    """
    return TemporalConfig(
        server_address=os.getenv("TEMPORAL_SERVER", config.server_address),
        namespace=os.getenv("TEMPORAL_NAMESPACE", config.namespace),
        campaign_task_queue=os.getenv("TEMPORAL_TASK_QUEUE", config.campaign_task_queue),
        workflow_id_prefix=os.getenv("WORKFLOW_ID_PREFIX", config.workflow_id_prefix),
        campaign_id_format=config.campaign_id_format,
        workflow_execution_timeout=int(os.getenv("WORKFLOW_EXECUTION_TIMEOUT", config.workflow_execution_timeout)),
        workflow_run_timeout=int(os.getenv("WORKFLOW_RUN_TIMEOUT", config.workflow_run_timeout)),
        workflow_task_timeout=int(os.getenv("WORKFLOW_TASK_TIMEOUT", config.workflow_task_timeout)),
        max_attempts=int(os.getenv("RETRY_MAX_ATTEMPTS", config.max_attempts)),
        initial_interval=int(os.getenv("RETRY_INITIAL_INTERVAL", config.initial_interval)),
        backoff_coefficient=float(os.getenv("RETRY_BACKOFF_COEFFICIENT", config.backoff_coefficient)),
        maximum_interval=int(os.getenv("RETRY_MAXIMUM_INTERVAL", config.maximum_interval)),
        temporal_ui_url=os.getenv("TEMPORAL_UI_URL", config.temporal_ui_url),
        poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", config.poll_interval_seconds)),
    )


# Singleton instance - lazy loaded
_config_instance: Optional[TemporalConfig] = None


def get_temporal_config(force_reload: bool = False) -> TemporalConfig:
    """
    Get singleton Temporal configuration instance.

    Args:
        force_reload: Force reload configuration from environment

    Returns:
        TemporalConfig instance
    """
    global _config_instance

    if _config_instance is None or force_reload:
        _config_instance = get_config()

    return _config_instance