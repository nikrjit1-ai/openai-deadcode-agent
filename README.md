# OpenAI-Only Dead Code Agent

This project performs dead code analysis using OpenAI directly, without local static-analysis rules.

It reads Java files from a target project, sends them to OpenAI, and stores:

- JSON findings (`openai_deadcode_findings.json`)
- Markdown report (`openai_deadcode_report.md`)

## Folder

`C:\Users\nikgi\testProject\openai-deadcode-agent`

## Prerequisites

- Python installed and available as `python`
- OpenAI API key with active quota/billing

## Setup (PowerShell)

1. Move to folder:

   `cd C:\Users\nikgi\testProject\openai-deadcode-agent`

2. Create and activate virtual env:

   `python -m venv .venv`

   `.venv\Scripts\Activate.ps1`

3. Install dependency:

   `pip install -r requirements.txt`

4. Set OpenAI credentials:

   `$env:OPENAI_API_KEY="your_openai_api_key"`

   Optional:

   `$env:OPENAI_MODEL="gpt-4.1-mini"`

## Run

Analyze default sample project (`../demo-deadcode-service`):

`python main.py`

Custom target project:

`python main.py --repo-path "..\your-java-project"`

Custom output names:

`python main.py --repo-path "..\demo-deadcode-service" --json-out "result.json" --report-out "report.md"`

## Notes

- This mode is OpenAI-only; no Python AST/static dead-code logic is used.
- Accuracy depends on model reasoning and code context size.
