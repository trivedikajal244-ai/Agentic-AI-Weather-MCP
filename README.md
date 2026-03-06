# Agentic AI Weather Assistant (MCP)

An Agentic AI solution that uses the **Model Context Protocol (MCP)** to retrieve real-time weather data from the **National Weather Service API** (`api.weather.gov`).

## Architecture

```
User Query (Natural Language)
        |
        v
  +-----------+
  |   Agent   |  Intent Detection + City Extraction
  +-----------+
        |
        v (MCP Protocol - stdio)
  +------------------+
  | MCP Weather Tool |  get_weather(city)
  +------------------+
        |
        v (HTTP)
  +------------------+
  |  api.weather.gov |  National Weather Service API
  +------------------+
        |
        v
  Formatted Response
```

### Components

| Component | File | Description |
|-----------|------|-------------|
| **MCP Weather Server** | `weather_mcp_server.py` | MCP-compliant tool server that exposes a `get_weather` tool. Calls `api.weather.gov` to fetch real-time weather data. |
| **AI Agent** | `agent.py` | Accepts natural language queries, detects weather intent via pattern matching and keyword analysis, extracts city names, delegates to the MCP tool, and formats responses. |
| **Entry Point** | `main.py` | CLI interface supporting both interactive mode and single-query mode. Connects the agent to the MCP server via stdio transport. |

## Features

- **Natural Language Understanding**: Handles diverse query formats like "What is the weather in Seattle?", "How cold is it in Chicago?", "Will it rain in New York today?"
- **Intent Detection**: Identifies weather-related queries using regex patterns and keyword matching
- **City Extraction**: Parses city names from free-form text
- **MCP Protocol**: Uses the Model Context Protocol for clean tool invocation (stdio transport)
- **Real-time Data**: Fetches live weather from api.weather.gov including current observations and forecasts
- **Formatted Output**: Returns clean, user-friendly weather reports with current conditions and upcoming forecast

## Setup

### Prerequisites

- Python 3.10+

### Installation

```bash
pip install -r requirements.txt
```

## Usage

### Interactive Mode

```bash
python main.py
```

This launches an interactive CLI where you can ask weather questions:

```
You: What is the weather in Seattle?
You: How hot is it in Miami?
You: Will it rain in New York today?
You: quit
```

### Single Query Mode

```bash
python main.py "What is the weather in Seattle?"
```

### Sample Queries

| Query | Intent | City Extracted |
|-------|--------|----------------|
| "What is the weather in Seattle?" | weather | Seattle |
| "How hot is it in Miami?" | weather | Miami |
| "Will it rain in New York today?" | weather | New York |
| "Tell me the forecast for Denver" | weather | Denver |
| "Is it cold in Chicago?" | weather | Chicago |
| "Do I need an umbrella in Boston?" | weather | Boston |
| "Tell me about stocks" | unknown | N/A |

## Sample Output

```
Weather for Seattle, WA
========================================
Period: Tonight
Temperature: 46.4 F
Conditions: Cloudy
Wind: 7 mph S

Detailed Forecast:
   Rain. Cloudy. Low around 44, with temperatures rising to around 46
   overnight. South wind around 7 mph. Chance of precipitation is 100%.

Upcoming Forecast:
----------------------------------------
  Friday: 51 F - Light Rain
  Friday Night: 49 F - Light Rain
  Saturday: 54 F - Light Rain Likely
  Saturday Night: 48 F - Light Rain
  Sunday: 53 F - Light Rain
```

## API Reference

### MCP Tool: `get_weather`

- **Input**: `city` (string) - Name of a US city
- **Output**: JSON string with weather data including:
  - Location name
  - Current temperature (Fahrenheit)
  - Current conditions
  - Wind speed and direction
  - Detailed forecast
  - Upcoming forecast periods (3 days)

### Weather API

All weather data comes from the **National Weather Service API**:
- Base URL: `https://api.weather.gov/`
- Endpoints used:
  - `/points/{lat},{lon}` - Grid point lookup
  - `/gridpoints/{office}/{x},{y}/forecast` - Forecast data
  - `/stations/{stationId}/observations/latest` - Current observations
- No API key required
- US locations only

## Supported Cities

The tool supports 80+ major US cities. See `CITY_COORDINATES` in `weather_mcp_server.py` for the full list.

## Project Structure

```
weather-agent/
  weather_mcp_server.py   # MCP Weather Tool Server
  agent.py                # AI Agent (intent detection + MCP client)
  main.py                 # CLI entry point
  requirements.txt        # Python dependencies
  README.md               # This file
```
