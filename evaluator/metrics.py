"""Metrics calculation and aggregation utilities."""

from typing import Dict, Any, List
from statistics import mean, median, stdev


def calculate_metrics(
    agent_result: Dict[str, Any],
    evaluation: Dict[str, Any],
    task: Dict[str, Any]
) -> Dict[str, Any]:
    """Calculate comprehensive metrics for a single task evaluation.

    Args:
        agent_result: Result from agent execution
        evaluation: Evaluation from judge
        task: Original task definition

    Returns:
        Complete metrics dictionary
    """
    # Combine agent metrics and evaluation scores
    metrics = {
        # Task info
        "task_id": task.get("id", "unknown"),
        "domain": task.get("domain", "unknown"),
        "difficulty": task.get("difficulty", "unknown"),

        # Agent execution metrics
        "tokens_used": agent_result["metrics"].get("tokens_used", 0),
        "input_tokens": agent_result["metrics"].get("input_tokens", 0),
        "output_tokens": agent_result["metrics"].get("output_tokens", 0),
        "time_seconds": agent_result["metrics"].get("time_seconds", 0),
        "tool_calls": agent_result["metrics"].get("tool_calls", 0),
        "tool_sequence": agent_result["metrics"].get("tool_sequence", []),
        "agent_iterations": agent_result["metrics"].get("agent_iterations", 0),
        "cost_usd": agent_result["metrics"].get("cost_usd", 0),

        # Evaluation scores
        "scores": evaluation.get("scores", {}),
        "overall_score": evaluation.get("scores", {}).get("overall", 0),

        # Success indicators
        "agent_success": agent_result.get("success", False),
        "evaluation_success": evaluation.get("success", False),
        "overall_success": (
            agent_result.get("success", False) and
            evaluation.get("success", False)
        ),

        # Feedback
        "judge_feedback": evaluation.get("summary_feedback", ""),
        "agent_error": agent_result.get("error", None),
    }

    return metrics


