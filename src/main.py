#!/usr/bin/env python3
"""Main entry point for Zoekt MCP server."""

import asyncio
import logging
import sys

from fastmcp import FastMCP

logger = logging.getLogger(__name__)


def print_help():
    print("Usage: python main.py <command> [options]")
    print("\nAvailable commands:")
    print("  search     - Start the search server (default)")
    print("  stdio      - Start in stdio mode")


async def run_stdio_impl():
    """Run the server in stdio mode."""
    from .backends import ZoektClient, ZoektContentFetcher
    from .config import ServerConfig
    from .core import PromptManager
    import pathlib

    config = ServerConfig()
    server = FastMCP("zoekt-mcp")

    # Setup clients
    search_client = ZoektClient(base_url=config.zoekt_api_url)
    content_fetcher = ZoektContentFetcher(zoekt_url=config.zoekt_api_url)

    # Load prompts
    prompt_manager = PromptManager(file_path=pathlib.Path(__file__).parent / "prompts" / "prompts.yaml")
    codesearch_guide = prompt_manager._load_prompt("guides.codesearch_guide")
    search_tool_description = prompt_manager._load_prompt("tools.search")
    search_prompt_guide_description = prompt_manager._load_prompt("tools.search_prompt_guide")
    fetch_content_description = prompt_manager._load_prompt("tools.fetch_content")

    try:
        org_guide = prompt_manager._load_prompt("guides.org_guide")
    except Exception:
        org_guide = ""

    # Register tools
    async def search(query: str, limit: int = 30):
        try:
            num_results = min(max(1, limit), 100)
            results = await asyncio.to_thread(search_client.search, query, num_results)
            formatted_results = await asyncio.to_thread(search_client.format_results, results, num_results)
            return formatted_results
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []

    async def search_prompt_guide(objective: str) -> str:
        try:
            prompt_parts = []
            if org_guide:
                prompt_parts.append(org_guide)
                prompt_parts.append("\n\n")
            prompt_parts.append(codesearch_guide)
            prompt_parts.append(f"\nGiven this guide create a Zoekt query for {objective} and call the search tool accordingly.")
            return "".join(prompt_parts)
        except Exception as e:
            logger.error(f"Prompt guide error: {e}")
            return "Error generating search guide"

    async def fetch_content(repo: str, path: str) -> str:
        try:
            result = await asyncio.to_thread(content_fetcher.get_content, repo, path)
            return result
        except Exception as e:
            logger.error(f"Fetch content error: {e}")
            return f"Error fetching content: {e}"

    server.tool(search, name="search", description=search_tool_description)
    server.tool(search_prompt_guide, name="search_prompt_guide", description=search_prompt_guide_description)
    server.tool(fetch_content, name="fetch_content", description=fetch_content_description)

    # Run in stdio mode
    await server.run_async(transport="stdio")


def run_stdio():
    """Entry point for stdio mode."""
    asyncio.run(run_stdio_impl())


if __name__ == "__main__":
    # Default to search command if no argument provided
    if len(sys.argv) < 2:
        command = "search"
    else:
        command = sys.argv[1]

    match command:
        case "search":
            from .server import main as search_main
            search_main()
        case "stdio":
            run_stdio()
        case "help" | "--help" | "-h":
            print_help()
        case _:
            print(f"Unknown command: {command}")
            print_help()
            sys.exit(1)
