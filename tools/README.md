# MCP Tools

This directory contains the MCP (Model Context Protocol) tool configuration and implementations for the DoItAll framework.

## Overview

The DoItAll framework uses a centralized MCP configuration (`mcp.json`) to define custom tools that are available to all agents. This ensures consistency across different agent implementations.

## Files

- `mcp.json`: Tool definitions and schemas (MCP configuration)
- `loader.py`: Tool loader and mock implementations
- `__init__.py`: Package initialization
- `mcp_server.py`: (User implements) FastMCP server for real tool implementations

## Tool Architecture

### Built-in vs Custom Tools

**Built-in Operations** (handled by agents/Claude directly):
- File operations (read, write)
- Text processing
- Reasoning and planning
- Code execution (when available)

**MCP Custom Tools** (defined in mcp.json):
- External API calls (search, email, etc.)
- Data processing (charts, analysis)
- Third-party integrations
- Specialized domain tools

### Why Separate Them?

1. **Performance**: Built-in operations are faster (no tool call overhead)
2. **Reliability**: File ops don't need network/external dependencies
3. **Simplicity**: Agents can handle basic I/O natively
4. **Flexibility**: Custom tools can be mocked/real without changing agents

## Current Tools

All tools defined in `mcp.json` are currently **mock implementations**:

| Tool | Purpose | Mock Behavior |
|------|---------|---------------|
| `search_web` | Web search | Returns fake search results |
| `send_email` | Send email | Returns success message |
| `create_chart` | Data visualization | Returns chart path |
| `analyze_data` | Data analysis | Returns summary stats |
| `create_presentation` | Slide creation | Returns file path |
| `generate_image` | Image generation | Returns image path |
| `translate_text` | Translation | Returns mock translation |
| `schedule_meeting` | Calendar | Returns confirmation |

## Implementing Real Tools

### Using FastMCP

Create `tools/mcp_server.py`:

```python
"""FastMCP server for DoItAll custom tools."""

from fastmcp import FastMCP
import requests

mcp = FastMCP("DoItAll Custom Tools")

@mcp.tool()
def search_web(query: str) -> str:
    """Search the web for information.

    Args:
        query: Search query string

    Returns:
        Search results as formatted text
    """
    # Example using a search API
    # Replace with your actual implementation
    response = requests.get(
        "https://api.search.com/search",
        params={"q": query}
    )
    results = response.json()

    # Format results
    output = []
    for result in results["items"][:5]:
        output.append(f"- {result['title']}: {result['snippet']}")

    return "\n".join(output)


@mcp.tool()
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email.

    Args:
        to: Recipient email address
        subject: Email subject
        body: Email body content

    Returns:
        Confirmation message
    """
    # Example using email service
    # Replace with your actual implementation
    import smtplib
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    # Send via SMTP (configure with your credentials)
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login("your@email.com", "password")
        server.send_message(msg)

    return f"Email sent successfully to {to}"


# Add more tool implementations...

if __name__ == "__main__":
    mcp.run()
```

### Running the MCP Server

```bash
# Start the MCP server
uv run python tools/mcp_server.py
```

### Connecting Agents to Real MCP Server

Update `config.yaml`:

```yaml
tools:
  mcp_server_url: "http://localhost:8000"  # Your MCP server URL
  timeout: 30
```

Agents will automatically connect to the MCP server and use real implementations instead of mocks.

## Tool Schema Format

Each tool in `mcp.json` follows this structure:

```json
{
  "name": "tool_name",
  "description": "What the tool does",
  "inputSchema": {
    "type": "object",
    "properties": {
      "param1": {
        "type": "string",
        "description": "Parameter description"
      }
    },
    "required": ["param1"]
  }
}
```

## Adding New Tools

1. **Define in mcp.json**:
```json
{
  "name": "new_tool",
  "description": "Description of what it does",
  "inputSchema": {
    "type": "object",
    "properties": {
      "input": {
        "type": "string",
        "description": "Input parameter"
      }
    },
    "required": ["input"]
  }
}
```

2. **Add mock implementation to loader.py**:
```python
def mock_new_tool(input: str) -> str:
    """Mock implementation."""
    return f"Mock result for: {input}"

MOCK_TOOL_IMPLEMENTATIONS["new_tool"] = mock_new_tool
```

3. **Implement real version in mcp_server.py**:
```python
@mcp.tool()
def new_tool(input: str) -> str:
    """Real implementation."""
    # Your actual implementation
    ...
```

## Tool Design Best Practices

1. **Clear Descriptions**: Tool descriptions should clearly explain what they do and when to use them
2. **Specific Inputs**: Define precise input schemas with type information
3. **Helpful Returns**: Return structured, informative responses
4. **Error Handling**: Handle errors gracefully and return helpful error messages
5. **Idempotency**: Tools should be safe to call multiple times with same inputs
6. **Documentation**: Include examples in docstrings

## Testing Tools

Test tools independently before using with agents:

```python
from tools.loader import execute_mock_tool

# Test mock implementation
result = execute_mock_tool("search_web", query="test query")
print(result)
```

## Security Considerations

When implementing real tools:

- **Validate inputs**: Sanitize and validate all tool inputs
- **Rate limiting**: Implement rate limits for API calls
- **Authentication**: Securely store API keys and credentials
- **Sandboxing**: Run tools in isolated environments when possible
- **Logging**: Log all tool executions for audit
- **Error messages**: Don't expose sensitive information in errors

## Troubleshooting

### Tool Not Found

Check that:
1. Tool is defined in `mcp.json`
2. Mock implementation exists in `MOCK_TOOL_IMPLEMENTATIONS`
3. Tool name matches exactly (case-sensitive)

### Tool Returns Errors

- Check input parameter types match schema
- Verify required parameters are provided
- Check mock implementation for bugs

### MCP Server Connection Issues

- Verify server is running
- Check `mcp_server_url` in config.yaml
- Confirm network/firewall settings

## Examples

See `mcp.json` for complete tool definitions and `loader.py` for mock implementations.

For FastMCP documentation: https://github.com/jlowin/fastmcp
