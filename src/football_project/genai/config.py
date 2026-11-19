import os

from dotenv import load_dotenv

load_dotenv(override=True)


class LLMConfig:

    PROVIDER = os.getenv("LLM_PROVIDER", "groq")

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    
    NVIDIA_URL = os.getenv("NVIDIA_URL", "https://integrate.api.nvidia.com/v1")
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
    NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
    
    HF_API_KEY = os.getenv("HF_TOKEN") or os.getenv("HF_API_KEY")
    HF_MODEL = os.getenv("HF_MODEL")
    HF_PROVIDER = os.getenv("HF_PROVIDER", "auto")
    
    TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.3))
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", 1000))