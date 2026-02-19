from src.config import config

def get_llm():
    """
    Returns the model name string for CrewAI (LiteLLM) to use Ollama directly.
    Requires 'litellm' to be installed.
    """
    return f"ollama/{config.OLLAMA_MODEL}"
