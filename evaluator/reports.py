"""Report generation and result persistence utilities."""

import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime


def generate_report(
    aggregated_metrics: Dict[str, Any],
    individual_results: List[Dict[str, Any]],
    agent_name: str,
    run_id: str
) -> str:
    """Generate a comprehensive markdown report.

    Args:
        aggregated_metrics: Aggregated metrics across all tasks
        individual_results: List of individual task results
        agent_name: Name of the agent being evaluated
        run_id: Unique run identifier

    Returns:
        Markdown report string
    """
    summary = aggregated_metrics.get("summary", {})
    scores = aggregated_metrics.get("scores", {})
    resources = aggregated_metrics.get("resources", {})
    by_domain = aggregated_metrics.get("by_domain", {})
    by_difficulty = aggregated_metrics.get("by_difficulty", {})

    lines = [
        f"# Evaluation Report: {agent_name}",
        "",
        f"**Run ID:** `{run_id}`",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Agent:** {agent_name}",
        "",
        "---",
        "",
        "## Summary",
        "",
        f"- **Total Tasks:** {summary.get('total_tasks', 0)}",
        f"- **Successful Tasks:** {summary.get('successful_tasks', 0)}",
        f"- **Success Rate:** {summary.get('success_rate', 0)}%",
        f"- **Agent Completion Rate:** {summary.get('agent_completion_rate', 0)}%",
        "",
        "## Overall Scores",
        "",
        f"- **Average Score:** {scores.get('overall', {}).get('mean', 0):.2f}/100",
        f"- **Median Score:** {scores.get('overall', {}).get('median', 0):.2f}/100",
        f"- **Score Range:** {scores.get('overall', {}).get('min', 0):.2f} - {scores.get('overall', {}).get('max', 0):.2f}",
        f"- **Standard Deviation:** {scores.get('overall', {}).get('std_dev', 0):.2f}",
        "",
        "### Breakdown by Criterion",
        "",
        f"| Criterion | Average Score |",
        f"|-----------|---------------|",
        f"| Correctness | {scores.get('correctness', {}).get('mean', 0):.2f}/100 |",
        f"| Completeness | {scores.get('completeness', {}).get('mean', 0):.2f}/100 |",
        f"| Quality | {scores.get('quality', {}).get('mean', 0):.2f}/100 |",
        f"| Creativity | {scores.get('creativity', {}).get('mean', 0):.2f}/100 |",
        "",
        "## Resource Usage",
        "",
        f"- **Total Tokens:** {resources.get('total_tokens', 0):,}",
        f"- **Average Tokens per Task:** {resources.get('avg_tokens_per_task', 0):,.0f}",
        f"- **Total Time:** {resources.get('total_time_seconds', 0):.2f}s",
        f"- **Average Time per Task:** {resources.get('avg_time_per_task', 0):.2f}s",
        f"- **Total Cost:** ${resources.get('total_cost_usd', 0):.2f}",
        f"- **Average Cost per Task:** ${resources.get('avg_cost_per_task', 0):.4f}",
        f"- **Total Tool Calls:** {resources.get('total_tool_calls', 0)}",
        f"- **Average Tool Calls per Task:** {resources.get('avg_tool_calls_per_task', 0):.1f}",
        "",
    ]

    # Performance by domain
    if by_domain:
        lines.extend([
            "## Performance by Domain",
            "",
            "| Domain | Tasks | Avg Score | Success Rate |",
            "|--------|-------|-----------|--------------|"
        ])

        for domain, stats in sorted(by_domain.items()):
            lines.append(
                f"| {domain} | {stats['count']} | "
                f"{stats['avg_score']:.2f} | {stats['success_rate']:.1f}% |"
            )

        lines.append("")

    # Performance by difficulty
    if by_difficulty:
        lines.extend([
            "## Performance by Difficulty",
            "",
            "| Difficulty | Tasks | Avg Score | Success Rate |",
            "|------------|-------|-----------|--------------|"
        ])

        # Sort by difficulty level
        difficulty_order = {"easy": 1, "medium": 2, "hard": 3}
        sorted_difficulties = sorted(
            by_difficulty.items(),
            key=lambda x: difficulty_order.get(x[0], 99)
        )

        for difficulty, stats in sorted_difficulties:
            lines.append(
                f"| {difficulty} | {stats['count']} | "
                f"{stats['avg_score']:.2f} | {stats['success_rate']:.1f}% |"
            )

        lines.append("")

    # Individual task results
    lines.extend([
        "## Individual Task Results",
        "",
        "| Task ID | Domain | Score | Success | Time | Tokens |",
        "|---------|--------|-------|---------|------|--------|"
    ])

    for result in individual_results:
        task_id = result.get("task_id", "unknown")
        domain = result.get("domain", "unknown")
        score = result.get("overall_score", 0)
        success = "✓" if result.get("overall_success", False) else "✗"
        time_s = result.get("time_seconds", 0)
        tokens = result.get("tokens_used", 0)

        lines.append(
            f"| {task_id} | {domain} | {score:.1f} | {success} | "
            f"{time_s:.1f}s | {tokens:,} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## Detailed Feedback",
        ""
    ])

    # Add detailed feedback for each task
    for result in individual_results:
        task_id = result.get("task_id", "unknown")
        feedback = result.get("judge_feedback", "No feedback")
        score = result.get("overall_score", 0)
        success_icon = "✓" if result.get("overall_success", False) else "✗"

        lines.extend([
            f"### {task_id} {success_icon}",
            "",
            f"**Score:** {score:.1f}/100",
            "",
            f"**Feedback:** {feedback}",
            ""
        ])

        # Add error if present
        if result.get("agent_error"):
            lines.extend([
                f"**Error:** {result['agent_error']}",
                ""
            ])

    lines.extend([
        "---",
        "",
        f"*Report generated on {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}*"
    ])

    return "\n".join(lines)


