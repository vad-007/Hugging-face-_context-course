# Hugging Face Context Course

This repository is a collection of learning projects and examples covering LLM
agent harnesses, Model Context Protocol (MCP) servers, dataset validation,
text-processing skills, and agent workflows. Each project is kept in its own
directory and may have separate dependencies.

## Repository contents

### `Harness/` — LLM agent harness

A Python agent loop that sends prompts to Groq's OpenAI-compatible Chat
Completions API and exposes workspace and Hugging Face Hub helpers to the
model. The default model is `openai/gpt-oss-120b`.

- `nano_harness_extended.py` — the agent loop, workspace tools, HF search, and
  response execution.
- `requirements.txt` — Python dependencies for this project.
- `.env.example` — safe template for local credentials and model selection.

### `FastMCP/` — MCP server examples

Small servers and a Gradio app demonstrating MCP tools, prompts, resources,
and authentication helpers:

- `app.py` — Gradio letter-counter and text-reversal app exposed as an MCP
  server.
- `calculator_server.py` — addition and multiplication tools.
- `safe-operations_server.py` — division and JSON parsing tools.
- `file-analyzer_server.py` — file reading, line counting, and directory
  listing tools.
- `documentation_server.py` — example API documentation resources and a
  status tool.
- `Prompt_server.py` — code-review and security-audit prompt templates.
- `auth/` — an OAuth 2.0 authorization-code client with PKCE and Gradio /
  bearer-token adapters.

### `agent-activity-dashboard/` — agent event dashboard

A FastAPI receiver and Gradio dashboard for viewing recent activity events
from agent integrations. It accepts events at `POST /event`, provides
`GET /health`, and keeps a bounded in-memory event buffer.

### `hf-dataset-validation/` — dataset validation tools

CSV-focused data-quality scripts and guidance for validating datasets before
publishing or training:

- `scripts/validate_dataset.py` prints a JSON report with schema, missing
  value, duplicate-row, and empty-string information.
- `scripts/generate_report.py` prints a human-readable summary and
  recommendations.
- `SKILL.md` describes the broader validation workflow.

`test_data/hf-dataset-validation/sample.csv` is a small sample dataset used
with these scripts. The `.Cline/skills/hf-dataset-validation/` directory
contains a Cline-oriented copy of the validation skill and its helper files.

### `text-processor-plugin/` — text-processing skills

Cline skill definitions for text analysis, keyword extraction, and reading-level
estimation. The directory includes setup notes for connecting the skills to a
text-processor MCP server; that server's implementation is not included here.

### `code-quality-pipeline/` — Cline agent workflow

Cline configuration and agent instructions for a staged workflow: research,
implementation, then security and performance reviews. This directory contains
workflow configuration rather than a standalone application.

## Setup and running

Use a separate virtual environment for each Python project. For example, to
set up the Harness on Windows from the repository root:

```powershell
cd Harness
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `Harness/.env` locally:

- `LLM_API_KEY` — a Groq API key.
- `HF_TOKEN` — a Hugging Face token used by Hub search.
- `NANO_MODEL` — optional; defaults to `openai/gpt-oss-120b`.

Run the Harness from its directory:

```powershell
python nano_harness_extended.py
```

Other Python projects have their own dependency files:

| Project | Install command (from repository root) |
| --- | --- |
| FastMCP examples | `python -m pip install -r FastMCP\requirements.txt` |
| Agent activity dashboard | `python -m pip install -r agent-activity-dashboard\requirements.txt` |
| Dataset validation | `python -m pip install -r hf-dataset-validation\requirements.txt` |

After installing the relevant requirements, run the dashboard with
`python agent-activity-dashboard\app.py`. Run an MCP example with, for example,
`python FastMCP\calculator_server.py` or `python FastMCP\app.py`.

Validate the sample CSV from the repository root:

```powershell
python hf-dataset-validation\scripts\validate_dataset.py test_data\hf-dataset-validation\sample.csv
python hf-dataset-validation\scripts\generate_report.py test_data\hf-dataset-validation\sample.csv
```

## Secrets and local files

Keep API keys and tokens in local `.env` files. The repository `.gitignore`
excludes `.env` files, Python bytecode, and virtual environments. Never commit
real credentials; use `.env.example` as a template.
