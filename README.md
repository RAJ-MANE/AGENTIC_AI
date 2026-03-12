# 🤖 AGENTIC AI

**AGENTIC_AI** is a project focused on building intelligent AI agents capable of performing tasks autonomously using modern AI frameworks, APIs, and automation tools.

The goal of this repository is to demonstrate how **Agentic AI systems** can plan, reason, and execute tasks using Large Language Models (LLMs) and external tools such as search engines, financial APIs, and other services.

---

# 🚀 Features

- 🤖 AI agents capable of autonomous task execution  
- 🔎 Web search agent for retrieving real-time information  
- 📊 Finance / Data agent for analytics and insights  
- 🧠 Multi-agent system where multiple agents collaborate  
- 💻 Interactive application interface to test agents  
- ⚡ Modular and extensible architecture  

---

# 🏗 Project Structure

```
AGENTIC_AI/
│
├── agents/                 # AI agent implementations
│   ├── web_search_agent.py
│   ├── finance_agent.py
│
├── app.py                  # Main application
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (API keys)
└── README.md               # Project documentation
```

---

# 🛠 Tech Stack

This project uses modern AI and development tools:

- Python  
- LLM APIs (OpenAI / Groq / etc.)  
- AI Agent Frameworks (Phi / LangChain)  
- DuckDuckGo Search  
- YFinance API  
- Streamlit / Web Interface  

---

# ⚙️ Installation

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/RAJ-MANE/AGENTIC_AI.git
cd AGENTIC_AI
```

---

### 2️⃣ Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows**

```bash
venv\Scripts\activate
```

**Mac / Linux**

```bash
source venv/bin/activate
```

---

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4️⃣ Setup Environment Variables

Create a `.env` file in the root directory and add your API keys.

```
OPENAI_API_KEY=your_api_key
PHI_API_KEY=your_phi_key
```

---

# ▶️ Run the Project

```bash
python app.py
```

The application will start locally.

Example:

```
http://localhost:8000
```


# 📌 Usage Examples

### Web Search Agent

```python
response = web_search_agent.print_response(
    "Latest news about Artificial Intelligence",
    stream=True
)
```

---

### Finance Agent

```python
response = finance_agent.print_response(
    "Show analyst recommendation for Tesla"
)
```

---

### Multi-Agent Query

```python
response = multi_ai_agent.print_response(
    "Summarize NVDA stock news and analyst recommendations"
)
```


# 📊 Future Improvements

- Memory-enabled AI agents  
- Retrieval Augmented Generation (RAG)  
- Autonomous task planning  
- Multi-agent collaboration system  
- Advanced UI dashboard  


# 🤝 Contributing

Contributions are welcome!

Steps:

1. Fork the repository  

2. Create a new branch

```bash
git checkout -b feature-name
```

3. Commit your changes

```bash
git commit -m "Add new feature"
```

4. Push to your branch

```bash
git push origin feature-name
```

5. Open a Pull Request


# 📜 License

This project is licensed under the **MIT License**.


# ⭐ Support

If you like this project:

⭐ Star the repository  
🍴 Fork it  
📢 Share it with others  

---

# 👨‍💻 Author

**Raj Mane**

GitHub:  
https://github.com/RAJ-MANE
