"""Anthropic SDK Agent - direct API usage with tool calling."""

import os
import time
import json
from typing import Dict, Any, List, Optional
from pathlib import Path

from anthropic import Anthropic
from anthropic.types import Message, TextBlock, ToolUseBlock

from agents.base import BaseAgent, AgentResult
from tools.loader import get_tool_schemas, execute_mock_tool


class AnthropicSDKAgent(BaseAgent):
    """Agent using direct Anthropic SDK with native tool calling.

    This agent uses the Anthropic SDK directly without LangChain,
    demonstrating the native Claude API tool-calling capabilities.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Anthropic SDK agent.

        Args:
            config: Configuration dictionary with agent settings
        """
        super().__init__(config)

        # Get configuration
        self.model_name = self.config.get("model", "claude-sonnet-4-5")
        self.temperature = self.config.get("temperature", 0.7)
        self.max_iterations = self.config.get("max_iterations", 15)
        self.max_tokens = self.config.get("max_tokens", 8192)
        self.verbose = self.config.get("verbose", True)

        # Initialize Anthropic client
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")

        self.client = Anthropic(api_key=api_key)

        # Load tool definitions
        self.tools = self._load_tools()

        # Metrics tracking
        self.metrics = {
            "input_tokens": 0,
            "output_tokens": 0,
            "tool_calls": 0,
            "tool_sequence": [],
            "agent_iterations": 0,
        }

    def _load_tools(self) -> List[Dict[str, Any]]:
        """Load tools from MCP servers.

        Returns:
            List of tool definitions in Anthropic format
        """
        tools = []

        # Load tools from world MCP servers using fastmcp's introspection
        try:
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

            # Extract tools from each MCP server
            for server_name, server_module in mcp_servers.items():
                if hasattr(server_module, "mcp"):
                    mcp_instance = server_module.mcp
                    # Get tools from FastMCP instance using get_tools()
                    mcp_tools = mcp_instance.get_tools()

                    for tool_info in mcp_tools:
                        # FastMCP returns tool info with name, description, and input_schema
                        tools.append({
                            "name": tool_info.name,
                            "description": tool_info.description or f"{tool_info.name} function",
                            "input_schema": tool_info.input_schema
                        })

        except Exception as e:
            print(f"Warning: Could not load MCP tools: {e}")

        return tools

    def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Execute a tool and return result.

        Args:
            tool_name: Name of the tool to execute
            tool_input: Input parameters for the tool

        Returns:
            Tool execution result as string
        """
        self.metrics["tool_calls"] += 1
        self.metrics["tool_sequence"].append(tool_name)

        try:
            # Load MCP servers
            from world.mcp_servers import (
                files_server, docs_server, sheets_server,
                email_server, calendar_server, chat_server, pdfs_server
            )

            # Map of all MCP servers
            mcp_servers = {
                "files": files_server,
                "docs": docs_server,
                "sheets": sheets_server,
                "email": email_server,
                "calendar": calendar_server,
                "chat": chat_server,
                "pdfs": pdfs_server
            }

            # Find and execute the tool
            for server_name, server_module in mcp_servers.items():
                if hasattr(server_module, "mcp"):
                    mcp_instance = server_module.mcp
                    # Get the tool using get_tool()
                    try:
                        tool = mcp_instance.get_tool(tool_name)
                        if tool:
                            # Call the tool function with provided inputs
                            result = tool.fn(**tool_input)
                            return result
                    except (AttributeError, KeyError):
                        continue

            # If tool not found in MCP servers
            return f"Error: Tool '{tool_name}' not found in any MCP server"

        except Exception as e:
            return f"Error executing tool {tool_name}: {str(e)}"

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task using the Anthropic SDK agent.

        Args:
            task: Task definition from dataset

        Returns:
            AgentResult with output and metrics
        """
        task_id = task.get("task_id", task.get("id", "unknown"))

        # Reset metrics
        self.metrics = {
            "input_tokens": 0,
            "output_tokens": 0,
            "tool_calls": 0,
            "tool_sequence": [],
            "agent_iterations": 0,
        }

        # Build task prompt
        task_prompt = self._build_task_prompt(task)

        # Execute task with agentic loop
        start_time = time.time()
        success = False
        output = None
        error = None

        try:
            # Agentic loop
            messages = [{"role": "user", "content": task_prompt}]

            for iteration in range(self.max_iterations):
                self.metrics["agent_iterations"] += 1

                if self.verbose:
                    print(f"  Iteration {iteration + 1}/{self.max_iterations}")

                # Call Claude API
                response = self.client.messages.create(
                    model=self.model_name,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    system=self._get_system_prompt(),
                    tools=self.tools,
                    messages=messages
                )

                # Track token usage
                if hasattr(response, 'usage'):
                    self.metrics["input_tokens"] += response.usage.input_tokens
                    self.metrics["output_tokens"] += response.usage.output_tokens

                # Check stop reason
                if response.stop_reason == "end_turn":
                    # Extract final answer
                    for block in response.content:
                        if isinstance(block, TextBlock):
                            output = block.text
                    success = True
                    break

                elif response.stop_reason == "tool_use":
                    # Process tool calls
                    tool_results = []

                    for block in response.content:
                        if isinstance(block, ToolUseBlock):
                            tool_name = block.name
                            tool_input = block.input

                            if self.verbose:
                                print(f"    Using tool: {tool_name}")

                            # Execute tool
                            result = self._execute_tool(tool_name, tool_input)

                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result
                            })

                    # Add assistant response to messages
                    messages.append({
                        "role": "assistant",
                        "content": response.content
                    })

                    # Add tool results to messages
                    messages.append({
                        "role": "user",
                        "content": tool_results
                    })

                else:
                    # Unexpected stop reason
                    output = f"Unexpected stop reason: {response.stop_reason}"
                    success = False
                    break

            # If we hit max iterations without completion
            if output is None:
                output = "Agent reached maximum iterations without completing the task"
                success = False

        except Exception as e:
            error = str(e)
            output = f"Task failed with error: {error}"
            success = False

        end_time = time.time()
        elapsed_time = end_time - start_time

        # Compile metrics
        metrics = self._compile_metrics(elapsed_time)

        # Create result
        return AgentResult(
            task_id=task_id,
            output=output or "",
            success=success,
            metrics=metrics,
            error=error
        )

    def _get_system_prompt(self) -> str:
        """Get system prompt with tool handling guidance.

        Returns:
            System prompt string
        """
        return """You are an AI assistant helping users complete tasks.

IMPORTANT: If a tool returns an error indicating it is not implemented or not available:
1. Do NOT retry the same tool multiple times
2. Acknowledge the limitation clearly to the user
3. Explain what you cannot accomplish without that tool
4. Respond with: "I cannot complete the task" if no alternatives exist
5. Try to provide partial value if possible using only available tools

Work step by step and use the available tools effectively to complete the user's request."""

    def _build_task_prompt(self, task: Dict[str, Any]) -> str:
        """Build a comprehensive prompt for the task.

        Args:
            task: Task definition

        Returns:
            Formatted prompt string
        """
        # Handle new task schema
        input_prompt = task.get("input_prompt", task.get("description", ""))
        world_context = task.get("world_context", {})

        prompt_parts = [
            "Task:",
            input_prompt,
            ""
        ]

        # Add world context information
        if world_context:
            apps_needed = world_context.get("apps_needed", [])
            if apps_needed:
                prompt_parts.append("Available Applications:")
                for app in apps_needed:
                    prompt_parts.append(f"- {app.title()} (use {app}_* tools)")
                prompt_parts.append("")

            # List specific docs if mentioned
            docs = world_context.get("docs", [])
            if docs:
                prompt_parts.append("Relevant Documents:")
                for doc in docs:
                    prompt_parts.append(f"- {doc} (use get_document or search_documents)")
                prompt_parts.append("")

            # List specific files if mentioned
            files = world_context.get("files", [])
            if files:
                prompt_parts.append("Relevant Files:")
                for file in files:
                    prompt_parts.append(f"- {file} (use read_file or search_files)")
                prompt_parts.append("")

        prompt_parts.append("Please complete this task step by step using the available tools.")
        prompt_parts.append("When done, provide your final answer with the completed work.")

        return "\n".join(prompt_parts)

    def _compile_metrics(self, elapsed_time: float) -> Dict[str, Any]:
        """Compile all metrics into final metrics dictionary.

        Args:
            elapsed_time: Total execution time in seconds

        Returns:
            Complete metrics dictionary
        """
        total_tokens = self.metrics["input_tokens"] + self.metrics["output_tokens"]

        metrics = {
            "tokens_used": total_tokens,
            "input_tokens": self.metrics["input_tokens"],
            "output_tokens": self.metrics["output_tokens"],
            "time_seconds": round(elapsed_time, 2),
            "tool_calls": self.metrics["tool_calls"],
            "tool_sequence": self.metrics["tool_sequence"],
            "agent_iterations": self.metrics["agent_iterations"],
            "cost_usd": self.calculate_cost(
                self.metrics["input_tokens"],
                self.metrics["output_tokens"],
                self.model_name
            )
        }

        return metrics
