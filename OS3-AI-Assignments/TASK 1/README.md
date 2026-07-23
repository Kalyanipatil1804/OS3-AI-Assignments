# LLM Observability & Logging — Setup Guide (Laptop, step by step)

This project is a small CLI chat app wrapped with observability: every LLM
call logs its **prompt, response, latency, and approximate token usage** as
structured JSON. It works in **MOCK MODE with zero setup** (no API key
needed) so you can test everything first, then switch to LIVE MODE with a
real API key whenever you're ready.

---

## Step 1 — Install Python
Check if you already have Python 3.9+:
```bash
python3 --version
```
If it's missing or older, download from https://www.python.org/downloads/
(Windows/Mac) or use your package manager on Linux (`sudo apt install python3 python3-pip`).

## Step 2 — Unzip the project and open a terminal there
Unzip the provided folder, then `cd` into it, e.g.:
```bash
cd llm_observability_project
```

## Step 3 — Create a virtual environment (keeps dependencies isolated)
```bash
python3 -m venv venv
```
Activate it:
- **Mac/Linux**: `source venv/bin/activate`
- **Windows (PowerShell)**: `venv\Scripts\Activate.ps1`

You'll see `(venv)` appear in your terminal prompt when it's active.

## Step 4 — Install dependencies
```bash
pip install -r requirements.txt
```
This installs the `anthropic` SDK and `python-dotenv`.

## Step 5 — Test it WITHOUT an API key (Mock Mode)
This runs the whole logging pipeline with fake responses, so you can see
exactly what gets logged before spending any API credits:
```bash
python3 test_app.py
```
Expected output: `All checks passed`, plus latency/token numbers.

Then try the interactive app itself:
```bash
python3 app.py
```
Type any question, press Enter, and you'll see a response plus a line like:
```
[latency=250.23ms | tokens_in=6 | tokens_out=12 | status=success]
```
Type `exit` to quit. Check the generated log file:
```bash
cat logs/app.log
```
You'll see one JSON object per call — that's your structured, machine-readable log.

## Step 6 — (Optional) Switch to LIVE MODE with a real API key
1. Get an API key from https://console.anthropic.com (Account → API Keys).
2. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
3. Open `.env` and paste your key:
   ```
   ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxx
   ```
4. Run the app again:
   ```bash
   python3 app.py
   ```
   It will now say `LIVE MODE` and give you real answers with **exact**
   token counts returned by the API.

## Step 7 — Read the observability strategy
Open `OBSERVABILITY.md` — this is the documentation deliverable explaining
*why* each field is logged, how latency/tokens are measured, privacy
considerations, and how this would scale to a production monitoring stack.

## Step 8 — (Optional) Analyze the logs
Since logs are JSON lines, you can quickly analyze them, e.g. with `jq`:
```bash
# Average latency across all calls
cat logs/app.log | jq -s 'map(.latency_ms) | add/length'

# Total tokens used
cat logs/app.log | jq -s 'map(.tokens_total) | add'

# Just the errors
cat logs/app.log | jq 'select(.status=="error")'
```

---

## Troubleshooting
- **`ModuleNotFoundError: No module named 'anthropic'`** → make sure your
  venv is activated (`source venv/bin/activate`) and re-run `pip install -r requirements.txt`.
- **App says MOCK MODE even after adding a key** → check the `.env` file is
  named exactly `.env` (not `.env.txt`) and is in the same folder as `app.py`.
- **Windows execution-policy error activating venv** → run PowerShell as
  admin once and execute: `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`.

## What to submit for the assignment
- **Logging-enabled application** → the whole `llm_observability_project/` folder
  (`app.py`, `llm_client.py`, `logger_config.py`, plus a sample `logs/app.log`
  you generate by running it).
- **Documentation of observability strategy** → `OBSERVABILITY.md`.
