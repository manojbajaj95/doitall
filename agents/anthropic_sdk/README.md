# Anthropic SDK Agent

This agent uses the Anthropic SDK directly without LangChain, demonstrating native Claude API tool-calling capabilities with full control over the agentic loop.

## Overview

The Anthropic SDK agent implements tool calling using Claude's native API, giving you complete control over:
- Message history management
- Tool execution flow
- Token usage tracking
- Error handling
- Stop conditions

This is the most transparent and controllable agent implementation, perfect for understanding how Claude's tool calling works at the API level.

## Features

- Direct Anthropic API integration (no framework abstraction)
- Native Claude tool calling with precise control
- Manual agentic loop implementation
- Exact token tracking (not estimated)
- Loads tools from MCP configuration (`tools/mcp.json`)
- Built-in file operations
- Full control over conversation state

## Advantages

1. **Full control**: Complete control over agentic loop logic
2. **Precise metrics**: Exact token counts from API responses
3. **No framework overhead**: Direct API calls, minimal dependencies
4. **Transparency**: See exactly what's sent to/from Claude
5. **Flexibility**: Easy to customize any aspect of agent behavior
6. **Learning**: Best for understanding how Claude's tool calling works

## Configuration

Default configuration in `config.yaml`:

```yaml
anthropic-sdk:
  model: "claude-sonnet-4-5"
  temperature: 0.7
  max_iterations: 15
  max_tokens: 4096
  verbose: true
```

## Usage

```bash
# Run single task
uv run python scripts/run_eval.py --agent anthropic-sdk --task marketing_001

# Run domain
uv run python scripts/run_eval.py --agent anthropic-sdk --domain marketing

# Run all tasks
uv run python scripts/run_eval.py --agent anthropic-sdk --all
```

## How It Works

### Agentic Loop

```python
messages = [{"role": "user", "content": task_prompt}]

for iteration in range(max_iterations):
    # Call Claude API
    response = client.messages.create(
        model="claude-sonnet-4-5",
        tools=tools,
        messages=messages
    )

    if response.stop_reason == "end_turn":
        # Task complete
        break

    elif response.stop_reason == "tool_use":
        # Execute tools
        for tool_use in response.content:
            result = execute_tool(tool_use.name, tool_use.input)

        # Add tool results to messages
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})
```

### Message Format

The agent maintains conversation state using Anthropic's message format:

```python
[
    {"role": "user", "content": "Task description..."},
    {"role": "assistant", "content": [tool_use_blocks]},
    {"role": "user", "content": [tool_result_blocks]},
    # ... continues until end_turn
]
```

## Tools

The agent has access to:

### Built-in Tools
- `read_file`: Read content from files
- `write_file`: Write content to files

### MCP Custom Tools (loaded from tools/mcp.json)
- `search_web`: Mock web search
- `send_email`: Mock email sending
- `create_chart`: Mock chart generation
- `analyze_data`: Mock data analysis
- `create_presentation`: Mock presentation creation
- `generate_image`: Mock image generation
- `translate_text`: Mock text translation
- `schedule_meeting`: Mock meeting scheduling

All MCP tools are currently mock implementations. User can implement real functionality via fastMCP.

## Metrics Tracked

- `tokens_used`: Total tokens (precise from API)
- `input_tokens`: Input tokens (from API response)
- `output_tokens`: Output tokens (from API response)
- `time_seconds`: Total execution time
- `tool_calls`: Number of tool invocations
- `tool_sequence`: Ordered list of tools called
- `agent_iterations`: Number of agentic loop iterations
- `cost_usd`: Actual cost based on API token usage

All token counts are exact values from Claude API responses.

## Implementation Details

### Tool Definition Format

Tools are defined using Claude's native format:

```python
{
    "name": "tool_name",
    "description": "Tool description",
    "input_schema": {
        "type": "object",
        "properties": {...},
        "required": [...]
    }
}
```

### Stop Reasons

The agent handles three stop reasons:
- `end_turn`: Task complete, extract final answer
- `tool_use`: Execute tools and continue loop
- Other: Unexpected, log and exit

## Customization

Easy to customize:

```python
# Custom tool execution
def _execute_tool(self, tool_name, tool_input):
    # Add logging
    # Add validation
    # Add error handling
    result = execute_mock_tool(tool_name, **tool_input)
    return result

# Custom loop logic
for iteration in range(self.max_iterations):
    # Add early stopping conditions
    # Add iteration-specific behavior
    # Add dynamic tool selection
    ...
```

## Comparison with Other Agents

| Feature | LangChain ReAct | LangGraph | Anthropic SDK |
|---------|----------------|-----------|---------------|
| Framework | LangChain | LangGraph | None (Direct API) |
| Abstraction | High | Medium | None |
| Control | Moderate | High | Complete |
| Token Tracking | Via callbacks | Estimated | Precise |
| Learning Curve | Medium | Medium | Low |
| Customization | Moderate | High | Very High |
| Best For | Quick start | Complex flows | Full control |

## When to Use This Agent

Choose Anthropic SDK agent when you:
- Need precise control over the agentic loop
- Want exact token tracking and cost calculation
- Are learning how Claude's tool calling works
- Need to implement custom agent logic
- Want minimal dependencies
- Require fine-grained error handling

## Advanced Features

### Custom System Prompts

```python
response = client.messages.create(
    model=self.model_name,
    system="Custom system prompt here",  # Add system prompt
    messages=messages,
    tools=self.tools
)
```

### Streaming Support

```python
with client.messages.stream(
    model=self.model_name,
    messages=messages,
    tools=self.tools
) as stream:
    for event in stream:
        # Handle streaming events
        ...
```

### Dynamic Tool Loading

```python
# Load different tools based on task
def _load_tools_for_task(self, task):
    if task["domain"] == "analytics":
        return self._load_analytics_tools()
    elif task["domain"] == "marketing":
        return self._load_marketing_tools()
```

## Future Enhancements

- Add streaming response support
- Implement token budgeting per iteration
- Add retry logic with exponential backoff
- Support for Claude's caching feature
- Prompt optimization based on task type
- Dynamic tool selection per iteration
