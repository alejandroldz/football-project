import logging
import math
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def _number(name, default, minimum):
    try:
        value = type(default)(os.getenv(name, str(default)))
        if math.isfinite(value) and value >= minimum:
            return value
    except (ValueError, OverflowError):
        pass
    logger.warning("Valor inválido en %s. Se usará %s.", name, default)
    return default


class LLMConfig:

    PROVIDER = os.getenv("LLM_PROVIDER") or "mock"
    TIMEOUT = _number("LLM_TIMEOUT", 10.0, 0.001)
    MAX_RETRIES = _number("LLM_MAX_RETRIES", 2, 0)

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    
    NVIDIA_URL = os.getenv("NVIDIA_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
    NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
    
    HF_API_KEY = os.getenv("HF_TOKEN") or os.getenv("HF_API_KEY")
    HF_MODEL = os.getenv("HF_MODEL")
    HF_PROVIDER = os.getenv("HF_PROVIDER", "auto")
    
    TEMPERATURE = _number("LLM_TEMPERATURE", 0.3, 0)
    MAX_TOKENS = _number("MAX_TOKENS", 1000, 1)
