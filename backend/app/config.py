import os

LLM_CONFIG = {
    "model": os.getenv("LLM_MODEL", "gpt-4o")
}