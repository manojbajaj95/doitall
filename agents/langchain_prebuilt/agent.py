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
        """Load tools from MCP configuration.

        Returns:
            List of LangChain Tool objects
        """
        tools = []

        # Add built-in file operations
        def read_file(file_path: str) -> str:
            """Read content from a file."""
            try:
                path = Path(file_path)
                if path.exists():
                    return path.read_text()
                return f"File not found: {file_path}"
            except Exception as e:
                return f"Error reading file: {str(e)}"

        def write_file(input_str: str) -> str:
            """Write content to a file. Format: 'filepath: content'."""
            try:
                if ':' not in input_str:
                    return "Error: Format should be 'filepath: content'"
                filepath, content = input_str.split(':', 1)
                filepath = filepath.strip()
                content = content.strip()
                path = Path(filepath)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
                return f"Successfully wrote to {filepath}"
            except Exception as e:
                return f"Error writing file: {str(e)}"

        tools.append(Tool(
            name="read_file",
            func=read_file,
            description="Read content from a file. Input should be the absolute file path."
        ))

        tools.append(Tool(
            name="write_file",
            func=write_file,
            description="Write content to a file. Input should be in format 'filepath: content'."
        ))

        # Load MCP custom tools
        tool_schemas = get_tool_schemas()
        for tool_schema in tool_schemas:
            tool_name = tool_schema["name"]
            tool_desc = tool_schema["description"]

            # Create tool function that wraps mock implementation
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
        task_id = task.get("id", "unknown")
        description = task.get("description", "")
        requirements = task.get("requirements", [])
        expected_output = task.get("expected_output", {})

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
                # Construct full path from dataset
                full_path = Path("datasets") / task.get("domain", "") / file_path
                prompt_parts.append(f"- {full_path}")

        if expected_output:
            prompt_parts.append("")
            prompt_parts.append(f"Expected Output Type: {expected_output.get('type', 'text_file')}")
            if "file_name" in expected_output:
                prompt_parts.append(f"Output File Name: {expected_output['file_name']}")

        prompt_parts.append("")
        prompt_parts.append("Please complete this task and provide the output.")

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
