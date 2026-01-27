"""Prompt templates for LLM judge evaluation."""

RUBRIC_BASED_EVALUATION_TEMPLATE = """You are an expert evaluator assessing AI agent task completion using a detailed rubric.

TASK INFORMATION:
Domain: {domain}
Task ID: {task_id}
Input Prompt: {input_prompt}

EXPECTED RESPONSE:
{expected_response}

AGENT'S OUTPUT:
{agent_output}

---

EVALUATION RUBRIC:
Please evaluate the agent's output against each criterion below. Each criterion has a specific validation type and weight.

{rubric_criteria}

---

VALIDATION TYPES:
- **count**: Verify specific quantities (e.g., "exactly 5 posts")
- **pattern**: Check for patterns or format requirements (e.g., "3-5 hashtags each")
- **semantic**: Assess meaning and content quality using LLM judgment
- **metric**: Evaluate against numeric thresholds
- **structure**: Verify format and organization requirements

For each criterion, provide:
- score: Points earned (0 to max weight)
- max_score: Maximum possible points (from weight)
- passed: true/false - whether criterion was met
- feedback: Brief justification (2-3 sentences)

Please respond in the following JSON format:

```json
{{
  "total_score": <sum of all scores>,
  "max_score": <sum of all max scores>,
  "percentage": <total_score / max_score * 100>,
  "criteria_scores": [
    {{
      "criterion": "<criterion text>",
      "validation_type": "<type>",
      "score": <points earned>,
      "max_score": <max points>,
      "passed": <true/false>,
      "feedback": "<justification>"
    }},
    ...
  ],
  "overall_feedback": "<3-5 sentences summarizing performance>",
  "success": <true if percentage >= 70, else false>
}}
```

Be objective and fair. Reward partial completion appropriately. Focus on what was actually accomplished versus what was required."""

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


def format_rubric_evaluation_prompt(
    task: dict,
    agent_output: str
) -> str:
    """Format rubric-based evaluation prompt.

    Args:
        task: Task definition with rubric
        agent_output: Agent's output to evaluate

    Returns:
        Formatted prompt string
    """
    # Extract rubric criteria
    rubric = task.get("rubric", [])

    rubric_text = ""
    for i, criterion in enumerate(rubric, 1):
        criterion_text = criterion.get("criterion", "")
        weight = criterion.get("weight", 0)
        validation_type = criterion.get("validation_type", "semantic")

        rubric_text += f"\n{i}. **{criterion_text}**\n"
        rubric_text += f"   - Validation Type: {validation_type}\n"
        rubric_text += f"   - Weight: {weight} points\n"

    return RUBRIC_BASED_EVALUATION_TEMPLATE.format(
        domain=task.get("domain", "unknown"),
        task_id=task.get("task_id", "unknown"),
        input_prompt=task.get("input_prompt", ""),
        expected_response=task.get("expected_response", ""),
        agent_output=agent_output,
        rubric_criteria=rubric_text
    )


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
    # Check if task uses new rubric-based schema
    if "rubric" in task and isinstance(task["rubric"], list):
        return format_rubric_evaluation_prompt(task, agent_output)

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
