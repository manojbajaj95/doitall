# Creating Custom Agents for GA-Bench

This guide explains how to create your own agent implementation for GA-Bench evaluation.

## Table of Contents

- [Overview](#overview)
- [Agent Interface](#agent-interface)
- [Using MCP Server Tools](#using-mcp-server-tools)
- [Step-by-Step Guide](#step-by-step-guide)
- [Best Practices](#best-practices)
- [Examples](#examples)
- [Testing Your Agent](#testing-your-agent)

## Overview

All agents in GA-Bench must:
1. Inherit from `BaseAgent`
2. Implement `execute_task()` method
3. Load tools from MCP servers (not custom implementations)
4. Return `AgentResult` with metrics
5. Handle errors gracefully

## Agent Interface

### BaseAgent Class

```python
from agents.base import BaseAgent, AgentResult
from typing import Dict, Any

class YourAgent(BaseAgent):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        # Your initialization

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        # Your implementation
        pass
```

### Task Schema

Tasks follow this schema:

```python
task = {
    "task_id": "marketing_001",
    "domain": "marketing",
    "input_prompt": "Task description for the agent",
    "expected_response": "Description of expected output",
    "rubric": [
        {
            "criterion": "Requirement to validate",
            "weight": 20,
            "validation_type": "semantic"
        }
    ],
    "world_context": {
        "files": [],
        "docs": ["product_info"],
        "apps_needed": ["docs", "files"]
    }
}
```

### AgentResult Schema

Return results in this format:

```python
from agents.base import AgentResult

result = AgentResult(
    task_id="marketing_001",
    output="Agent's final output or file path",
    success=True,  # Whether task completed
    metrics={
        "tokens_used": 1500,
        "input_tokens": 800,
        "output_tokens": 700,
        "time_seconds": 12.5,
        "tool_calls": 5,
        "tool_sequence": ["list_documents", "get_document", ...],
        "agent_iterations": 3,
        "cost_usd": 0.025
    },
    error=None  # Error message if failed
)
```

## Using MCP Server Tools

**CRITICAL**: All agents must use tools from MCP servers, not custom implementations.

### Available MCP Servers

GA-Bench provides 7 MCP servers:

1. **Files** - File operations
2. **Docs** - Document management
3. **Sheets** - Spreadsheet operations
4. **Email** - Email management
5. **Calendar** - Event scheduling
6. **Chat** - Messaging
7. **PDFs** - PDF processing

### Loading Tools from MCP Servers

#### Option 1: Direct FastMCP Access (PoC)

```python
from world.mcp_servers import (
    files_server, docs_server, sheets_server,
    email_server, calendar_server, chat_server, pdfs_server
)

# Get all MCP servers
mcp_servers = {
    "files": files_server,
    "docs": docs_server,
    "sheets": sheets_server,
    "email": email_server,
    "calendar": calendar_server,
    "chat": chat_server,
    "pdfs": pdfs_server
}

# Get tools from a server
tools_list = []
for server_name, server_module in mcp_servers.items():
    if hasattr(server_module, "mcp"):
        mcp_instance = server_module.mcp
        mcp_tools = mcp_instance.get_tools()

        for tool_info in mcp_tools:
            tools_list.append({
                "name": tool_info.name,
                "description": tool_info.description,
                "input_schema": tool_info.input_schema
            })
```

#### Option 2: LangChain MCP Adapters (Production)

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

# Configure MCP servers
client = MultiServerMCPClient({
    "docs": {
        "transport": "streamable_http",
        "url": "http://localhost:8002/mcp"
    },
    "sheets": {
        "transport": "streamable_http",
        "url": "http://localhost:8003/mcp"
    },
    # ... other servers
})

# Load tools
tools = await client.get_tools()
```

#### Option 3: Anthropic SDK (Built-in MCP)

```python
import anthropic

client = anthropic.Anthropic()

# Anthropic SDK has built-in MCP support
# See: https://docs.anthropic.com/en/docs/build-with-claude/tool-use
```

### Executing Tools

```python
# Get tool from MCP server
tool = docs_server.mcp.get_tool("create_document")

# Execute tool
result = tool.fn(
    title="My Document",
    content="Document content",
    tags="tag1,tag2"
)

# result is a JSON string
import json
data = json.loads(result)
```

## Step-by-Step Guide

### Step 1: Create Agent Directory

```bash
mkdir -p agents/your_agent
touch agents/your_agent/__init__.py
touch agents/your_agent/agent.py
touch agents/your_agent/README.md
```

### Step 2: Implement Agent Class

```python
# agents/your_agent/agent.py

import time
from typing import Dict, Any, Optional
from agents.base import BaseAgent, AgentResult

class YourAgent(BaseAgent):
    """Your custom agent implementation."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize your agent.

        Args:
            config: Configuration dictionary from config.yaml
        """
        super().__init__(config)

        # Get configuration
        self.model_name = self.config.get("model", "claude-sonnet-4-5")
        self.temperature = self.config.get("temperature", 0.7)
        self.max_iterations = self.config.get("max_iterations", 15)
        self.verbose = self.config.get("verbose", True)

        # Initialize your LLM/framework
        self.llm = self._initialize_llm()

        # Load tools from MCP servers
        self.tools = self._load_tools()

    def _initialize_llm(self):
        """Initialize your LLM or agent framework."""
        # Your LLM initialization
        pass

    def _load_tools(self):
        """Load tools from MCP servers.

        Returns:
            List of tools in your framework's format
        """
        from world.mcp_servers import (
            files_server, docs_server, sheets_server,
            email_server, calendar_server, chat_server, pdfs_server
        )

        tools = []
        mcp_servers = {
            "files": files_server,
            "docs": docs_server,
            "sheets": sheets_server,
            "email": email_server,
            "calendar": calendar_server,
            "chat": chat_server,
            "pdfs": pdfs_server
        }

        for server_name, server_module in mcp_servers.items():
            if hasattr(server_module, "mcp"):
                mcp_instance = server_module.mcp
                mcp_tools = mcp_instance.get_tools()

                for tool_info in mcp_tools:
                    # Convert to your framework's tool format
                    tools.append(self._convert_tool(tool_info, server_module))

        return tools

    def _convert_tool(self, tool_info, server_module):
        """Convert MCP tool to your framework's format.

        Args:
            tool_info: Tool information from FastMCP
            server_module: MCP server module

        Returns:
            Tool in your framework's format
        """
        # Convert tool to your format
        # Example for function calling:
        return {
            "name": tool_info.name,
            "description": tool_info.description,
            "parameters": tool_info.input_schema
        }

    def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Execute a tool from MCP server.

        Args:
            tool_name: Name of the tool
            tool_input: Input parameters

        Returns:
            Tool execution result
        """
        from world.mcp_servers import (
            files_server, docs_server, sheets_server,
            email_server, calendar_server, chat_server, pdfs_server
        )

        mcp_servers = {
            "files": files_server,
            "docs": docs_server,
            "sheets": sheets_server,
            "email": email_server,
            "calendar": calendar_server,
            "chat": chat_server,
            "pdfs": pdfs_server
        }

        for server_name, server_module in mcp_servers.items():
            if hasattr(server_module, "mcp"):
                try:
                    tool = server_module.mcp.get_tool(tool_name)
                    if tool:
                        result = tool.fn(**tool_input)
                        return result
                except (AttributeError, KeyError):
                    continue

        return f"Error: Tool '{tool_name}' not found"

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task.

        Args:
            task: Task definition with new schema

        Returns:
            AgentResult with output and metrics
        """
        task_id = task.get("task_id", "unknown")
        input_prompt = task.get("input_prompt", "")
        world_context = task.get("world_context", {})

        # Initialize metrics
        metrics = self.get_metrics_template()
        start_time = time.time()

        try:
            # Your agent execution logic
            output = self._run_agent(input_prompt, world_context)
            success = True
            error = None

        except Exception as e:
            output = f"Task failed: {str(e)}"
            success = False
            error = str(e)

        # Calculate metrics
        elapsed_time = time.time() - start_time
        metrics["time_seconds"] = round(elapsed_time, 2)

        return AgentResult(
            task_id=task_id,
            output=output,
            success=success,
            metrics=metrics,
            error=error
        )

    def _run_agent(self, input_prompt: str, world_context: Dict[str, Any]) -> str:
        """Run your agent logic.

        Args:
            input_prompt: Task prompt
            world_context: World context (docs, files, apps_needed)

        Returns:
            Agent output
        """
        # Implement your agent logic here
        # Use self.tools to access MCP server tools
        # Track metrics (tokens, tool calls, etc.)

        pass
```

### Step 3: Add Configuration

```yaml
# config.yaml

agents:
  enabled:
    - your-agent

  your-agent:
    model: "claude-sonnet-4-5"
    temperature: 0.7
    max_iterations: 15
    verbose: true
    # Your custom settings
```

### Step 4: Register Agent in Runner

```python
# scripts/run_eval.py

def load_agent(agent_name: str, config: Dict[str, Any]) -> BaseAgent:
    """Load and initialize an agent by name."""

    # ... existing code ...

    elif agent_name == "your-agent":
        from agents.your_agent.agent import YourAgent
        agent_config = config.get("agents", {}).get("your-agent", {})
        return YourAgent(config=agent_config)

    # ... rest of code ...
```

### Step 5: Document Your Agent

Create `agents/your_agent/README.md`:

```markdown
# Your Agent

Description of your agent implementation.

## Features

- Feature 1
- Feature 2
- Feature 3

## Installation

```bash
# Any additional dependencies
pip install your-dependencies
```

## Usage

```bash
uv run python scripts/run_eval.py --agent your-agent --all
```

## Configuration

Available configuration options...
```

## Best Practices

### 1. Always Use MCP Server Tools

❌ **Wrong**: Custom tool implementations
```python
def my_custom_search(query):
    # Custom implementation
    pass
```

✅ **Correct**: Use MCP server tools
```python
tool = docs_server.mcp.get_tool("search_documents")
result = tool.fn(query=query)
```

### 2. Track Metrics Accurately

```python
# Track all metrics
metrics = {
    "tokens_used": input_tokens + output_tokens,
    "input_tokens": input_tokens,
    "output_tokens": output_tokens,
    "time_seconds": elapsed_time,
    "tool_calls": len(tool_calls),
    "tool_sequence": [tool_name for tool_name in tool_calls],
    "agent_iterations": iteration_count,
    "cost_usd": self.calculate_cost(input_tokens, output_tokens)
}
```

### 3. Handle Errors Gracefully

```python
try:
    output = self._run_agent(prompt)
    success = True
    error = None
except Exception as e:
    output = f"Task failed: {str(e)}"
    success = False
    error = str(e)
    # Log error for debugging
    if self.verbose:
        print(f"Error: {e}")
```

### 4. Respect World Context

```python
world_context = task.get("world_context", {})
apps_needed = world_context.get("apps_needed", [])
docs = world_context.get("docs", [])

# Use context to guide tool selection
if "docs" in apps_needed:
    # Use docs server tools
    pass
```

### 5. Provide Clear Output

```python
# Return structured output
output = {
    "result": "Final answer",
    "files_created": ["output.txt"],
    "summary": "What was accomplished"
}
return json.dumps(output, indent=2)
```

## Examples

### Example 1: Simple Function-Calling Agent

```python
from agents.base import BaseAgent, AgentResult
import openai

class SimpleFunctionAgent(BaseAgent):
    def _load_tools(self):
        # Load from MCP servers
        tools = []
        # ... load tools ...
        return tools

    def execute_task(self, task):
        messages = [{"role": "user", "content": task["input_prompt"]}]

        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=messages,
            functions=self.tools
        )

        # Handle function calls
        while response.get("function_call"):
            function_name = response["function_call"]["name"]
            function_args = json.loads(response["function_call"]["arguments"])

            # Execute via MCP server
            result = self._execute_tool(function_name, function_args)

            messages.append({
                "role": "function",
                "name": function_name,
                "content": result
            })

            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=messages,
                functions=self.tools
            )

        return AgentResult(
            task_id=task["task_id"],
            output=response["choices"][0]["message"]["content"],
            success=True,
            metrics={"tokens_used": response["usage"]["total_tokens"]}
        )
```

### Example 2: ReAct Agent

```python
class ReActAgent(BaseAgent):
    def execute_task(self, task):
        thought_action_obs = []

        for i in range(self.max_iterations):
            # Think
            thought = self._generate_thought(task, thought_action_obs)

            # Act
            action, action_input = self._parse_action(thought)
            observation = self._execute_tool(action, action_input)

            thought_action_obs.append({
                "thought": thought,
                "action": action,
                "observation": observation
            })

            # Check if done
            if self._is_complete(observation):
                break

        final_answer = self._extract_answer(thought_action_obs)

        return AgentResult(
            task_id=task["task_id"],
            output=final_answer,
            success=True,
            metrics={"agent_iterations": i+1}
        )
```

## Testing Your Agent

### Unit Tests

```python
# tests/test_your_agent.py

import pytest
from agents.your_agent.agent import YourAgent

def test_agent_initialization():
    agent = YourAgent(config={})
    assert agent is not None
    assert len(agent.tools) > 0

def test_agent_execution():
    agent = YourAgent(config={})

    task = {
        "task_id": "test_001",
        "input_prompt": "Test task",
        "expected_response": "Test response",
        "rubric": [],
        "world_context": {}
    }

    result = agent.execute_task(task)

    assert result.task_id == "test_001"
    assert result.success == True
    assert result.output is not None
```

### Integration Tests

```bash
# Run on actual task
uv run python scripts/run_eval.py \
    --agent your-agent \
    --task marketing_001 \
    --run-id test-your-agent
```

### Performance Benchmarking

```bash
# Run on full suite
uv run python scripts/run_eval.py \
    --agent your-agent \
    --all \
    --run-id benchmark-your-agent

# Compare with other agents
uv run python scripts/analyze_results.py \
    benchmark-your-agent \
    benchmark-anthropic-sdk
```

## Troubleshooting

### Tools Not Loading

- Verify MCP servers are accessible
- Check import statements
- Ensure `get_tools()` is called correctly

### Tool Execution Fails

- Check tool parameter formatting
- Verify tool exists in MCP server
- Check error messages from MCP server

### Metrics Not Tracking

- Ensure you're updating metrics dict
- Call `self.calculate_cost()` for cost tracking
- Track tool calls in tool_sequence list

## Resources

- [BaseAgent Interface](base.py)
- [Anthropic SDK Example](anthropic_sdk/agent.py)
- [DeepAgents Example](deepagents/agent.py)
- [MCP Server Documentation](../world/mcp_servers/)
- [LangChain MCP Adapters](https://docs.langchain.com/oss/python/langchain/mcp)

## Questions?

Open an issue or reach out to the community!

---

Happy agent building! 🤖
