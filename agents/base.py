"""Base agent interface for all agent implementations."""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime


@dataclass
class AgentResult:
    """Result from agent execution with metrics and outputs."""

    task_id: str
    output: Any
    success: bool
    metrics: Dict[str, Any]
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary for serialization."""
        return {
            "task_id": self.task_id,
            "output": self.output,
            "success": self.success,
            "metrics": self.metrics,
            "error": self.error,
            "timestamp": self.timestamp
        }


class BaseAgent:
    """Base interface for all agent implementations.

    All agents must inherit from this class and implement the execute_task method.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the agent with optional configuration.

        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.name = self.__class__.__name__

    def execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task and return results with metrics.

        This method must be implemented by all agent subclasses.

        Args:
            task: Task definition from dataset containing:
                - task_id: Task identifier
                - domain: Task domain (e.g., marketing, analytics)
                - input_prompt: Task description/prompt for the agent
                - expected_response: Expected output description
                - rubric: List of evaluation criteria with weights
                - world_context: Dict with files, docs, apps_needed

        Returns:
            AgentResult containing:
                - task_id: Task identifier
                - output: Agent's output (file path, content, etc.)
                - success: Whether task completed successfully
                - metrics: Dict with tokens, time, tool_calls, etc.
                - error: Error message if task failed

        Raises:
            NotImplementedError: If subclass doesn't implement this method
        """
        raise NotImplementedError(
            f"{self.name} must implement the execute_task method"
        )

    def get_metrics_template(self) -> Dict[str, Any]:
        """Get a template for metrics tracking.

        Returns:
            Dictionary with standard metrics fields
        """
        return {
            "tokens_used": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "time_seconds": 0.0,
            "tool_calls": 0,
            "tool_sequence": [],
            "agent_iterations": 0,
            "cost_usd": 0.0
        }

    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        model: str = "claude-sonnet-4-5"
    ) -> float:
        """Calculate cost based on token usage.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model name for pricing

        Returns:
            Estimated cost in USD
        """
        # Pricing as of January 2025 (per 1M tokens)
        pricing = {
            "claude-sonnet-4-5": {"input": 3.00, "output": 15.00},
            "claude-opus-4-5": {"input": 15.00, "output": 75.00},
            "claude-haiku-4": {"input": 0.25, "output": 1.25},
        }

        if model not in pricing:
            model = "claude-sonnet-4-5"  # Default

        input_cost = (input_tokens / 1_000_000) * pricing[model]["input"]
        output_cost = (output_tokens / 1_000_000) * pricing[model]["output"]

        return round(input_cost + output_cost, 4)

    def __str__(self) -> str:
        """String representation of the agent."""
        return f"{self.name}(config={self.config})"

    def __repr__(self) -> str:
        """Detailed representation of the agent."""
        return self.__str__()
