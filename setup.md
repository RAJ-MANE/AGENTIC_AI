# 🛠️ AI Agent Agency: Setup Guide

Welcome to the **AI Agent Agency**! Follow these steps to set up and run your multi-agent market research and outreach system.

## 1. Prerequisites
- **Python 3.10+**: Ensure you have Python installed.
- **Ollama**: Download and install [Ollama](https://ollama.com/) for local LLM support.
- **Model**: Pull the required model (default is `llama3.2` or your choice):
  ```bash
  ollama pull llama3.2
  ```

## 2. Environment Setup
1. **Clone the repository** (or navigate to the workspace).
2. **Create a Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## 3. Configuration (`.env`)
Create a `.env` file in the root directory with the following variables:
```env
# Local LLM (Ollama)
OPENAI_API_BASE='http://localhost:11434/v1'
OPENAI_API_KEY='ollama'
OLLAMA_MODEL='llama3.2'

# Tools & Search (Required for real data)
SERPER_API_KEY='your_serper_key_here' # Or other search keys if configured
```
> [!NOTE] 
> If you don't have search API keys, the tools will fall back to simulation mode and generate high-quality mock data automatically.

## 4. Running the Demo
To generate an executive report on any topic, run:
```bash
python -m src.run_demo "Your Topic Here"
```

### Example:
```bash
python -m src.run_demo "AI in Healthcare"
```

## 5. Output
The system will generate a professional Markdown report named:
`demo_report_[Your_Topic].md`

This report includes:
- **Strategic Brief**: Trends, Sentiment, and SWOT analysis.
- **Lead List**: Targeted B2B leads.
- **Outreach Campaigns**: 5 personalized cold email drafts.
- **Clean Logs**: Full execution logs with system noise removed.

## Troubleshooting
- **Ollama Connection**: Ensure Ollama is running (`ollama serve`).
- **Missing Modules**: Run `pip install -r requirements.txt` again.
- **Slow Generation**: Local LLMs depend on your hardware (CPU/GPU).
