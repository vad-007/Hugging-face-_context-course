# Hugging Face Context Course

This repository contains projects and exercises for the Hugging Face context course.

## Harness

`Harness/` contains a Python agent harness that uses Groq's OpenAI-compatible Chat Completions API and Hugging Face Hub search.

### Setup

From the repository root, create and activate a virtual environment, then install the harness requirements:

```powershell
cd Harness
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `Harness/.env` and set:

- `LLM_API_KEY` to a Groq API key.
- `HF_TOKEN` to a Hugging Face token for Hub search.
- `NANO_MODEL` is optional; the default is `openai/gpt-oss-120b`.

Keep `.env` private; never commit API keys or tokens.

Run the harness from the `Harness` directory:

```powershell
python nano_harness_extended.py
```

The task and default model are configured near the top of `nano_harness_extended.py`.
