# AI Agent with Tool Calling

An intelligent AI assistant that understands a user's natural-language request,
decides which tool to use, executes it, and returns a natural language answer —
built with FastAPI, LangChain, and Google Gemini.

## 1. Project Objective

Build a production-ready AI Agent that can automatically:
1. Understand user intent from free text.
2. Select the correct tool (Calculator, Weather, DateTime, or Wikipedia) — the
   user never picks the tool manually.
3. Execute the tool safely, with graceful error handling.
4. Return a clear, natural-language response.

## 2. Architecture Diagram

```
             User
               │
               ▼
        FastAPI Endpoint (/chat)
               │
               ▼
        AI Agent (LLM - Gemini/OpenAI)
               │
     Intent & Reasoning (LangChain
     tool-calling agent)
               │
        Tool Selection
      ┌────────┼─────────┬───────────┐
      │        │         │           │
 Calculator  Weather   DateTime   Wikipedia
      │        │         │           │
      └────────┼─────────┴───────────┘
               │
               ▼
       Response Generator (LLM)
               │
               ▼
              User
```

If no LLM API key is configured, the agent automatically falls back to a
lightweight rule-based router, so the project still runs end-to-end for
testing/demo purposes without any paid API access.

## 3. Technology Stack

| Layer            | Technology                          |
|-------------------|--------------------------------------|
| API Framework     | FastAPI + Uvicorn                    |
| Agent Framework   | LangChain (tool-calling agent)       |
| LLM               | Google Gemini (`gemini-1.5-flash`) — OpenAI supported as alternative |
| Validation        | Pydantic                             |
| Config            | python-dotenv                        |
| Logging           | Python `logging` (rotating file + console) |
| Weather Data      | OpenWeatherMap (free tier)           |
| Knowledge Lookup  | Wikipedia REST API (free, no key)    |
| Optional UI       | Streamlit                            |

## 4. How the AI Agent Works

1. The user sends a query to `POST /chat`, e.g. `"What is the weather in Mumbai?"`.
2. The query is passed to `AIAgent.run()` in `app/agent.py`.
3. A LangChain **tool-calling agent** (`create_tool_calling_agent` +
   `AgentExecutor`) sends the query, the system prompt, and the list of
   available tools to the LLM.
4. The LLM reasons about intent and decides:
   - Which tool (if any) is needed.
   - What arguments to pass to it (e.g. city name, math expression).
5. LangChain executes the chosen Python function (in `app/tools.py`), which
   wraps the underlying implementation (`calculator.py`, `weather.py`,
   `datetime_tool.py`, `wikipedia_tool.py`).
6. The tool's result is sent back to the LLM, which crafts a final natural
   language response.
7. FastAPI returns `{ "tool": ..., "response": ... }` as JSON.

Every step (query, selected tool, execution time, and any errors) is logged
to both the console and `app.log`.

## 5. Tool Definitions

| Tool        | Purpose                                             | Example Query                  |
|-------------|------------------------------------------------------|---------------------------------|
| Calculator  | +, -, *, /, %, sqrt, power                           | "What is 45 * 78?"             |
| Weather     | Live temperature, humidity, condition for a city     | "Weather in Mumbai"            |
| DateTime    | Current date / time / day of week                    | "What day is today?"           |
| Wikipedia   | Short factual/biographical summaries (optional tool) | "Who is APJ Abdul Kalam?"      |

## 6. Installation

