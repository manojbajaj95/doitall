#!/usr/bin/env python3
"""
Analyze and compare results from multiple evaluation runs.

Usage:
    uv run python scripts/analyze_results.py <run_id1> <run_id2> ...
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any


def load_run_results(run_id: str, results_dir: str = "results") -> Dict[str, Any]:
    """Load results for a specific run.

    Args:
        run_id: Run identifier
        results_dir: Results directory path

    Returns:
        Dictionary with results and metrics
    """
    run_dir = Path(results_dir) / run_id

    # Load metrics
    metrics_file = run_dir / "metrics.json"
    if not metrics_file.exists():
        raise FileNotFoundError(f"Metrics file not found: {metrics_file}")

    with open(metrics_file, "r") as f:
        return json.load(f)


def compare_runs(runs_data: List[Dict[str, Any]]) -> str:
    """Compare multiple evaluation runs.

    Args:
        runs_data: List of run data dictionaries

    Returns:
        Formatted comparison report
    """
    lines = [
        "=" * 80,
        "EVALUATION COMPARISON",
        "=" * 80,
        ""
    ]

    # Extract run information
    run_info = []
    for run_data in runs_data:
        run_id = run_data.get("run_id", "unknown")
        agent = run_data.get("agent", "unknown")
        metrics = run_data.get("aggregated_metrics", {})

        summary = metrics.get("summary", {})
        scores = metrics.get("scores", {}).get("overall", {})
        resources = metrics.get("resources", {})

        run_info.append({
            "run_id": run_id,
            "agent": agent,
            "success_rate": summary.get("success_rate", 0),
            "avg_score": scores.get("mean", 0),
            "total_cost": resources.get("total_cost_usd", 0),
            "total_time": resources.get("total_time_seconds", 0),
            "avg_tokens": resources.get("avg_tokens_per_task", 0)
        })

    # Create comparison table
    lines.append("## Overview")
    lines.append("")
    lines.append(
        f"| Run ID | Agent | Success Rate | Avg Score | Total Cost | Total Time |"
    )
    lines.append(
        f"|--------|-------|--------------|-----------|------------|------------|"
    )

    for info in run_info:
        lines.append(
            f"| {info['run_id'][:12]}... | {info['agent'][:15]} | "
            f"{info['success_rate']:.1f}% | {info['avg_score']:.2f} | "
            f"${info['total_cost']:.2f} | {info['total_time']:.1f}s |"
        )

    lines.append("")
    lines.append("## Detailed Metrics")
    lines.append("")

    for info in run_info:
        lines.append(f"### {info['agent']} ({info['run_id'][:12]}...)")
        lines.append(f"- Success Rate: {info['success_rate']:.1f}%")
        lines.append(f"- Average Score: {info['avg_score']:.2f}/100")
        lines.append(f"- Total Cost: ${info['total_cost']:.2f}")
        lines.append(f"- Total Time: {info['total_time']:.1f}s")
        lines.append(f"- Avg Tokens per Task: {info['avg_tokens']:.0f}")
        lines.append("")

    # Identify best performing
    if run_info:
        best_score = max(run_info, key=lambda x: x['avg_score'])
        best_success = max(run_info, key=lambda x: x['success_rate'])
        best_cost = min(run_info, key=lambda x: x['total_cost'])

        lines.append("## Best Performers")
        lines.append("")
        lines.append(f"- **Highest Average Score:** {best_score['agent']} ({best_score['avg_score']:.2f})")
        lines.append(f"- **Highest Success Rate:** {best_success['agent']} ({best_success['success_rate']:.1f}%)")
        lines.append(f"- **Lowest Cost:** {best_cost['agent']} (${best_cost['total_cost']:.2f})")

    lines.append("")
    lines.append("=" * 80)

    return "\n".join(lines)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Compare results from multiple evaluation runs"
    )

    parser.add_argument(
        "run_ids",
        nargs="+",
        help="Run IDs to compare"
    )

    parser.add_argument(
        "--results-dir",
        type=str,
        default="results",
        help="Results directory (default: results)"
    )

    parser.add_argument(
        "--output",
        type=str,
        help="Save comparison to file (optional)"
    )

    args = parser.parse_args()

    # Load all runs
    runs_data = []
    for run_id in args.run_ids:
        try:
            run_data = load_run_results(run_id, args.results_dir)
            runs_data.append(run_data)
            print(f"✓ Loaded run: {run_id}")
        except Exception as e:
            print(f"✗ Failed to load run {run_id}: {e}")

    if not runs_data:
        print("Error: No valid runs loaded")
        sys.exit(1)

    # Generate comparison
    comparison = compare_runs(runs_data)

    # Print comparison
    print("\n")
    print(comparison)

    # Save to file if requested
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(comparison)
        print(f"\n✓ Comparison saved to: {output_path}")


if __name__ == "__main__":
    main()
