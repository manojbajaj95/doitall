"""DeepAgents - Using LangChain's create_deep_agent.

Reference: https://github.com/langchain-ai/deepagents
"""

import os
import time
from typing import Dict, Any, List, Optional
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain.tools import Tool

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

    def _load_tools(self) -> List[Tool]:
        """Load custom tools from MCP configuration."""
        tools = []

        # Load MCP custom tools
        tool_schemas = get_tool_schemas()

        for tool_schema in tool_schemas:
            tool_name = tool_schema["name"]
            tool_desc = tool_schema["description"]

            def make_tool_func(name):
                def tool_func(**kwargs):
                    return execute_mock_tool(name, **kwargs)
                return tool_func

            tools.append(Tool(
                name=tool_name,
                func=make_tool_func(tool_name),
                description=tool_desc
            ))

        return tools

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task using DeepAgents."""
        task_id = task.get("id", "unknown")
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
        description = task.get("description", "")
        requirements = task.get("requirements", [])
        input_files = task.get("input_files", [])
        expected_output = task.get("expected_output", {})

        prompt_parts = [
            f"Task: {description}",
            "",
            "Requirements:"
        ]

        for i, req in enumerate(requirements, 1):
            prompt_parts.append(f"{i}. {req}")

        if input_files:
            prompt_parts.append("")
            prompt_parts.append("Input Files:")
            for file_path in input_files:
                full_path = Path("datasets") / task.get("domain", "") / file_path
                prompt_parts.append(f"- {full_path}")

        if expected_output:
            prompt_parts.append("")
            prompt_parts.append(f"Expected Output Type: {expected_output.get('type', 'text_file')}")
            if "file_name" in expected_output:
                prompt_parts.append(f"Output File Name: {expected_output['file_name']}")

        prompt_parts.append("")
        prompt_parts.append("Complete this task methodically.")

        return "\n".join(prompt_parts)
