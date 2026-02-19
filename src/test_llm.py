from langchain_ollama import ChatOllama
from src.config import config
import os

def test_ollama():
    print(f"Testing ChatOllama with model: {config.OLLAMA_MODEL} at {config.OLLAMA_BASE_URL}")
    llm = ChatOllama(
        model=config.OLLAMA_MODEL,
        base_url=config.OLLAMA_BASE_URL
    )
    try:
        response = llm.invoke("Hello, are you there?")
        print(f"Success! Response: {response.content}")
    except Exception as e:
        print(f"Error invoking ChatOllama: {e}")

if __name__ == "__main__":
    test_ollama()
