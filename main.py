"""
Main Entry Point - Agentic AI Weather Assistant

This is the main entry point for the Weather Agent application.
It connects to the MCP Weather Server and provides an interactive
CLI for users to ask weather-related questions in natural language.
"""

import asyncio
import os
import sys

from agent import WeatherAgent


async def interactive_mode(agent: WeatherAgent) -> None:
    """Run the agent in interactive CLI mode."""
    print("\n" + "=" * 50)
    print("  🌤️  Agentic AI Weather Assistant")
    print("  Powered by MCP + National Weather Service API")
    print("=" * 50)
    print("\nAsk me about the weather in any major US city!")
    print("Type 'quit' or 'exit' to stop.\n")

    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not query:
            continue

        if query.lower() in ("quit", "exit", "q", "bye"):
            print("Goodbye! Stay weather-aware! 🌈")
            break

        response = await agent.process_query(query)
        print(f"\nAssistant:\n{response}\n")


async def single_query_mode(agent: WeatherAgent, query: str) -> None:
    """Run the agent with a single query and exit."""
    response = await agent.process_query(query)
    print(response)


async def main() -> None:
    """Main function to initialize and run the weather agent."""
    # Determine the path to the MCP server script
    server_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weather_mcp_server.py")

    if not os.path.exists(server_script):
        print(f"Error: MCP server script not found at {server_script}")
        sys.exit(1)

    agent = WeatherAgent()

    try:
        # Connect to MCP server
        print("Starting MCP Weather Server...")
        await agent.connect_to_server(server_script)

        # Check if a query was passed via command line
        if len(sys.argv) > 1:
            query = " ".join(sys.argv[1:])
            await single_query_mode(agent, query)
        else:
            await interactive_mode(agent)

    finally:
        await agent.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
