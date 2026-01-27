"""DeepAgents - Using LangChain's create_deep_agent.

Reference: https://github.com/langchain-ai/deepagents
"""

import os
import time
from typing import Dict, Any, List, Optional
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain_core.tools import StructuredTool

from agents.base import BaseAgent, AgentResult
from tools.loader import get_tool_schemas, execute_mock_tool

# Import DeepAgents
try:
    from deepagents import create_deep_agent
    DEEPAGENTS_AVAILABLE = True
except ImportError:
    DEEPAGENTS_AVAILABLE = False


class DeepAgentsAgent(BaseAgent):
    """Agent using LangChain's DeepAgents with create_deep_agent."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the DeepAgents agent."""
        super().__init__(config)

        if not DEEPAGENTS_AVAILABLE:
            raise ImportError(
                "DeepAgents not installed. "
                "Install with: pip install git+https://github.com/langchain-ai/deepagents.git"
            )

        # Get configuration
        self.model_name = self.config.get("model", "claude-sonnet-4-5")
        self.temperature = self.config.get("temperature", 0.7)
        self.verbose = self.config.get("verbose", True)

        # Initialize LLM
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")

        self.llm = ChatAnthropic(
            model=self.model_name,
            temperature=self.temperature,
            anthropic_api_key=api_key
        )

        # Load tools
        self.tools = self._load_tools()

        # System prompt for DeepAgents
        self.system_prompt = """You are a highly capable AI assistant with advanced reasoning abilities.

Your job is to complete tasks methodically and thoroughly using the available tools.

When solving tasks, follow this approach:
1. PLAN: Break down the task into clear steps
2. EXECUTE: Use tools strategically to complete each step
3. REFLECT: Assess your progress after each action
4. ADJUST: If stuck, try a different approach
5. VERIFY: Check your work meets all requirements before finishing

IMPORTANT - When tools are not available:
- Recognize tool implementation errors
- Respond: "I cannot complete the task"
- Explain limitations clearly
- Do not retry unavailable tools multiple times

Think step-by-step and be thorough in your responses."""

        # Create DeepAgent
        self.agent = create_deep_agent(
            tools=self.tools,
            system_prompt=self.system_prompt,
            llm=self.llm
        )

    def _load_tools(self) -> List[StructuredTool]:
        """Load tools from MCP servers."""
        tools = []

        try:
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

            # Extract tools from each MCP server
            for server_name, server_module in mcp_servers.items():
                if hasattr(server_module, "mcp"):
                    mcp_instance = server_module.mcp
                    # Get tools from FastMCP instance
                    mcp_tools = mcp_instance.get_tools()

                    for tool_info in mcp_tools:
                        # Create a wrapper that calls the actual MCP function
                        def make_tool_wrapper(server_mod, t_name):
                            def wrapper(**kwargs):
                                tool = server_mod.mcp.get_tool(t_name)
                                return tool.fn(**kwargs)
                            return wrapper

                        tools.append(StructuredTool.from_function(
                            func=make_tool_wrapper(server_module, tool_info.name),
                            name=tool_info.name,
                            description=tool_info.description or f"{tool_info.name} function"
                        ))

        except Exception as e:
            print(f"Warning: Could not load MCP tools: {e}")

        return tools

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task using DeepAgents."""
        task_id = task.get("task_id", task.get("id", "unknown"))
        task_prompt = self._build_task_prompt(task)

        start_time = time.time()
        success = False
        output = None
        error = None

        try:
            # Run DeepAgent
            result = self.agent.invoke({"input": task_prompt})
            output = result.get("output", str(result))
            success = True

        except Exception as e:
            error = str(e)
            output = f"Task failed with error: {error}"

        end_time = time.time()
        elapsed_time = end_time - start_time

        # Metrics (DeepAgents doesn't expose detailed metrics easily)
        metrics = {
            "tokens_used": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "time_seconds": round(elapsed_time, 2),
            "tool_calls": 0,
            "tool_sequence": [],
            "agent_iterations": 0,
            "cost_usd": 0.0
        }

        return AgentResult(
            task_id=task_id,
            output=output,
            success=success,
            metrics=metrics,
            error=error
        )

    def _build_task_prompt(self, task: Dict[str, Any]) -> str:
        """Build task prompt."""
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

        prompt_parts.append("Complete this task methodically using the available tools.")

        return "\n".join(prompt_parts)
