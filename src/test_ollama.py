from src.llm_factory import get_llm

def test_ollama():
    print("Testing Ollama connection...")
    try:
        llm = get_llm()
        print(f"LLM Initialized: {llm.model}")
        response = llm.invoke("Hello, are you running locally?")
        print("Response received:")
        print(response.content)
        print("SUCCESS: Ollama is reachable and responding.")
    except Exception as e:
        print(f"ERROR: Could not connect to Ollama. Make sure 'ollama serve' is running and the model is pulled.")
        print(f"Details: {e}")

if __name__ == "__main__":
    test_ollama()
