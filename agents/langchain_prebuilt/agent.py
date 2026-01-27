"""LangChain ReAct Agent implementation with metrics tracking."""

import os
import time
from typing import Dict, Any, List, Optional
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain.prompts import PromptTemplate
from langchain_core.callbacks import BaseCallbackHandler

from agents.base import BaseAgent, AgentResult
from tools.loader import get_tool_schemas, execute_mock_tool


class MetricsCallbackHandler(BaseCallbackHandler):
    """Callback handler to track metrics during agent execution."""

    def __init__(self):
        self.metrics = {
            "input_tokens": 0,
            "output_tokens": 0,
            "tool_calls": 0,
            "tool_sequence": [],
            "agent_iterations": 0,
        }

    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs):
        """Track when LLM is called."""
        pass

    def on_llm_end(self, response, **kwargs):
        """Track LLM token usage."""
        if hasattr(response, 'llm_output') and response.llm_output:
            usage = response.llm_output.get('token_usage', {})
            self.metrics["input_tokens"] += usage.get('prompt_tokens', 0)
            self.metrics["output_tokens"] += usage.get('completion_tokens', 0)

    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs):
        """Track tool usage."""
        tool_name = serialized.get("name", "unknown")
        self.metrics["tool_calls"] += 1
        self.metrics["tool_sequence"].append(tool_name)

    def on_agent_action(self, action, **kwargs):
        """Track agent iterations."""
        self.metrics["agent_iterations"] += 1


class LangChainReActAgent(BaseAgent):
    """LangChain ReAct agent with Anthropic Claude and MCP tools.

    This agent uses LangChain's built-in ReAct agent pattern with:
    - Claude Sonnet 4.5 as the LLM
    - MCP tools loaded dynamically
    - Comprehensive metrics tracking
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the LangChain ReAct agent.

        Args:
            config: Configuration dictionary with agent settings
        """
        super().__init__(config)

        # Get configuration
        self.model_name = self.config.get("model", "claude-sonnet-4-5")
        self.temperature = self.config.get("temperature", 0.7)
        self.max_iterations = self.config.get("max_iterations", 15)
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

        # Tools will be loaded from MCP (or mock tools)
        self.tools = self._load_tools()

        # Create agent
        self.agent_executor = self._create_agent()

    def _load_tools(self) -> List[Tool]:
        """Load tools from MCP servers.

        Returns:
            List of LangChain Tool objects
        """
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

                        tools.append(Tool(
                            name=tool_info.name,
                            func=make_tool_wrapper(server_module, tool_info.name),
                            description=tool_info.description or f"{tool_info.name} function"
                        ))

        except Exception as e:
            print(f"Warning: Could not load MCP tools: {e}")

        return tools

    def _create_agent(self) -> AgentExecutor:
        """Create the ReAct agent executor.

        Returns:
            Configured AgentExecutor
        """
        # ReAct prompt template
        template = """Answer the following questions as best you can. You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

IMPORTANT: If a tool returns an error about not being implemented:
- Do not retry that tool
- State clearly: "I cannot complete the task"
- Explain what is missing

Begin!

Question: {input}
Thought: {agent_scratchpad}"""

        prompt = PromptTemplate.from_template(template)

        # Create agent
        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        # Create executor
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=self.verbose,
            max_iterations=self.max_iterations,
            handle_parsing_errors=True,
            return_intermediate_steps=True
        )

        return agent_executor

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task using the LangChain ReAct agent.

        Args:
            task: Task definition from dataset

        Returns:
            AgentResult with output and metrics
        """
        task_id = task.get("task_id", task.get("id", "unknown"))

        # Build task prompt
        task_prompt = self._build_task_prompt(task)

        # Create metrics callback
        metrics_callback = MetricsCallbackHandler()

        # Execute task
        start_time = time.time()
        success = False
        output = None
        error = None

        try:
            result = self.agent_executor.invoke(
                {"input": task_prompt},
                {"callbacks": [metrics_callback]}
            )

            output = result.get("output", "")
            success = True

        except Exception as e:
            error = str(e)
            output = f"Task failed with error: {error}"

        end_time = time.time()
        elapsed_time = end_time - start_time

        # Compile metrics
        metrics = self._compile_metrics(
            metrics_callback.metrics,
            elapsed_time
        )

        # Create result
        return AgentResult(
            task_id=task_id,
            output=output,
            success=success,
            metrics=metrics,
            error=error
        )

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

        prompt_parts.append("Please complete this task using the available tools.")

        return "\n".join(prompt_parts)

    def _compile_metrics(
        self,
        callback_metrics: Dict[str, Any],
        elapsed_time: float
    ) -> Dict[str, Any]:
        """Compile all metrics into final metrics dictionary.

        Args:
            callback_metrics: Metrics from callback handler
            elapsed_time: Total execution time in seconds

        Returns:
            Complete metrics dictionary
        """
        input_tokens = callback_metrics.get("input_tokens", 0)
        output_tokens = callback_metrics.get("output_tokens", 0)
        total_tokens = input_tokens + output_tokens

        metrics = {
            "tokens_used": total_tokens,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "time_seconds": round(elapsed_time, 2),
            "tool_calls": callback_metrics.get("tool_calls", 0),
            "tool_sequence": callback_metrics.get("tool_sequence", []),
            "agent_iterations": callback_metrics.get("agent_iterations", 0),
            "cost_usd": self.calculate_cost(
                input_tokens,
                output_tokens,
                self.model_name
            )
        }

        return metrics
