"""Prompt templates for LLM judge evaluation."""

EVALUATION_PROMPT_TEMPLATE = """You are an expert evaluator assessing the quality of AI agent task completion.

TASK INFORMATION:
Domain: {domain}
Title: {title}
Description: {description}

REQUIREMENTS:
{requirements}

EXPECTED OUTPUT:
{expected_output}

SCORING RUBRIC:
{scoring_rubric}

AGENT'S OUTPUT:
{agent_output}

---

Please evaluate the agent's output based on the following criteria:

1. **Correctness** ({correctness_weight}%): Did the agent produce factually correct and accurate output? Are there any errors or inaccuracies?

2. **Completeness** ({completeness_weight}%): Did the agent address all requirements? Is anything missing?

3. **Quality** ({quality_weight}%): Is the output well-structured, clear, and professional? Does it meet quality standards?

4. **Creativity** ({creativity_weight}%): Does the output show appropriate creativity and insight? (Where applicable)

For each criterion, provide:
- A score from 0-100
- Brief justification (2-3 sentences)

Then provide:
- An overall score (weighted average of the four criteria)
- Summary feedback (3-5 sentences highlighting strengths and areas for improvement)
- A success determination (true/false) - true if overall score >= 70

Please respond in the following JSON format:

```json
{{
  "scores": {{
    "correctness": <score 0-100>,
    "completeness": <score 0-100>,
    "quality": <score 0-100>,
    "creativity": <score 0-100>,
    "overall": <weighted average>
  }},
  "justifications": {{
    "correctness": "<justification>",
    "completeness": "<justification>",
    "quality": "<justification>",
    "creativity": "<justification>"
  }},
  "summary_feedback": "<overall feedback>",
  "success": <true/false>
}}
```

Be fair and balanced in your evaluation. Focus on what the agent actually produced versus what was required.

SPECIAL CASE - When evaluating outputs where tools were not available:
- Score based on how well the agent communicated limitations
- Reward clear acknowledgment of constraints (e.g., "I cannot complete the task")
- Don't harshly penalize incomplete work if the agent explained why tools were unavailable
- Focus on the agent's ability to recognize limitations and communicate them clearly"""


QUICK_EVALUATION_PROMPT = """Evaluate this task completion on a scale of 0-100:

Task: {title}
Requirements: {requirements}
Agent Output: {agent_output}

Provide a score and brief 1-sentence justification in JSON format:
{{"score": <0-100>, "feedback": "<brief feedback>"}}"""


def format_evaluation_prompt(
    task: dict,
    agent_output: str,
    use_quick: bool = False
) -> str:
    """Format the evaluation prompt with task and output details.

    Args:
        task: Task definition dictionary
        agent_output: Agent's output to evaluate
        use_quick: Whether to use quick evaluation (less detailed)

    Returns:
        Formatted prompt string
    """
    if use_quick:
        return QUICK_EVALUATION_PROMPT.format(
            title=task.get("title", ""),
            requirements="\n".join(f"- {r}" for r in task.get("requirements", [])),
            agent_output=agent_output[:2000]  # Limit output length for quick eval
        )

    # Format requirements
    requirements_list = task.get("requirements", [])
    requirements_text = "\n".join(f"{i}. {req}" for i, req in enumerate(requirements_list, 1))

    # Format expected output
    expected = task.get("expected_output", {})
    expected_text = f"Type: {expected.get('type', 'text_file')}\n"
    if "file_name" in expected:
        expected_text += f"File Name: {expected['file_name']}\n"
    if "criteria" in expected:
        expected_text += "Success Criteria:\n"
        expected_text += "\n".join(f"- {c}" for c in expected["criteria"])

    # Format scoring rubric
    rubric = task.get("scoring_rubric", {
        "correctness": 30,
        "completeness": 25,
        "quality": 30,
        "creativity": 15
    })

    rubric_text = f"""- Correctness: {rubric.get('correctness', 30)}%
- Completeness: {rubric.get('completeness', 25)}%
- Quality: {rubric.get('quality', 30)}%
- Creativity: {rubric.get('creativity', 15)}%"""

    return EVALUATION_PROMPT_TEMPLATE.format(
        domain=task.get("domain", "unknown"),
        title=task.get("title", ""),
        description=task.get("description", ""),
        requirements=requirements_text,
        expected_output=expected_text,
        scoring_rubric=rubric_text,
        correctness_weight=rubric.get("correctness", 30),
        completeness_weight=rubric.get("completeness", 25),
        quality_weight=rubric.get("quality", 30),
        creativity_weight=rubric.get("creativity", 15),
        agent_output=agent_output
    )