def save_results(
    run_id: str,
    agent_name: str,
    individual_results: List[Dict[str, Any]],
    aggregated_metrics: Dict[str, Any],
    config: Dict[str, Any]
) -> Dict[str, Path]:
    """Save evaluation results to disk.

    Args:
        run_id: Unique run identifier
        agent_name: Name of the agent
        individual_results: List of individual task results
        aggregated_metrics: Aggregated metrics
        config: Configuration used for evaluation

    Returns:
        Dictionary mapping output type to file path
    """
    results_dir = Path(config.get("eval", {}).get("results_dir", "results"))
    run_dir = results_dir / run_id

    # Create directories
    run_dir.mkdir(parents=True, exist_ok=True)

    saved_files = {}

    # Save individual results as JSON
    results_file = run_dir / "results.json"
    with open(results_file, "w") as f:
        json.dump({
            "run_id": run_id,
            "agent": agent_name,
            "timestamp": datetime.now().isoformat(),
            "results": individual_results
        }, f, indent=2)
    saved_files["results_json"] = results_file

    # Save aggregated metrics as JSON
    metrics_file = run_dir / "metrics.json"
    with open(metrics_file, "w") as f:
        json.dump({
            "run_id": run_id,
            "agent": agent_name,
            "timestamp": datetime.now().isoformat(),
            "aggregated_metrics": aggregated_metrics
        }, f, indent=2)
    saved_files["metrics_json"] = metrics_file

    # Generate and save markdown report
    report_content = generate_report(
        aggregated_metrics,
        individual_results,
        agent_name,
        run_id
    )
    report_file = run_dir / "report.md"
    with open(report_file, "w") as f:
        f.write(report_content)
    saved_files["report_md"] = report_file

    return saved_files


def save_agent_output(
    run_id: str,
    task_id: str,
    agent_result: Dict[str, Any],
    config: Dict[str, Any]
) -> Path:
    """Save agent output for a specific task.

    Args:
        run_id: Unique run identifier
        task_id: Task identifier
        agent_result: Agent result dictionary
        config: Configuration

    Returns:
        Path to saved output file
    """
    outputs_dir = Path(config.get("eval", {}).get("output_dir", "outputs"))
    task_dir = outputs_dir / run_id / task_id

    # Create directory
    task_dir.mkdir(parents=True, exist_ok=True)

    # Save agent output
    output_file = task_dir / "agent_output.txt"
    with open(output_file, "w") as f:
        f.write(str(agent_result.get("output", "")))

    # Save full agent result as JSON
    result_file = task_dir / "agent_result.json"
    with open(result_file, "w") as f:
        json.dump({
            "task_id": task_id,
            "timestamp": agent_result.get("timestamp", datetime.now().isoformat()),
            "success": agent_result.get("success", False),
            "output": agent_result.get("output", ""),
            "metrics": agent_result.get("metrics", {}),
            "error": agent_result.get("error", None)
        }, f, indent=2)

    return output_file