def aggregate_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate metrics across multiple task evaluations.

    Args:
        results: List of individual task metrics

    Returns:
        Aggregated metrics dictionary
    """
    if not results:
        return {}

    # Extract scores
    overall_scores = [r.get("overall_score", 0) for r in results]
    correctness_scores = [r.get("scores", {}).get("correctness", 0) for r in results]
    completeness_scores = [r.get("scores", {}).get("completeness", 0) for r in results]
    quality_scores = [r.get("scores", {}).get("quality", 0) for r in results]
    creativity_scores = [r.get("scores", {}).get("creativity", 0) for r in results]

    # Calculate success rates
    total_tasks = len(results)
    successful_tasks = sum(1 for r in results if r.get("overall_success", False))
    agent_successful = sum(1 for r in results if r.get("agent_success", False))
    eval_successful = sum(1 for r in results if r.get("evaluation_success", False))

    # Calculate resource usage
    total_tokens = sum(r.get("tokens_used", 0) for r in results)
    total_time = sum(r.get("time_seconds", 0) for r in results)
    total_cost = sum(r.get("cost_usd", 0) for r in results)
    total_tool_calls = sum(r.get("tool_calls", 0) for r in results)

    # Aggregate by domain
    domains = {}
    for r in results:
        domain = r.get("domain", "unknown")
        if domain not in domains:
            domains[domain] = {
                "count": 0,
                "scores": [],
                "success_count": 0
            }
        domains[domain]["count"] += 1
        domains[domain]["scores"].append(r.get("overall_score", 0))
        if r.get("overall_success", False):
            domains[domain]["success_count"] += 1

    # Calculate domain statistics
    domain_stats = {}
    for domain, data in domains.items():
        domain_stats[domain] = {
            "count": data["count"],
            "avg_score": round(mean(data["scores"]), 2) if data["scores"] else 0,
            "success_rate": round(data["success_count"] / data["count"] * 100, 1) if data["count"] > 0 else 0
        }

    # Aggregate by difficulty
    difficulties = {}
    for r in results:
        difficulty = r.get("difficulty", "unknown")
        if difficulty not in difficulties:
            difficulties[difficulty] = {
                "count": 0,
                "scores": [],
                "success_count": 0
            }
        difficulties[difficulty]["count"] += 1
        difficulties[difficulty]["scores"].append(r.get("overall_score", 0))
        if r.get("overall_success", False):
            difficulties[difficulty]["success_count"] += 1

    # Calculate difficulty statistics
    difficulty_stats = {}
    for difficulty, data in difficulties.items():
        difficulty_stats[difficulty] = {
            "count": data["count"],
            "avg_score": round(mean(data["scores"]), 2) if data["scores"] else 0,
            "success_rate": round(data["success_count"] / data["count"] * 100, 1) if data["count"] > 0 else 0
        }

    return {
        "summary": {
            "total_tasks": total_tasks,
            "successful_tasks": successful_tasks,
            "success_rate": round(successful_tasks / total_tasks * 100, 1) if total_tasks > 0 else 0,
            "agent_completion_rate": round(agent_successful / total_tasks * 100, 1) if total_tasks > 0 else 0,
        },

        "scores": {
            "overall": {
                "mean": round(mean(overall_scores), 2) if overall_scores else 0,
                "median": round(median(overall_scores), 2) if overall_scores else 0,
                "std_dev": round(stdev(overall_scores), 2) if len(overall_scores) > 1 else 0,
                "min": round(min(overall_scores), 2) if overall_scores else 0,
                "max": round(max(overall_scores), 2) if overall_scores else 0,
            },
            "correctness": {
                "mean": round(mean(correctness_scores), 2) if correctness_scores else 0,
            },
            "completeness": {
                "mean": round(mean(completeness_scores), 2) if completeness_scores else 0,
            },
            "quality": {
                "mean": round(mean(quality_scores), 2) if quality_scores else 0,
            },
            "creativity": {
                "mean": round(mean(creativity_scores), 2) if creativity_scores else 0,
            }
        },

        "resources": {
            "total_tokens": total_tokens,
            "avg_tokens_per_task": round(total_tokens / total_tasks, 0) if total_tasks > 0 else 0,
            "total_time_seconds": round(total_time, 2),
            "avg_time_per_task": round(total_time / total_tasks, 2) if total_tasks > 0 else 0,
            "total_cost_usd": round(total_cost, 2),
            "avg_cost_per_task": round(total_cost / total_tasks, 4) if total_tasks > 0 else 0,
            "total_tool_calls": total_tool_calls,
            "avg_tool_calls_per_task": round(total_tool_calls / total_tasks, 1) if total_tasks > 0 else 0,
        },

        "by_domain": domain_stats,
        "by_difficulty": difficulty_stats,
    }


def format_metrics_summary(aggregated: Dict[str, Any]) -> str:
    """Format aggregated metrics as a human-readable summary.

    Args:
        aggregated: Aggregated metrics dictionary

    Returns:
        Formatted summary string
    """
    summary = aggregated.get("summary", {})
    scores = aggregated.get("scores", {}).get("overall", {})
    resources = aggregated.get("resources", {})

    lines = [
        "=" * 60,
        "EVALUATION SUMMARY",
        "=" * 60,
        "",
        f"Total Tasks: {summary.get('total_tasks', 0)}",
        f"Successful: {summary.get('successful_tasks', 0)} ({summary.get('success_rate', 0)}%)",
        "",
        "SCORES:",
        f"  Average: {scores.get('mean', 0):.2f}",
        f"  Median: {scores.get('median', 0):.2f}",
        f"  Range: {scores.get('min', 0):.2f} - {scores.get('max', 0):.2f}",
        f"  Std Dev: {scores.get('std_dev', 0):.2f}",
        "",
        "RESOURCES:",
        f"  Total Tokens: {resources.get('total_tokens', 0):,}",
        f"  Total Time: {resources.get('total_time_seconds', 0):.2f}s",
        f"  Total Cost: ${resources.get('total_cost_usd', 0):.2f}",
        f"  Avg Cost per Task: ${resources.get('avg_cost_per_task', 0):.4f}",
        "",
        "=" * 60,
    ]

    return "\n".join(lines)
