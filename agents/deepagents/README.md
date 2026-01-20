# DeepAgents

This agent uses LangChain's DeepAgents implementation for advanced reasoning and planning capabilities.

## Overview

DeepAgents is LangChain's advanced agent system from https://github.com/langchain-ai/deepagents that implements sophisticated reasoning patterns including:
- Deep multi-step planning
- Self-reflection and error correction
- Enhanced tool chaining
- Advanced task decomposition

## Installation

DeepAgents requires installation from the GitHub repository:

```bash
pip install git+https://github.com/langchain-ai/deepagents.git
```

Or with uv:

```bash
uv pip install git+https://github.com/langchain-ai/deepagents.git
```

## Features

- Advanced reasoning with `create_deep_agent`
- Uses Claude Sonnet 4.5 as the reasoning engine
- Loads custom tools from MCP configuration (`tools/mcp.json`)
- Enhanced system prompts for methodical task completion
- Built for complex multi-step tasks

## Configuration

Default configuration in `config.yaml`:

```yaml
deepagents:
  model: "claude-sonnet-4-5"
  temperature: 0.7
  verbose: true
```

## Usage

```bash
# Run single task
uv run python scripts/run_eval.py --agent deepagents --task marketing_001

# Run domain
uv run python scripts/run_eval.py --agent deepagents --domain marketing

# Run all tasks
uv run python scripts/run_eval.py --agent deepagents --all
```

## How It Works

DeepAgents uses the `create_deep_agent` function with a custom system prompt:

```python
agent = create_deep_agent(
    tools=tools,
    system_prompt=system_prompt,
    llm=llm
)
```

The system prompt guides the agent through a structured approach:
1. **PLAN**: Break down the task
2. **EXECUTE**: Use tools strategically
3. **REFLECT**: Assess progress
4. **ADJUST**: Try different approaches if needed
5. **VERIFY**: Check work meets requirements

## Tools

The agent has access to MCP custom tools (loaded from `tools/mcp.json`):
- `search_web`: Mock web search
- `send_email`: Mock email sending
- `create_chart`: Mock chart generation
- `analyze_data`: Mock data analysis
- `create_presentation`: Mock presentation creation
- `generate_image`: Mock image generation
- `translate_text`: Mock text translation
- `schedule_meeting`: Mock meeting scheduling

All MCP tools are currently mock implementations. User can implement real functionality via fastMCP.

Note: File operations (read/write) are handled by Claude's native capabilities, not as separate tools.

## Metrics Tracked

- `time_seconds`: Total execution time
- Other metrics (tokens, tool calls) may not be available depending on DeepAgents' internal implementation

## Comparison with Other Agents

| Feature | LangChain ReAct | DeepAgents | Anthropic SDK |
|---------|----------------|------------|---------------|
| Framework | LangChain | LangChain + DeepAgents | Native Anthropic |
| Reasoning | Basic ReAct | Advanced (deep planning) | Manual loop |
| Setup | Simple | Requires git install | Simple |
| Complexity | Low | Medium | Low |
| Best For | Quick tasks | Complex reasoning | Full control |

## When to Use DeepAgents

Choose DeepAgents when you need:
- Advanced reasoning and planning
- Self-correction capabilities
- Complex multi-step tasks
- Better handling of ambiguous requirements
- Enhanced error recovery

## Limitations

- Requires separate installation from GitHub
- Metrics tracking may be limited compared to other agents
- More computational overhead than simple ReAct

## Reference

- GitHub: https://github.com/langchain-ai/deepagents
- Uses LangChain's advanced agent patterns
- Built on top of Claude's tool-calling capabilities
