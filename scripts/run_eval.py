#!/usr/bin/env python3
"""
Main evaluation runner script.

Usage:
    # Run single task
    uv run python scripts/run_eval.py --agent langchain-prebuilt --task marketing_001

    # Run all tasks in a domain
    uv run python scripts/run_eval.py --agent langchain-prebuilt --domain marketing

    # Run all tasks
    uv run python scripts/run_eval.py --agent langchain-prebuilt --all
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import yaml

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.base import BaseAgent, AgentResult
from evaluator.judge import Judge
from evaluator.metrics import calculate_metrics, aggregate_metrics, format_metrics_summary
from evaluator.reports import generate_report, save_results, save_agent_output


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file.

    Args:
        config_path: Path to configuration file

    Returns:
        Configuration dictionary
    """
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def load_tasks(
    domain: Optional[str] = None,
    task_id: Optional[str] = None,
    config: Dict[str, Any] = None
) -> List[Dict[str, Any]]:
    """Load tasks from dataset files.

    Args:
        domain: Specific domain to load (or None for all)
        task_id: Specific task ID to load (or None for all in domain)
        config: Configuration dictionary

    Returns:
        List of task dictionaries
    """
    config = config or {}
    datasets_root = Path(config.get("datasets", {}).get("root_dir", "datasets"))
    domains_list = config.get("datasets", {}).get("domains", [])

    tasks = []

    # Determine which domains to load
    if domain:
        domains_to_load = [domain] if domain in domains_list else []
    else:
        domains_to_load = domains_list

    # Load tasks from each domain
    for domain_name in domains_to_load:
        tasks_file = datasets_root / domain_name / "tasks.json"

        if not tasks_file.exists():
            print(f"Warning: Tasks file not found for domain '{domain_name}': {tasks_file}")
            continue

        with open(tasks_file, "r") as f:
            domain_data = json.load(f)
            domain_tasks = domain_data.get("tasks", [])

            # Filter by task_id if specified (support both old and new schema)
            if task_id:
                domain_tasks = [t for t in domain_tasks if t.get("task_id") == task_id or t.get("id") == task_id]

            tasks.extend(domain_tasks)

    return tasks


def load_agent(agent_name: str, config: Dict[str, Any]) -> BaseAgent:
    """Load and initialize an agent by name.

    Args:
        agent_name: Name of the agent to load
        config: Configuration dictionary

    Returns:
        Initialized agent instance

    Raises:
        ValueError: If agent is not found or not enabled
    """
    # Check if agent is enabled
    enabled_agents = config.get("agents", {}).get("enabled", [])
    if agent_name not in enabled_agents:
        raise ValueError(
            f"Agent '{agent_name}' is not enabled. "
            f"Enabled agents: {enabled_agents}"
        )

    # Get agent-specific config
    agent_config = config.get("agents", {}).get(agent_name, {})

    # Import and instantiate agent
    if agent_name == "langchain-prebuilt":
        from agents.langchain_prebuilt.agent import LangChainReActAgent
        return LangChainReActAgent(config=agent_config)
    elif agent_name == "deepagents":
        from agents.deepagents.agent import DeepAgentsAgent
        return DeepAgentsAgent(config=agent_config)
    elif agent_name == "anthropic-sdk":
        from agents.anthropic_sdk.agent import AnthropicSDKAgent
        return AnthropicSDKAgent(config=agent_config)
    else:
        raise ValueError(f"Unknown agent: {agent_name}")


