"""
tools.py
---------
Wraps our raw tool implementations (calculator.py, weather.py,
datetime_tool.py, wikipedia_tool.py) as LangChain @tool functions so the
LLM-based agent can call them via tool-calling.
"""

from langchain_core.tools import tool

from app.calculator import Calculator, CalculatorError
from app.weather import WeatherTool, WeatherServiceError
from app.datetime_tool import DateTimeTool
from app.wikipedia_tool import WikipediaTool, WikipediaError
from app.logger import get_logger

logger = get_logger(__name__)

_calculator = Calculator()
_weather = WeatherTool()
_datetime_tool = DateTimeTool()
_wikipedia = WikipediaTool()


@tool
def calculator_tool(expression: str) -> str:
    """
    Evaluate a mathematical expression and return the numeric result.
    Supports +, -, *, /, %, ** (power), and sqrt(x).
    Example inputs: "45 * 78", "sqrt(16)", "2 ** 10".
    For percentage questions like '25% of 640', convert to "25/100*640" first.
    """
    try:
        result = _calculator.evaluate(expression)
        return f"{result}"
    except CalculatorError as exc:
        logger.error("Calculator tool error: %s", exc)
        return f"ERROR: {exc}"


@tool
def weather_tool(city: str) -> str:
    """
    Get the current live weather for a given city name.
    Returns temperature (Celsius), humidity (%), and condition.
    Example input: "Mumbai"
    """
    try:
        data = _weather.get_weather(city)
        return (
            f"City: {data['city']}, Temperature: {data['temperature_c']}°C, "
            f"Humidity: {data['humidity_pct']}%, Condition: {data['condition']}"
        )
    except WeatherServiceError as exc:
        logger.error("Weather tool error: %s", exc)
        return f"ERROR: {exc}"


@tool
def datetime_tool(query_type: str = "both") -> str:
    """
    Get the current date and/or time.
    query_type can be "date", "time", or "both".
    """
    try:
        if query_type == "date":
            return f"Today's date is {_datetime_tool.get_date()}"
        if query_type == "time":
            return f"The current time is {_datetime_tool.get_time()}"
        info = _datetime_tool.get_datetime()
        return f"Today is {info['day_of_week']}, {info['date']}, and the time is {info['time']}"
    except Exception as exc:
        logger.error("DateTime tool error: %s", exc)
        return f"ERROR: Could not fetch date/time."


@tool
def wikipedia_tool(topic: str) -> str:
    """
    Search Wikipedia and return a short summary for a person, place, or topic.
    Example input: "APJ Abdul Kalam"
    """
    try:
        data = _wikipedia.search(topic)
        return f"{data['title']}: {data['summary']}"
    except WikipediaError as exc:
        logger.error("Wikipedia tool error: %s", exc)
        return f"ERROR: {exc}"


# All tools exposed to the agent, in one list
ALL_TOOLS = [calculator_tool, weather_tool, datetime_tool, wikipedia_tool]
