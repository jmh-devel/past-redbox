"""
Configuration loader
"""

import yaml
import os
import logging

logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file"""
    
    if not os.path.exists(config_path):
        logger.error(f"Configuration file not found: {config_path}")
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Resolve environment variables
        config = _resolve_env_vars(config)
        
        logger.info(f"Configuration loaded from {config_path}")
        return config
    
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        raise


def _resolve_env_vars(config: dict) -> dict:
    """Resolve environment variable references in config"""
    
    # LLM API key
    if "llm" in config and "api_key_env" in config["llm"]:
        env_var = config["llm"]["api_key_env"]
        config["llm"]["api_key"] = os.getenv(env_var, "")
    
    # Controller API key
    if "controller" in config and "api_key_env" in config["controller"]:
        env_var = config["controller"]["api_key_env"]
        config["controller"]["api_key"] = os.getenv(env_var, "")
    
    return config
