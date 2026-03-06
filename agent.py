"""
Agentic AI - Weather Agent

An AI agent that accepts natural language user queries, detects intent,
delegates to the appropriate MCP tool, and returns formatted responses.
"""

import json
import re
import sys
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ---------------------------------------------------------------------------
# Intent Detection
# ---------------------------------------------------------------------------

# Weather-related keywords and patterns for intent detection
WEATHER_KEYWORDS = [
    "weather", "temperature", "forecast", "rain", "snow", "sunny", "cloudy",
    "wind", "storm", "humidity", "cold", "hot", "warm", "cool", "freezing",
    "hail", "fog", "mist", "drizzle", "thunder", "lightning", "tornado",
    "hurricane", "blizzard", "sleet", "overcast", "clear skies", "partly cloudy",
    "heat wave", "cold front", "warm front", "precipitation", "dew point",
    "barometric", "pressure", "celsius", "fahrenheit", "degrees",
    "climate", "conditions", "outside",
]

WEATHER_PATTERNS = [
    r"(?:what(?:'s| is) (?:the )?(?:weather|temperature|forecast))",
    r"(?:how(?:'s| is) (?:the )?weather)",
    r"(?:is it (?:going to )?(?:rain|snow|sunny|cloudy|cold|hot|warm))",
    r"(?:will it (?:rain|snow|be sunny|be cloudy|be cold|be hot|be warm))",
    r"(?:(?:tell|give) me (?:the |about (?:the )?)(?:weather|temperature|forecast))",
    r"(?:weather (?:in|at|for|near))",
    r"(?:(?:current|today'?s?|tonight'?s?|tomorrow'?s?) (?:weather|temperature|forecast|conditions))",
    r"(?:how (?:cold|hot|warm) is it)",
    r"(?:what(?:'s| is) it like (?:outside|in|at))",
    r"(?:(?:do|should) I need (?:an? )?(?:umbrella|jacket|coat|sunscreen))",
]

# Pattern to extract city names from queries
CITY_EXTRACTION_PATTERNS = [
    # "Will it rain in New York today?" / "Is it cold in Chicago?"
    r"(?:(?:will it|is it|will it be) (?:going to )?(?:rain|snow|be sunny|be cloudy|be cold|be hot|be warm|sunny|cloudy|cold|hot|warm) (?:in|at|for|near))\s+(.+?)(?:\?|$|\.|\!)",
    # "weather/temperature/forecast in Seattle"
    r"(?:weather|temperature|forecast|conditions|like)\s+(?:in|at|for|near|of|around)\s+(.+?)(?:\?|$|\.|\!|,\s*(?:right|please|today|tonight|tomorrow))",
    # "how is the weather in Denver"
    r"(?:how(?:'s| is) (?:the )?weather (?:in|at|for|near))\s+(.+?)(?:\?|$|\.|\!)",
    # "what is the weather in Boston"
    r"(?:what(?:'s| is) (?:the )?(?:weather|temperature|forecast) (?:in|at|for|near|like in))\s+(.+?)(?:\?|$|\.|\!)",
    # "tell me the weather in Portland"
    r"(?:tell me (?:the |about (?:the )?)(?:weather|temperature|forecast) (?:in|at|for|near))\s+(.+?)(?:\?|$|\.|\!)",
    # "do I need an umbrella in Seattle"
    r"(?:do I need (?:an? )?(?:umbrella|jacket|coat|sunscreen) (?:in|at|for|near))\s+(.+?)(?:\?|$|\.|\!)",
    # "how hot/cold/warm is it in Miami"
    r"(?:how (?:cold|hot|warm) is it (?:in|at|for|near))\s+(.+?)(?:\?|$|\.|\!)",
    # Generic fallback: "in <city>" at end of sentence
    r"(?:in|at|for|near|around)\s+(.+?)(?:\s+(?:right now|today|tonight|tomorrow|this week|currently))?\s*(?:\?|$|\.|\!)",
]


def detect_intent(query: str) -> str:
    """
    Detect the intent of a user query.

    Returns:
        "weather" if the query is weather-related
        "unknown" otherwise
    """
    query_lower = query.lower().strip()

    # Check regex patterns first (more precise)
    for pattern in WEATHER_PATTERNS:
        if re.search(pattern, query_lower):
            return "weather"

    # Check keywords
    for keyword in WEATHER_KEYWORDS:
        if keyword in query_lower:
            return "weather"

    return "unknown"


