"""
agent.py
---------
The core AI Agent.

Uses LangChain's tool-calling agent (AgentExecutor) with either
Google Gemini or OpenAI as the reasoning LLM. The LLM decides, based on
the user's query, which tool (if any) to call, executes it, and produces
a final natural-language response.

If no LLM API key is configured, a lightweight rule-based fallback router
is used instead, so the project still runs end-to-end for demo/testing.
"""

import re
import time
from typing import Dict, Any

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

from app.config import settings
from app.tools import ALL_TOOLS, _calculator, _weather, _datetime_tool, _wikipedia
from app.calculator import CalculatorError
from app.weather import WeatherServiceError
from app.wikipedia_tool import WikipediaError
from app.prompts import SYSTEM_PROMPT
from app.logger import get_logger

logger = get_logger(__name__)


def _build_llm():
    """Instantiate the configured LLM (Gemini preferred, OpenAI as fallback)."""
    if settings.LLM_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
        from langchain_google_genai import ChatGoogleGenerativeAI
        print("DEBUG MODEL:", settings.GEMINI_MODEL)
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0,
        )
    if settings.OPENAI_API_KEY:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0,
        )
    return None


class AIAgent:
    """
    Wraps a LangChain tool-calling AgentExecutor.
    Falls back to a simple regex-based router if no LLM key is configured,
    so the app remains runnable out of the box for testing.
    """

    def __init__(self) -> None:
         # Disable Gemini temporarily
        self.llm = None
        self.executor = None

        logger.warning(
             "Running in fallback mode (no LLM)."
        )

        if self.llm is not None:
            # create_agent builds a LangGraph tool-calling loop under the hood.
            # Passing the full AIMessage/ToolMessage objects back through the
            # graph (rather than hand-building message dicts) is what keeps
            # Gemini 3's `thought_signature` intact across tool-call turns —
            # see langchain-google-genai>=3.1.0 release notes.
            self.executor = create_agent(
                model=self.llm,
                tools=ALL_TOOLS,
                system_prompt=SYSTEM_PROMPT,
            )
            logger.info("AI Agent initialized with LLM provider: %s", settings.LLM_PROVIDER)
        else:
            logger.warning(
               "Running in fallback mode." 
            )

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    def run(self, query: str) -> Dict[str, Any]:
        """
        Process a user query end-to-end: select a tool, execute it,
        and return a natural language response.

        Returns:
            dict with keys: tool, response, raw_data
        """
        start = time.time()
        logger.info("User query received: %s", query)

        try:
            if self.executor is not None:
                result = self._run_with_llm(query)
            else:
                result = self._run_with_fallback(query)
        except Exception as exc:
            logger.exception("Agent failed to process query: %s", exc)
            result = {
                "tool": "None",
                "response": "Sorry, something went wrong while processing your request.",
                "raw_data": None,
            }

        elapsed = time.time() - start
        logger.info(
            "Query processed | tool=%s | time=%.3fs", result.get("tool"), elapsed
        )
        return result

    # ------------------------------------------------------------------
    # LLM-driven path (LangChain tool-calling agent)
    # ------------------------------------------------------------------
    def _run_with_llm(self, query: str) -> Dict[str, Any]:
        # create_agent expects a state dict with a "messages" list. It returns
        # the full updated message list (human -> AI tool-calls -> tool
        # results -> final AI message), which we walk to find the answer
        # and which tool(s) were actually invoked.
        state = self.executor.invoke({"messages": [HumanMessage(content=query)]})
        messages = state.get("messages", [])

        final_text = ""
        tool_used = "None"

        for msg in messages:
            # AIMessage with tool_calls tells us which tool the LLM picked
            tool_calls = getattr(msg, "tool_calls", None)
            if tool_calls:
                tool_used = tool_calls[0].get("name", tool_used)
            # The last plain-text AI message is our final answer
            if msg.__class__.__name__ == "AIMessage" and getattr(msg, "content", None):
                if isinstance(msg.content, str) and msg.content.strip():
                    final_text = msg.content

        if not final_text and messages:
            final_text = str(getattr(messages[-1], "content", ""))

        return {"tool": tool_used, "response": final_text, "raw_data": None}

    # ------------------------------------------------------------------
    # Rule-based fallback path (no LLM key configured)
    # ------------------------------------------------------------------
    def _run_with_fallback(self, query: str) -> Dict[str, Any]:
        q = query.lower().strip()

        # --- Calculator ---
        percent_match = re.search(r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)", q)
        if percent_match:
            try:
                part, whole = float(percent_match.group(1)), float(percent_match.group(2))
                value = _calculator.percentage(part, whole)
                return {
                    "tool": "Calculator",
                    "response": f"{percent_match.group(1)}% of {percent_match.group(2)} is {value}",
                    "raw_data": value,
                }
            except CalculatorError as exc:
                return {"tool": "Calculator", "response": str(exc), "raw_data": None}

        normalized = re.sub(r"(?<=\d)\s*x\s*(?=\d)", "*", q)  # "456 x 98" -> "456 * 98"
        math_expr = re.search(r"[\d\.\s\+\-\*/\^\(\)]+", normalized)
        if any(sym in normalized for sym in ["+", "-", "*", "/", "×", "sqrt", "power", "^"]) and math_expr:
            expr = normalized.replace("×", "*").replace("^", "**").replace("what is", "").strip(" ?")
            try:
                value = _calculator.evaluate(expr)
                return {"tool": "Calculator", "response": f"{value}", "raw_data": value}
            except CalculatorError as exc:
                return {"tool": "Calculator", "response": str(exc), "raw_data": None}

        # --- Weather ---
        weather_match = re.search(r"weather.*?in\s+([a-zA-Z\s]+)", q)
        if weather_match:
            city = weather_match.group(1).strip(" ?")
            try:
                data = _weather.get_weather(city)
                response = (
                    f"The weather in {data['city']} is {data['condition']} with a "
                    f"temperature of {data['temperature_c']}°C and humidity of "
                    f"{data['humidity_pct']}%."
                )
                return {"tool": "Weather", "response": response, "raw_data": data}
            except WeatherServiceError as exc:
                return {"tool": "Weather", "response": str(exc), "raw_data": None}

        # --- DateTime ---
        if "date" in q and "time" not in q:
            return {
                "tool": "DateTime",
                "response": f"Today's date is {_datetime_tool.get_date()}",
                "raw_data": None,
            }
        if "time" in q and "date" not in q:
            return {
                "tool": "DateTime",
                "response": f"The current time is {_datetime_tool.get_time()}",
                "raw_data": None,
            }
        if "day" in q or ("date" in q and "time" in q):
            info = _datetime_tool.get_datetime()
            return {
                "tool": "DateTime",
                "response": f"Today is {info['day_of_week']}, {info['date']}, and the time is {info['time']}",
                "raw_data": info,
            }

        # --- Wikipedia ---
        who_match = re.search(r"who is (.+)", q)
        what_match = re.search(r"(?:what is|tell me about) (.+)", q)
        topic = None
        if who_match:
            topic = who_match.group(1)
        elif what_match:
            topic = what_match.group(1)

        if topic:
            topic = topic.strip(" ?")
            try:
                data = _wikipedia.search(topic)
                return {"tool": "Wikipedia", "response": data["summary"], "raw_data": data}
            except WikipediaError as exc:
                return {"tool": "Wikipedia", "response": str(exc), "raw_data": None}

        return {
            "tool": "None",
            "response": (
                "I can help with calculations, weather, date/time, or quick facts. "
                "Try asking something like 'What is 45 * 78?' or 'Weather in Mumbai'."
            ),
            "raw_data": None,
        }


# Singleton instance used by the FastAPI app
agent = AIAgent()
