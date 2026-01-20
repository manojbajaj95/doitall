# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This repository contains an evaluation framework for assessing AI agent performance on everyday tasks that non-technical users commonly perform. The framework spans multiple domains:

- **Consumer tasks**: General everyday activities
- **Marketing**: Content creation, campaigns, social media
- **Content writing**: Ghost writing, blog posts, articles
- **Research & reporting**: Information gathering and synthesis
- **Analytics**: CSV processing, chart generation, data insights
- **Presentations**: Automated slide deck creation

## Architecture

The project follows an **eval-agent-judge** pattern:

1. **Eval sets**: Task definitions with inputs and expected outputs across different domains
2. **Agent**: AI-powered task executor that attempts to solve tasks from the eval sets
3. **LLM Judge**: Automated evaluation system that scores agent performance
4. **Scoring**: Aggregated metrics to measure overall agent capability

## Development Environment

**Python version**: 3.13

**Package manager**: This project uses [uv](https://github.com/astral-sh/uv) for fast, reliable Python package management.

**Setup**:
```bash
uv sync                    # Install dependencies and sync environment
uv run python <script>     # Run Python scripts
uv add <package>           # Add new dependencies
```

**Note**: All Python commands should be run via `uv run` to use the project's virtual environment.

## Current State

This is a newly initialized repository. The core framework components (eval sets, agent implementation, judge system, and scoring) are yet to be implemented.
