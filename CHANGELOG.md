# Changelog

All notable changes to GA-Bench will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial release of GA-Bench (Generalist Agent Benchmark)
- 7 MCP servers built with FastMCP (files, docs, sheets, email, calendar, chat, pdfs)
- Rubric-based evaluation system with multiple validation types
- World infrastructure for simulated application environment
- New task schema with task_id, input_prompt, expected_response, rubric, world_context
- Support for anthropic-sdk and deepagents agents
- World initialization script for automatic data population
- Fake data generation using Faker library
- Clean output structure organized by run_id
- Comprehensive documentation including:
  - Main README with architecture overview
  - CONTRIBUTING.md for contributors
  - LICENSE (MIT)
  - agents/CREATING_AGENTS.md guide for custom agents
  - CHANGELOG.md (this file)

### Changed
- Refactored evaluation framework to separate Dataset (tasks + world) from Evaluator Harness
- Updated agents to load tools from MCP servers (not custom implementations)
- Modified task schema from old format to rubric-based format
- Reorganized output structure: outputs/{run_id}/ and results/{run_id}/
- Updated config.yaml to include world configuration section

### Fixed
- Task loading to support both old and new task schema formats
- World initialization to properly call MCP server tools via FastMCP API
- Agent tool loading to use get_tools() and get_tool() methods
- Evaluation parsing to handle both old and new scoring formats

### Documentation
- Added architecture explanation for MCP servers
- Documented current PoC implementation vs. production architecture
- Included references to langchain-mcp-adapters and Anthropic SDK MCP helpers
- Added guide for creating custom agents
- Documented all 7 MCP servers and their functions
- Added contribution guidelines

## [0.1.0] - 2026-01-27

### Added
- Initial proof of concept implementation
- Basic evaluation framework with eval-agent-judge pattern
- 21 pre-built tasks across 7 domains
- LangChain ReAct agent
- Anthropic SDK agent
- DeepAgents integration
- LLM-based judge using Claude Sonnet 4.5
- Metrics tracking (tokens, time, cost, quality)
- Mock tool implementations

---

For detailed commit history, see the [commit log](https://github.com/your-org/ga-bench/commits/main).
