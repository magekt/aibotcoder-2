#!/usr/bin/env python3
"""
Enhanced Configuration Manager - Ultimate AI Coder
Advanced configuration management with dynamic updates and security
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
import logging

@dataclass
class ModelConfig:
    """Model configuration"""
    name: str
    endpoint: str
    max_tokens: int
    temperature: float
    timeout: int
    priority: int

@dataclass
class SystemConfig:
    """Complete system configuration"""
    models: Dict[str, ModelConfig]
    ollama_config: Dict[str, Any]
    api_fallback: Dict[str, Any]
    quality_thresholds: Dict[str, float]
    security_settings: Dict[str, Any]
    monitoring: Dict[str, Any]

class EnhancedConfigManager:
    """Enhanced configuration management inspired by top tools"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path) if config_path else Path("config.json")
        self.config = self._load_default_config()
        self.logger = logging.getLogger(__name__)

        if self.config_path.exists():
            self._load_user_config()

    def _load_default_config(self) -> SystemConfig:
        """Load default configuration inspired by multiple tools"""
        return SystemConfig(
            models={
                "deepseek_coder": ModelConfig(
                    name="deepseek-coder:1.3b",
                    endpoint="http://localhost:11434",
                    max_tokens=4096,
                    temperature=0.3,
                    timeout=30,
                    priority=1
                ),
                "mistral": ModelConfig(
                    name="mistral:latest",
                    endpoint="http://localhost:11434",
                    max_tokens=8192,
                    temperature=0.5,
                    timeout=45,
                    priority=2
                )
            },
            ollama_config={
                "base_url": "http://localhost:11434",
                "auto_install_models": True,
                "model_verification": True,
                "health_check_interval": 60
            },
            api_fallback={
                "enabled": True,
                "providers": {
                    "openrouter": {
                        "enabled": True,
                        "api_key_env": "OPENROUTER_API_KEY",
                        "base_url": "https://openrouter.ai/api/v1",
                        "priority": 1
                    },
                    "groq": {
                        "enabled": True,
                        "api_key_env": "GROQ_API_KEY",
                        "base_url": "https://api.groq.com/openai/v1",
                        "priority": 2
                    }
                }
            },
            quality_thresholds={
                "min_quality_score": 7.0,
                "max_complexity": 10.0,
                "min_test_coverage": 0.8,
                "performance_threshold": 5.0
            },
            security_settings={
                "api_key_encryption": True,
                "request_logging": False,
                "response_sanitization": True,
                "rate_limiting": True
            },
            monitoring={
                "enabled": True,
                "metrics_collection": True,
                "performance_tracking": True,
                "error_reporting": True
            }
        )

    def _load_user_config(self):
        """Load user configuration from file"""
        try:
            with open(self.config_path, 'r') as f:
                user_config = json.load(f)
                self._merge_config(user_config)
                self.logger.info(f"Loaded configuration from {self.config_path}")
        except Exception as e:
            self.logger.warning(f"Failed to load user config: {e}")

    def _merge_config(self, user_config: Dict[str, Any]):
        """Merge user configuration with defaults"""
        # Deep merge configuration
        if "models" in user_config:
            for model_name, model_data in user_config["models"].items():
                if model_name in self.config.models:
                    # Update existing model config
                    current = asdict(self.config.models[model_name])
                    current.update(model_data)
                    self.config.models[model_name] = ModelConfig(**current)
                else:
                    # Add new model config
                    self.config.models[model_name] = ModelConfig(**model_data)

        # Update other config sections
        for section in ["ollama_config", "api_fallback", "quality_thresholds", "security_settings", "monitoring"]:
            if section in user_config:
                current_section = getattr(self.config, section)
                if isinstance(current_section, dict):
                    current_section.update(user_config[section])

    def get_model_config(self, model_name: str) -> Optional[ModelConfig]:
        """Get configuration for specific model"""
        return self.config.models.get(model_name)

    def get_api_key(self, provider: str) -> Optional[str]:
        """Safely get API key for provider"""
        if provider not in self.config.api_fallback["providers"]:
            return None

        env_var = self.config.api_fallback["providers"][provider]["api_key_env"]
        return os.getenv(env_var)

    def save_config(self, path: Optional[str] = None):
        """Save current configuration to file"""
        save_path = Path(path) if path else self.config_path

        try:
            config_dict = asdict(self.config)
            with open(save_path, 'w') as f:
                json.dump(config_dict, f, indent=2)
            self.logger.info(f"Configuration saved to {save_path}")
        except Exception as e:
            self.logger.error(f"Failed to save configuration: {e}")
            raise

    def update_quality_threshold(self, metric: str, value: float):
        """Update quality threshold dynamically"""
        if metric in self.config.quality_thresholds:
            self.config.quality_thresholds[metric] = value
            self.logger.info(f"Updated {metric} threshold to {value}")

    def is_model_enabled(self, model_name: str) -> bool:
        """Check if model is enabled"""
        return model_name in self.config.models

    def get_fallback_providers(self) -> List[str]:
        """Get enabled fallback providers in priority order"""
        providers = []
        fallback_config = self.config.api_fallback["providers"]

        for provider, config in fallback_config.items():
            if config["enabled"] and self.get_api_key(provider):
                providers.append((provider, config["priority"]))

        # Sort by priority
        providers.sort(key=lambda x: x[1])
        return [provider[0] for provider in providers]
