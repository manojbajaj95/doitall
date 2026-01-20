#!/usr/bin/env python3
"""Verify that the DoItAll framework is set up correctly."""

import os
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def check_api_key():
    """Check if ANTHROPIC_API_KEY is set."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY environment variable not set")
        print("   Set it with: export ANTHROPIC_API_KEY='your-key-here'")
        return False
    else:
        print(f"✅ ANTHROPIC_API_KEY is set ({api_key[:8]}...)")
        return True


def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import anthropic
        import langchain
        import yaml
        import pandas
        print("✅ All required dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("   Run: uv sync")
        return False


def check_datasets():
    """Check if dataset files exist."""
    datasets_dir = Path("datasets")
    if not datasets_dir.exists():
        print("❌ datasets/ directory not found")
        return False

    domains = ["marketing", "analytics", "research", "content_writing", "sales", "growth", "presentations"]
    missing = []

    for domain in domains:
        tasks_file = datasets_dir / domain / "tasks.json"
        if not tasks_file.exists():
            missing.append(domain)

    if missing:
        print(f"❌ Missing task files for domains: {', '.join(missing)}")
        return False
    else:
        print(f"✅ All {len(domains)} domain datasets found")
        return True


def check_config():
    """Check if config.yaml exists."""
    config_file = Path("config.yaml")
    if not config_file.exists():
        print("❌ config.yaml not found")
        return False
    else:
        print("✅ config.yaml found")
        return True


def check_agents():
    """Check if agent implementations exist."""
    try:
        from agents.base import BaseAgent
        from agents.langchain_prebuilt.agent import LangChainReActAgent
        print("✅ Agent implementations found")
        return True
    except ImportError as e:
        print(f"❌ Agent import failed: {e}")
        return False


def check_evaluator():
    """Check if evaluator components exist."""
    try:
        from evaluator.judge import Judge
        from evaluator.metrics import calculate_metrics
        from evaluator.reports import generate_report
        print("✅ Evaluator components found")
        return True
    except ImportError as e:
        print(f"❌ Evaluator import failed: {e}")
        return False


def main():
    """Run all verification checks."""
    print("=" * 60)
    print("DoItAll Framework Setup Verification")
    print("=" * 60)
    print()

    checks = [
        ("API Key", check_api_key),
        ("Dependencies", check_dependencies),
        ("Datasets", check_datasets),
        ("Configuration", check_config),
        ("Agents", check_agents),
        ("Evaluator", check_evaluator),
    ]

    results = []
    for name, check_func in checks:
        print(f"\nChecking {name}...")
        result = check_func()
        results.append(result)

    print()
    print("=" * 60)

    if all(results):
        print("✅ All checks passed! The framework is ready to use.")
        print()
        print("Next steps:")
        print("  1. Run a test evaluation:")
        print("     uv run python scripts/run_eval.py --agent langchain-prebuilt --task marketing_001")
        print()
        print("  2. View the results in results/<run_id>/report.md")
        return 0
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
