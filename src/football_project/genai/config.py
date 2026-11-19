import os

from dotenv import load_dotenv

load_dotenv(override=True)


class LLMConfig:

    PROVIDER = os.getenv("LLM_PROVIDER", "groq")

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv(
        "GROQ_MODEL",
        "llama-3.3-70b-versatile"
    )

    HF_API_KEY = os.getenv("HF_TOKEN") or os.getenv("HF_API_KEY")
    HF_MODEL = os.getenv("HF_MODEL")
    HF_PROVIDER = os.getenv("HF_PROVIDER", "auto")
    
    TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.3))
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", 1000))