"""LLM Judge for evaluating agent task completion."""

import os
import json
import time
from typing import Dict, Any, Optional

from anthropic import Anthropic

from evaluator.prompts import format_evaluation_prompt


class Judge:
    """LLM-based judge for evaluating agent outputs using Claude."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the judge with configuration.

        Args:
            config: Configuration dictionary for judge settings
        """
        self.config = config or {}
        self.model = self.config.get("model", "claude-sonnet-4-5")
        self.temperature = self.config.get("temperature", 0.3)
        self.max_tokens = self.config.get("max_tokens", 2048)
        self.retry_on_error = self.config.get("retry_on_error", True)
        self.max_retries = self.config.get("max_retries", 3)

        # Initialize Anthropic client
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")

        self.client = Anthropic(api_key=api_key)

    def evaluate(
        self,
        task: Dict[str, Any],
        agent_output: str,
        quick: bool = False
    ) -> Dict[str, Any]:
        """Evaluate an agent's output for a given task.

        Args:
            task: Task definition dictionary
            agent_output: Agent's output to evaluate
            quick: Use quick evaluation (faster, less detailed)

        Returns:
            Evaluation dictionary with scores and feedback
        """
        # Format evaluation prompt
        prompt = format_evaluation_prompt(task, agent_output, use_quick=quick)

        # Call Claude API with retries
        evaluation = self._call_claude_with_retry(prompt)

        # Parse and validate response
        parsed_evaluation = self._parse_evaluation(evaluation, task)

        return parsed_evaluation

    def _call_claude_with_retry(self, prompt: str) -> str:
        """Call Claude API with retry logic.

        Args:
            prompt: Evaluation prompt

        Returns:
            Claude's response text

        Raises:
            Exception: If all retries fail
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )

                # Extract text from response
                if response.content and len(response.content) > 0:
                    return response.content[0].text

                raise ValueError("Empty response from Claude")

            except Exception as e:
                last_error = e
                if not self.retry_on_error or attempt == self.max_retries - 1:
                    raise

                # Wait before retry (exponential backoff)
                wait_time = 2 ** attempt
                time.sleep(wait_time)

        raise last_error

    def _parse_evaluation(
        self,
        evaluation_text: str,
        task: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Parse evaluation response into structured format.

        Args:
            evaluation_text: Raw evaluation text from Claude
            task: Original task definition

        Returns:
            Parsed evaluation dictionary
        """
        try:
            # Try to extract JSON from response
            # Look for JSON code block first
            if "```json" in evaluation_text:
                json_start = evaluation_text.find("```json") + 7
                json_end = evaluation_text.find("```", json_start)
                json_text = evaluation_text[json_start:json_end].strip()
            elif "```" in evaluation_text:
                json_start = evaluation_text.find("```") + 3
                json_end = evaluation_text.find("```", json_start)
                json_text = evaluation_text[json_start:json_end].strip()
            else:
                # Try to find JSON object directly
                json_start = evaluation_text.find("{")
                json_end = evaluation_text.rfind("}") + 1
                json_text = evaluation_text[json_start:json_end].strip()

            evaluation_data = json.loads(json_text)

            # Check if this is rubric-based evaluation (new format)
            if "criteria_scores" in evaluation_data:
                # New rubric-based format - already in correct structure
                if "summary_feedback" not in evaluation_data:
                    evaluation_data["summary_feedback"] = evaluation_data.get("overall_feedback", "")
                if "success" not in evaluation_data:
                    evaluation_data["success"] = evaluation_data.get("percentage", 0) >= 70

                return evaluation_data

            # Old format - validate required fields
            required_fields = ["scores", "summary_feedback", "success"]
            for field in required_fields:
                if field not in evaluation_data:
                    raise ValueError(f"Missing required field: {field}")

            # Ensure all score fields exist
            score_fields = ["correctness", "completeness", "quality", "creativity", "overall"]
            for field in score_fields:
                if field not in evaluation_data["scores"]:
                    evaluation_data["scores"][field] = 0

            return evaluation_data

        except (json.JSONDecodeError, ValueError) as e:
            # Fallback: create a default evaluation
            print(f"Warning: Failed to parse evaluation JSON: {e}")
            print(f"Raw response: {evaluation_text[:500]}")

            # Create default evaluation based on task schema
            if "rubric" in task:
                # Rubric-based fallback
                max_score = sum(criterion.get("weight", 0) for criterion in task["rubric"])
                return {
                    "total_score": 0,
                    "max_score": max_score,
                    "percentage": 0,
                    "criteria_scores": [],
                    "overall_feedback": f"Evaluation parsing failed: {evaluation_text[:200]}",
                    "success": False,
                    "parse_error": True
                }
            else:
                # Old format fallback
                return {
                    "scores": {
                        "correctness": 50,
                        "completeness": 50,
                        "quality": 50,
                        "creativity": 50,
                        "overall": 50
                    },
                    "justifications": {
                        "correctness": "Unable to parse evaluation",
                        "completeness": "Unable to parse evaluation",
                        "quality": "Unable to parse evaluation",
                        "creativity": "Unable to parse evaluation"
                    },
                    "summary_feedback": f"Evaluation parsing failed: {evaluation_text[:200]}",
                    "success": False,
                    "parse_error": True
                }

    def batch_evaluate(
        self,
        evaluations: list[tuple[Dict[str, Any], str]]
    ) -> list[Dict[str, Any]]:
        """Evaluate multiple agent outputs in batch.

        Args:
            evaluations: List of (task, agent_output) tuples

        Returns:
            List of evaluation dictionaries
        """
        results = []

        for task, agent_output in evaluations:
            try:
                evaluation = self.evaluate(task, agent_output)
                results.append(evaluation)
            except Exception as e:
                # Create error evaluation
                results.append({
                    "scores": {
                        "correctness": 0,
                        "completeness": 0,
                        "quality": 0,
                        "creativity": 0,
                        "overall": 0
                    },
                    "summary_feedback": f"Evaluation failed: {str(e)}",
                    "success": False,
                    "error": str(e)
                })

        return results
