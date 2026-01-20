"""Tool loader for MCP tools configuration."""

import json
from pathlib import Path
from typing import List, Dict, Any


def load_mcp_config(config_path: str = "tools/mcp.json") -> Dict[str, Any]:
    """Load MCP configuration from JSON file.

    Args:
        config_path: Path to mcp.json configuration file

    Returns:
        Dictionary with MCP configuration
    """
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"MCP config not found: {config_path}")

    with open(config_file, "r") as f:
        return json.load(f)


def get_tool_schemas() -> List[Dict[str, Any]]:
    """Get tool schemas from MCP configuration.

    Returns:
        List of tool schema dictionaries
    """
    config = load_mcp_config()

    # Extract tools from first server (doitall-tools)
    servers = config.get("mcpServers", {})
    if not servers:
        return []

    # Get first server's tools
    server_key = list(servers.keys())[0]
    server_config = servers[server_key]

    return server_config.get("tools", [])


def get_tool_names() -> List[str]:
    """Get list of available tool names.

    Returns:
        List of tool names
    """
    schemas = get_tool_schemas()
    return [tool["name"] for tool in schemas]


def get_tool_description(tool_name: str) -> str:
    """Get description for a specific tool.

    Args:
        tool_name: Name of the tool

    Returns:
        Tool description string
    """
    schemas = get_tool_schemas()
    for tool in schemas:
        if tool["name"] == tool_name:
            return tool.get("description", "")
    return ""


def get_tool_schema(tool_name: str) -> Dict[str, Any]:
    """Get full schema for a specific tool.

    Args:
        tool_name: Name of the tool

    Returns:
        Tool schema dictionary
    """
    schemas = get_tool_schemas()
    for tool in schemas:
        if tool["name"] == tool_name:
            return tool
    raise ValueError(f"Tool not found: {tool_name}")


# Mock tool implementations (user will replace with real MCP server)
def mock_search_web(query: str) -> str:
    """Mock web search implementation."""
    return f"Search results for '{query}':\n1. Example result 1\n2. Example result 2\n3. Example result 3"


def mock_send_email(to: str, subject: str, body: str) -> str:
    """Mock email sending implementation."""
    return f"Email sent successfully to {to}\nSubject: {subject}\nBody length: {len(body)} characters"


def mock_create_chart(chart_type: str, title: str, data: str, output_path: str) -> str:
    """Mock chart creation implementation."""
    return f"Chart created: {chart_type} chart '{title}' saved to {output_path}"


def mock_analyze_data(data_source: str, analysis_type: str) -> str:
    """Mock data analysis implementation."""
    return f"Data analysis complete:\nSource: {data_source}\nType: {analysis_type}\nResults: Summary statistics calculated"


def mock_create_presentation(title: str, slides: str, output_path: str) -> str:
    """Mock presentation creation implementation."""
    return f"Presentation '{title}' created with slides and saved to {output_path}"


def mock_generate_image(prompt: str, style: str = None, output_path: str = "") -> str:
    """Mock image generation implementation."""
    style_text = f" in {style} style" if style else ""
    return f"Image generated{style_text} for prompt: '{prompt}'\nSaved to: {output_path}"


def mock_translate_text(text: str, target_language: str, source_language: str = None) -> str:
    """Mock translation implementation."""
    return f"Translated text to {target_language}: [Translation of: {text[:50]}...]"


def mock_schedule_meeting(title: str, attendees: str, date: str, time: str, duration_minutes: int) -> str:
    """Mock meeting scheduling implementation."""
    return f"Meeting scheduled:\nTitle: {title}\nDate: {date} at {time}\nDuration: {duration_minutes} min\nAttendees: {attendees}"


# Map tool names to mock implementations
MOCK_TOOL_IMPLEMENTATIONS = {
    "search_web": mock_search_web,
    "send_email": mock_send_email,
    "create_chart": mock_create_chart,
    "analyze_data": mock_analyze_data,
    "create_presentation": mock_create_presentation,
    "generate_image": mock_generate_image,
    "translate_text": mock_translate_text,
    "schedule_meeting": mock_schedule_meeting,
}


def execute_mock_tool(tool_name: str, **kwargs) -> str:
    """Execute a mock tool by name - currently returns 'not implemented' errors.

    Args:
        tool_name: Name of tool to execute
        **kwargs: Tool parameters

    Returns:
        Error message indicating tool is not implemented
    """
    return f"ERROR: Tool '{tool_name}' is not implemented. I do not have the capability to perform this action."
