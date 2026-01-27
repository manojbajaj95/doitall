# Contributing to GA-Bench

Thank you for your interest in contributing to GA-Bench! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How to Contribute](#how-to-contribute)
- [Development Setup](#development-setup)
- [Contribution Guidelines](#contribution-guidelines)
- [Testing](#testing)
- [Pull Request Process](#pull-request-process)

## Code of Conduct

We are committed to providing a welcoming and inclusive environment for all contributors. Please be respectful and constructive in all interactions.

### Our Standards

- Be respectful and inclusive
- Welcome newcomers and help them learn
- Focus on what is best for the community
- Show empathy towards other community members

## Getting Started

### Prerequisites

- Python 3.13+
- uv (for package management)
- Anthropic API key
- Git

### Development Setup

1. **Fork and Clone**

```bash
git clone https://github.com/your-username/ga-bench.git
cd ga-bench
```

2. **Install Dependencies**

```bash
uv sync
```

3. **Set up Environment**

```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

4. **Run Tests**

```bash
uv run pytest
```

## How to Contribute

There are many ways to contribute to GA-Bench:

### 1. Adding New Tasks

We welcome new evaluation tasks across all domains!

**Steps**:
1. Create task definition in `datasets/{domain}/tasks.json`
2. Add required data files to `datasets/{domain}/data/`
3. Update world initialization if needed
4. Test your task with existing agents
5. Submit a pull request

**Task Schema**:
```json
{
  "task_id": "domain_00X",
  "domain": "domain_name",
  "input_prompt": "Clear task description for the agent",
  "expected_response": "Description of expected output",
  "rubric": [
    {
      "criterion": "Specific requirement to validate",
      "weight": 20,
      "validation_type": "count|pattern|semantic|metric|structure"
    }
  ],
  "world_context": {
    "files": ["relevant_files"],
    "docs": ["relevant_docs"],
    "apps_needed": ["apps", "required"]
  }
}
```

### 2. Adding New Domains

To add an entirely new domain:

1. Create directory: `datasets/new_domain/`
2. Add `tasks.json` with domain tasks
3. Create `data/` subdirectory with required files
4. Add domain to `config.yaml`:
```yaml
datasets:
  domains:
    - new_domain
```
5. Update world initialization in `world/initialize.py`
6. Document the new domain in README

### 3. Implementing New Agents

We welcome new agent implementations!

See `agents/CREATING_AGENTS.md` for detailed guide.

**Quick Steps**:
1. Create `agents/your_agent/` directory
2. Implement `BaseAgent` interface
3. Load tools from MCP servers
4. Add configuration to `config.yaml`
5. Update `scripts/run_eval.py` to load your agent
6. Document your agent

### 4. Improving MCP Servers

Enhance existing MCP servers or add new ones:

**Areas to improve**:
- Add more realistic fake data generation
- Implement additional tool functions
- Improve error handling
- Add caching mechanisms
- Support for attachments/files in email
- Recurring events in calendar

### 5. Enhancing Evaluation

Improve the evaluation system:

- Add new validation types
- Improve rubric-based scoring
- Add comparative evaluation between agents
- Implement human-in-the-loop evaluation
- Add confidence scores

### 6. Documentation

Documentation improvements are always welcome:

- Fix typos and clarify instructions
- Add examples and tutorials
- Improve API documentation
- Translate documentation
- Add diagrams and visualizations

## Contribution Guidelines

### Code Style

- Follow PEP 8 style guide
- Use type hints where appropriate
- Write clear, descriptive variable names
- Add docstrings to functions and classes
- Keep functions focused and small

### Commit Messages

Use clear, descriptive commit messages:

```
Add new analytics task for customer segmentation

- Create analytics_004 task definition
- Add sample customer data CSV
- Update analytics world initialization
- Add tests for new task
```

Format:
- First line: Brief summary (50 chars max)
- Blank line
- Detailed description with bullet points

### Branch Naming

Use descriptive branch names:

- `feature/add-analytics-tasks` - New features
- `fix/evaluation-parsing` - Bug fixes
- `docs/agent-guide` - Documentation
- `refactor/mcp-servers` - Code refactoring

### Code Review

All contributions require code review:

- Be responsive to feedback
- Make requested changes promptly
- Be open to suggestions
- Explain your reasoning

## Testing

### Running Tests

```bash
# Run all tests
uv run pytest

# Run specific test file
uv run pytest tests/test_agents.py

# Run with coverage
uv run pytest --cov=agents --cov=evaluator --cov=world

# Run specific test
uv run pytest tests/test_agents.py::test_anthropic_agent
```

### Writing Tests

When adding new functionality, include tests:

```python
def test_new_feature():
    """Test description."""
    # Arrange
    input_data = {...}

    # Act
    result = your_function(input_data)

    # Assert
    assert result.success == True
    assert result.output contains "expected"
```

### Test Coverage

Aim for 80%+ test coverage on new code:

- Test happy paths
- Test edge cases
- Test error handling
- Test with different configurations

## Pull Request Process

### Before Submitting

1. **Update Your Branch**

```bash
git checkout main
git pull upstream main
git checkout your-branch
git rebase main
```

2. **Run Tests**

```bash
uv run pytest
```

3. **Run Linting** (if available)

```bash
uv run ruff check .
uv run mypy .
```

4. **Update Documentation**

- Update README if adding features
- Add docstrings to new functions
- Update CHANGELOG.md

### Submitting PR

1. **Push Your Branch**

```bash
git push origin your-branch
```

2. **Create Pull Request**

- Use descriptive title
- Fill out PR template completely
- Link related issues
- Add screenshots/examples if applicable

3. **PR Template**

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Refactoring

## Testing
- [ ] All existing tests pass
- [ ] New tests added
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Documentation updated
- [ ] Tests added/updated
- [ ] CHANGELOG.md updated
```

### Review Process

1. Maintainer will review within 3-5 days
2. Address feedback and update PR
3. Once approved, maintainer will merge
4. Your contribution will be credited!

## Community

### Getting Help

- **Issues**: Open an issue for bugs or questions
- **Discussions**: Use GitHub Discussions for general questions
- **Discord**: Join our Discord community (link in README)

### Recognition

Contributors are recognized in:

- CONTRIBUTORS.md file
- Release notes
- README acknowledgments

## Development Practices

### Adding MCP Server Functions

When adding new MCP server functions:

```python
from fastmcp import FastMCP

mcp = FastMCP("Your Server")

@mcp.tool()
def your_function(param: str) -> str:
    """Clear description of what this function does.

    Args:
        param: Description of parameter

    Returns:
        Description of return value
    """
    # Implementation
    return result
```

### World Data Generation

When generating fake data:

```python
from world.data_generators import (
    fake,
    generate_email_address,
    generate_name
)

# Use consistent seed
fake.seed(42)

# Generate realistic data
name = generate_name()
email = generate_email_address(name)
```

### Error Handling

Provide clear error messages:

```python
try:
    result = risky_operation()
except SpecificError as e:
    logger.error(f"Operation failed: {e}")
    return {
        "success": False,
        "error": f"Clear error message for user: {e}"
    }
```

## Release Process

### Versioning

We use Semantic Versioning (semver):

- MAJOR: Breaking changes
- MINOR: New features (backwards compatible)
- PATCH: Bug fixes

### Changelog

Update CHANGELOG.md with your changes:

```markdown
## [Unreleased]

### Added
- New analytics tasks for customer segmentation (#123)

### Changed
- Improved evaluation prompt clarity (#124)

### Fixed
- Fixed MCP server connection timeout (#125)
```

## Questions?

If you have questions not covered here:

1. Check existing issues and discussions
2. Open a new issue with the `question` label
3. Join our Discord community
4. Email: contribute@ga-bench.dev

## Thank You!

Your contributions make GA-Bench better for everyone. Thank you for taking the time to contribute!

---

Happy coding! 🚀
