# HuggingFace Agentic Model Finder

A Streamlit app that scrapes HuggingFace daily for the latest models and helps you find the best model for your use case using Groq LLM.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set your Groq API key:
```bash
export GROQ_API_KEY=your_groq_api_key_here
```
Or create a `.env` file:
```
GROQ_API_KEY=your_groq_api_key_here
```

Get a free Groq API key at: https://console.groq.com

## Run

```bash
streamlit run app.py
```

## Features

- Scrapes HuggingFace daily for latest models (cached to avoid rate limits)
- 7 model category radio buttons
- Sub-category filtering within each category
- VRAM slider to filter models by memory requirements
- Agentic RAG: uses Groq LLM to match your use case to the best model
- Model cards with VRAM requirements, downloads, likes, and links