def extract_city(query: str) -> str | None:
    """
    Extract the city name from a user query.

    Returns:
        City name string or None if no city could be extracted
    """
    query_clean = query.strip()

    # Try each extraction pattern
    for pattern in CITY_EXTRACTION_PATTERNS:
        match = re.search(pattern, query_clean, re.IGNORECASE)
        if match:
            city = match.group(1).strip()
            # Clean up common trailing words
            city = re.sub(
                r"\s+(?:right now|today|tonight|tomorrow|this week|currently|please|thanks|thank you)$",
                "",
                city,
                flags=re.IGNORECASE,
            ).strip()
            # Remove trailing punctuation
            city = city.rstrip("?.,!;:")
            if city:
                return city

    return None


def format_weather_response(raw_result: str) -> str:
    """
    Format the raw weather tool output into a clean, user-friendly response.
    """
    try:
        result = json.loads(raw_result)
    except json.JSONDecodeError:
        return f"I received an unexpected response from the weather service:\n{raw_result}"

    if result.get("error"):
        return f"Sorry, I couldn't get the weather data. {result.get('message', 'Unknown error occurred.')}"

    data = result.get("data", {})
    location = data.get("location", "Unknown location")
    temp = data.get("temperature", "N/A")
    temp_unit = data.get("temperature_unit", "F")
    conditions = data.get("conditions", "Unknown")
    detailed = data.get("detailed_forecast", "")
    wind_speed = data.get("wind_speed", "Unknown")
    wind_dir = data.get("wind_direction", "Unknown")
    period = data.get("current_period", "Now")

    # Build the formatted response
    lines = [
        f"🌤️  Weather for {location}",
        f"{'=' * 40}",
        f"📅 Period: {period}",
        f"🌡️  Temperature: {temp}°{temp_unit}",
        f"☁️  Conditions: {conditions}",
        f"💨 Wind: {wind_speed} {wind_dir}",
    ]

    if detailed:
        lines.append(f"\n📋 Detailed Forecast:\n   {detailed}")

    # Add upcoming forecast
    forecast_periods = data.get("forecast_periods", [])
    if len(forecast_periods) > 1:
        lines.append("\n📆 Upcoming Forecast:")
        lines.append(f"{'-' * 40}")
        for fp in forecast_periods[1:]:  # Skip the first (current) period
            name = fp.get("name", "")
            fp_temp = fp.get("temperature", "N/A")
            fp_unit = fp.get("temperature_unit", "F")
            fp_cond = fp.get("conditions", "")
            lines.append(f"  {name}: {fp_temp}°{fp_unit} - {fp_cond}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# MCP Client / Agent
# ---------------------------------------------------------------------------

class WeatherAgent:
    """
    An agentic AI that accepts natural language queries, detects intent,
    delegates to the appropriate MCP tool, and returns formatted responses.
    """

    def __init__(self):
        self.session: ClientSession | None = None
        self.exit_stack = AsyncExitStack()

    async def connect_to_server(self, server_script_path: str) -> None:
        """Connect to the MCP weather server via stdio."""
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[server_script_path],
        )

        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        read_stream, write_stream = stdio_transport
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )
        await self.session.initialize()

        # List available tools
        tools_result = await self.session.list_tools()
        tool_names = [tool.name for tool in tools_result.tools]
        print(f"Connected to MCP server. Available tools: {tool_names}")

    async def process_query(self, query: str) -> str:
        """
        Process a natural language query:
        1. Detect intent
        2. Extract parameters
        3. Delegate to the appropriate MCP tool
        4. Format and return the response
        """
        if not self.session:
            return "Error: Not connected to the MCP server. Please start the server first."

        # Step 1: Intent Detection
        intent = detect_intent(query)

        if intent == "unknown":
            return (
                "I'm sorry, I can only help with weather-related queries right now.\n"
                "Try asking something like:\n"
                '  • "What is the weather in Seattle?"\n'
                '  • "How hot is it in Miami?"\n'
                '  • "Will it rain in New York today?"\n'
                '  • "Tell me the forecast for Denver"'
            )

        # Step 2: Extract city name
        city = extract_city(query)

        if not city:
            return (
                "I detected a weather query, but I couldn't determine which city you're asking about.\n"
                "Please include a city name, for example:\n"
                '  • "What is the weather in Seattle?"\n'
                '  • "Temperature in Chicago"'
            )

        # Step 3: Delegate to MCP Weather Tool
        print(f"[Agent] Intent: {intent} | City: {city}")
        print(f"[Agent] Calling MCP tool 'get_weather' with city='{city}'...")

        try:
            result = await self.session.call_tool("get_weather", arguments={"city": city})

            # Extract text content from the result
            raw_text = ""
            for content_block in result.content:
                if hasattr(content_block, "text"):
                    raw_text += content_block.text

            # Step 4: Format the response
            return format_weather_response(raw_text)

        except Exception as e:
            return f"An error occurred while fetching weather data: {str(e)}"

    async def cleanup(self) -> None:
        """Clean up resources."""
        await self.exit_stack.aclose()