def run_evaluation(
    agent: BaseAgent,
    tasks: List[Dict[str, Any]],
    config: Dict[str, Any],
    run_id: str
) -> tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Run evaluation on all tasks.

    Args:
        agent: Agent instance
        tasks: List of tasks to evaluate
        config: Configuration dictionary
        run_id: Unique run identifier

    Returns:
        Tuple of (individual_results, aggregated_metrics)
    """
    # Initialize judge
    judge_config = config.get("judge", {})
    judge = Judge(config=judge_config)

    individual_results = []

    print(f"\n{'='*60}")
    print(f"Running evaluation: {run_id}")
    print(f"Agent: {agent.name}")
    print(f"Tasks: {len(tasks)}")
    print(f"{'='*60}\n")

    for i, task in enumerate(tasks, 1):
        task_id = task.get("task_id", task.get("id", "unknown"))
        print(f"[{i}/{len(tasks)}] Executing task: {task_id}")

        # Execute task with agent
        try:
            agent_result = agent.execute_task(task)
            print(f"  ✓ Agent completed (Success: {agent_result.success})")
        except Exception as e:
            print(f"  ✗ Agent failed: {e}")
            agent_result = AgentResult(
                task_id=task_id,
                output="",
                success=False,
                metrics={},
                error=str(e)
            )

        # Save agent output if configured
        if config.get("output", {}).get("save_agent_output", True):
            output_path = save_agent_output(
                run_id,
                task_id,
                agent_result.to_dict(),
                config
            )
            print(f"  Saved output to: {output_path}")

        # Evaluate with judge
        print(f"  Evaluating with judge...")
        try:
            # Try to read actual output file if specified in task
            expected_output = task.get("expected_output", {})
            output_filename = expected_output.get("file_name")

            evaluation_content = agent_result.output

            if output_filename:
                # Try outputs/temp/ first (where agents typically save)
                temp_output_path = Path("outputs/temp") / output_filename
                if temp_output_path.exists():
                    evaluation_content = temp_output_path.read_text()
                else:
                    # Try task-specific output directory
                    task_output_dir = Path("outputs") / run_id / task_id
                    task_output_path = task_output_dir / output_filename
                    if task_output_path.exists():
                        evaluation_content = task_output_path.read_text()

            evaluation = judge.evaluate(
                task,
                evaluation_content,
                quick=False
            )
            # Handle both old and new scoring formats
            if "percentage" in evaluation:
                # New rubric-based format
                overall_score = evaluation.get("percentage", 0)
            else:
                # Old format
                overall_score = evaluation.get("scores", {}).get("overall", 0)
            print(f"  ✓ Evaluation complete (Score: {overall_score:.1f}/100)")
        except Exception as e:
            print(f"  ✗ Evaluation failed: {e}")
            evaluation = {
                "scores": {"overall": 0},
                "summary_feedback": f"Evaluation error: {e}",
                "success": False
            }

        # Calculate metrics
        metrics = calculate_metrics(
            agent_result.to_dict(),
            evaluation,
            task
        )
        individual_results.append(metrics)

        print()

    # Aggregate metrics
    aggregated_metrics = aggregate_metrics(individual_results)

    return individual_results, aggregated_metrics


def main():
    """Main entry point for evaluation runner."""
    parser = argparse.ArgumentParser(
        description="Run agent evaluation on tasks",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        "--agent",
        type=str,
        required=True,
        help="Name of the agent to evaluate (e.g., langchain-prebuilt)"
    )

    parser.add_argument(
        "--task",
        type=str,
        help="Specific task ID to run (e.g., marketing_001)"
    )

    parser.add_argument(
        "--domain",
        type=str,
        help="Specific domain to run (e.g., marketing)"
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all tasks across all domains"
    )

    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)"
    )

    parser.add_argument(
        "--run-id",
        type=str,
        help="Custom run ID (default: auto-generated timestamp)"
    )

    args = parser.parse_args()

    # Validate arguments
    if not any([args.task, args.domain, args.all]):
        parser.error("Must specify one of: --task, --domain, or --all")

    # Load configuration
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)

    # Initialize world data (MCP servers)
    print(f"\n{'='*60}")
    print("INITIALIZING WORLD DATA")
    print(f"{'='*60}\n")
    try:
        from world.initialize import initialize_marketing_world, initialize_analytics_world

        # Initialize worlds based on what tasks we're running
        if args.domain == "marketing" or args.task and args.task.startswith("marketing"):
            initialize_marketing_world()
        elif args.domain == "analytics" or args.task and args.task.startswith("analytics"):
            initialize_analytics_world()
        elif args.all or args.domain is None:
            # Initialize all worlds
            initialize_marketing_world()
            print()
            initialize_analytics_world()

        print(f"\n{'='*60}")
        print("WORLD INITIALIZATION COMPLETE")
        print(f"{'='*60}\n")

    except Exception as e:
        print(f"Warning: World initialization failed: {e}")
        print("Continuing with evaluation...\n")

    # Generate run ID
    run_id = args.run_id or datetime.now().strftime("%Y%m%d_%H%M%S")

    # Load tasks
    try:
        if args.task:
            tasks = load_tasks(task_id=args.task, config=config)
        elif args.domain:
            tasks = load_tasks(domain=args.domain, config=config)
        elif args.all:
            tasks = load_tasks(config=config)
        else:
            tasks = []

        if not tasks:
            print("Error: No tasks found matching criteria")
            sys.exit(1)

    except Exception as e:
        print(f"Error loading tasks: {e}")
        sys.exit(1)

    # Load agent
    try:
        agent = load_agent(args.agent, config)
    except Exception as e:
        print(f"Error loading agent: {e}")
        sys.exit(1)

    # Run evaluation
    try:
        individual_results, aggregated_metrics = run_evaluation(
            agent,
            tasks,
            config,
            run_id
        )
    except Exception as e:
        print(f"Error during evaluation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Save results
    try:
        saved_files = save_results(
            run_id,
            args.agent,
            individual_results,
            aggregated_metrics,
            config
        )

        print(f"\n{'='*60}")
        print("Results saved:")
        for file_type, file_path in saved_files.items():
            print(f"  {file_type}: {file_path}")
        print(f"{'='*60}\n")

    except Exception as e:
        print(f"Error saving results: {e}")
        sys.exit(1)

    # Print summary
    summary_text = format_metrics_summary(aggregated_metrics)
    print(summary_text)

    # Success!
    print(f"\n✓ Evaluation complete!")
    print(f"  Run ID: {run_id}")
    print(f"  Report: {saved_files.get('report_md', 'N/A')}\n")


if __name__ == "__main__":
    main()
