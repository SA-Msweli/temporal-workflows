"""Configuration management for the order processing workflow system."""

import os
from dataclasses import dataclass, field


@dataclass
class TemporalConfig:
    """Configuration for Temporal server connection."""
    host: str = field(default_factory=lambda: os.getenv("TEMPORAL_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("TEMPORAL_PORT", "7233")))
    namespace: str = field(default_factory=lambda: os.getenv("TEMPORAL_NAMESPACE", "default"))
    task_queue: str = field(default_factory=lambda: os.getenv("TEMPORAL_TASK_QUEUE", "order-processing"))
    
    @property
    def address(self) -> str:
        """Get the full Temporal server address."""
        return f"{self.host}:{self.port}"


@dataclass 
class APIConfig:
    """Configuration for external API endpoints."""
    base_url: str
    timeout: int = field(default_factory=lambda: int(os.getenv("API_TIMEOUT", "30")))
    retries: int = field(default_factory=lambda: int(os.getenv("API_RETRIES", "3")))


@dataclass
class Config:
    """Main configuration class combining all service configurations."""
    temporal: TemporalConfig = field(default_factory=TemporalConfig)
    system1_api: APIConfig = field(default_factory=lambda: APIConfig(
        base_url=os.getenv("SYSTEM1_API_URL", "http://localhost:8001")
    ))
    system2_api: APIConfig = field(default_factory=lambda: APIConfig(
        base_url=os.getenv("SYSTEM2_API_URL", "http://localhost:8002")
    ))