### Prerequisites
- Python 3.12+
- pip
- (Optional) A free [Google AI Studio](https://aistudio.google.com/app/apikey) Gemini API key
- (Optional) A free [OpenWeatherMap](https://openweathermap.org/api) API key

### Steps

```bash
# 1. Clone / unzip the project, then move into it
cd AI-Agent

# 2. Create a virtual environment
python -m venv venv

# 3. Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Copy the environment template and fill in your keys
cp .env.example .env      # on Windows: copy .env.example .env
```

## 7. API Setup

- **Gemini (recommended, free tier available):**
  Visit https://aistudio.google.com/app/apikey → create a key → paste into
  `GEMINI_API_KEY` in `.env`.
- **OpenAI (alternative):**
  Visit https://platform.openai.com/api-keys → create a key → paste into
  `OPENAI_API_KEY` and set `LLM_PROVIDER=openai` in `.env`.
- **OpenWeatherMap (for the Weather tool):**
  Visit https://openweathermap.org/api → sign up → copy your default API key
  → paste into `WEATHER_API_KEY` in `.env`. New keys can take up to ~1 hour
  to activate.
- **Wikipedia tool** needs no key — it uses the public Wikipedia REST API.

## 8. Environment Variables

See `.env.example` for the full list. Key variables:

| Variable            | Description                                  |
|----------------------|-----------------------------------------------|
| `LLM_PROVIDER`       | `gemini` or `openai`                          |
| `GEMINI_API_KEY`     | Your Gemini API key                           |
| `OPENAI_API_KEY`     | Your OpenAI API key                           |
| `WEATHER_API_KEY`    | Your OpenWeatherMap API key                   |
| `LOG_LEVEL`          | `INFO`, `DEBUG`, `WARNING`, etc.              |
| `HOST` / `PORT`      | Server bind address/port (default `0.0.0.0:8000`) |

## 9. Run Commands

```bash
# Start the FastAPI backend
uvicorn app.main:app --reload

# (Optional) In a second terminal, start the Streamlit UI
streamlit run streamlit_app.py
```

The API will be available at: `http://localhost:8000`
Interactive Swagger docs: `http://localhost:8000/docs`

## 10. API Endpoints

### `GET /health`
Health check.

**Response**
```json
{ "status": "running" }
```

### `POST /chat`
Main agent endpoint.

**Request**
```json
{ "query": "What's the weather in Delhi?" }
```

**Response**
```json
{
  "success": true,
  "tool": "Weather",
  "response": "The weather in Delhi is Clear Sky with a temperature of 32°C and humidity of 40%.",
  "raw_data": { "city": "Delhi", "temperature_c": 32, "humidity_pct": 40, "condition": "Clear Sky" }
}
```

## 11. Example Requests & Responses

| Query | Tool Selected | Example Response |
|---|---|---|
| `What is 25 × 78?` | Calculator | `1950` |
| `Find 25% of 640` | Calculator | `25% of 640 is 160.0` |
| `Weather in Mumbai` | Weather | `30°C, Humidity 74%, Haze` |
| `Today's date` | DateTime | `18 July 2026` |
| `Who is Elon Musk?` | Wikipedia | Short biography summary |
| `abc++` | Calculator | `{"success": false, "message": "Invalid mathematical expression."}` |

More examples are in `sample_outputs/sample_outputs.json`, and a ready-to-import
Postman collection is provided as `AI-Agent.postman_collection.json`.

## 12. Error Handling

- **Invalid math expression:** returns `{"success": false, "message": "Invalid mathematical expression."}`
- **Weather API failure / missing key:** returns `{"success": false, "message": "Weather service unavailable."}`
- **Any unhandled tool exception:** logged with full traceback, user gets a
  friendly generic error message instead of a raw stack trace.

## 13. Project Structure

```
AI-Agent/
│
├── app/
│   ├── main.py           # FastAPI app & routes
│   ├── agent.py           # Core AI Agent (LangChain tool-calling)
│   ├── tools.py            # LangChain @tool wrappers
│   ├── weather.py          # Weather tool implementation
│   ├── calculator.py       # Calculator tool implementation
│   ├── datetime_tool.py    # Date/Time tool implementation
│   ├── wikipedia_tool.py   # Wikipedia tool implementation (optional tool)
│   ├── prompts.py          # System / router prompts
│   ├── config.py           # Env var loading
│   ├── logger.py           # Logging setup
│   └── models.py           # Pydantic request/response schemas
│
├── screenshots/            # Add your own screenshots here
├── sample_outputs/         # Example request/response pairs
├── streamlit_app.py        # Optional chat UI
├── AI-Agent.postman_collection.json
├── README.md
├── requirements.txt
└── .env.example
```

## 14. Future Improvements

- Add conversation memory (multi-turn context) using LangChain's memory modules.
- Add a currency converter and unit converter tool.
- Cache Weather/Wikipedia responses to reduce API calls.
- Add authentication (API key) on the FastAPI endpoints.
- Add automated tests (pytest) with mocked external API calls.
- Deploy via Docker + a cloud host (Render/Railway/AWS).
- Stream the LLM's response token-by-token to the Streamlit UI.

## 15. Troubleshooting

**Error: `400 Function call is missing a thought_signature` (Gemini 3 models)**
Gemini 3's "thinking" models attach a hidden `thought_signature` to every
function/tool call, which must be echoed back on the next turn to keep the
reasoning chain valid. Older versions of `langchain-google-genai` (< 3.1.0)
don't capture or forward this field, so tool calls fail with a 400 error.
This project is already pinned to `langchain-google-genai==4.2.7` (with a
matching `langchain==1.3.14` / `langchain-core==1.4.9`) in `requirements.txt`,
which handles this automatically — just make sure you installed from the
provided `requirements.txt` rather than an older cached environment. If you
still hit this after upgrading, don't hand-build `AIMessage`/tool-result
objects yourself; always pass the full message objects the agent returns
back into the next call so the signature isn't dropped.

## 16. Interview Questions & Answers

**Q1: How does the agent decide which tool to call?**
A: The user's query and the system prompt (describing each tool's purpose and
parameters) are sent to the LLM via LangChain's `create_tool_calling_agent`.
The LLM has been given each tool's docstring/schema, and — using its own
reasoning — outputs a structured "tool call" (tool name + arguments) rather
than plain text when it determines a tool is needed. LangChain's
`AgentExecutor` then invokes the corresponding Python function, collects its
result, and can iterate (call another tool or produce a final answer).

**Q2: What happens if no LLM key is available — does the whole system break?**
A: No. `agent.py` checks for `GEMINI_API_KEY`/`OPENAI_API_KEY` at startup. If
neither is set, it switches to a deterministic, regex/keyword-based router
(`_run_with_fallback`) that mimics tool selection without an LLM. This keeps
the API testable in offline/demo environments.

**Q3: Why not just use Python's `eval()` for the calculator?**
A: `eval()` can execute arbitrary code, which is a serious security risk if
user input reaches it. Instead, `calculator.py` parses the expression into an
AST (`ast.parse`) and only evaluates a whitelist of safe operators
(`+ - * / ** %`) and functions (`sqrt`, `power`, `abs`), rejecting anything
else with a `CalculatorError`.

**Q4: How is tool selection different from simple keyword matching?**
A: Keyword matching (like the fallback router) is brittle — it breaks on
paraphrased or ambiguous queries. The LLM-based agent instead uses semantic
understanding: it can correctly route "How hot is it in Pune right now?" to
the Weather tool even though it doesn't contain the word "weather", because
the LLM understands intent, not just literal keywords.

**Q5: How do you prevent the agent from calling the wrong tool or hallucinating parameters?**
A: Each tool has a strict docstring describing its expected input format and
use cases (this becomes the tool's JSON schema for the LLM). We also set
`temperature=0` on the LLM to reduce randomness in tool selection, and wrap
every tool call in try/except so a bad parameter (e.g. an unparseable
expression) returns a controlled error message instead of crashing.

**Q6: How would you scale this to support more tools?**
A: Add a new function to `tools.py` decorated with `@tool`, giving it a clear
docstring, then add it to the `ALL_TOOLS` list. No changes are needed to
`agent.py` — the LLM automatically considers any tool in that list based on
its description.

**Q7: How is logging used for debugging/observability here?**
A: `logger.py` configures a logger that writes to both the console and a
rotating file (`app.log`), capped at 2MB per file with 3 backups. Every
request logs the incoming query, the tool selected, execution time, and any
errors (with full stack trace via `logger.exception`), which is enough to
audit and debug agent decisions after the fact.

**Q8: What are the security considerations in this project?**
A: (1) No `eval()` — AST-based safe math parsing. (2) API keys are loaded
from `.env` and never hard-coded or logged. (3) CORS is currently open (`*`)
for local development — should be restricted to specific origins in
production. (4) Input validation via Pydantic on the `/chat` endpoint.
(5) All external API calls (Weather, Wikipedia) have timeouts to avoid
hanging requests.
