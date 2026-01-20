# DoItAll - Agent Design Evaluation Framework

An evaluation framework for testing and comparing different AI agent designs on everyday tasks across multiple domains. Built to help researchers and developers evaluate agent architectures, prompting strategies, and decision-making approaches.

## Overview

DoItAll follows an **eval-agent-judge** pattern:

1. **Eval Sets**: Task definitions with inputs and expected outputs across different domains
2. **Agents**: AI-powered task executors (multiple implementations to compare)
3. **LLM Judge**: Automated evaluation system that scores agent performance using Claude
4. **Metrics**: Comprehensive tracking of tokens, time, cost, and quality

## Features

- 📋 **21 pre-built evaluation tasks** across 7 domains (marketing, analytics, research, content writing, sales, growth, presentations)
- 🤖 **Extensible agent framework** - easily add new agent implementations
- ⚖️ **LLM-based judging** - fair, consistent evaluation using Claude
- 📊 **Comprehensive metrics** - track tokens, time, cost, tool calls, and quality scores
- 📈 **Detailed reports** - JSON and Markdown reports with performance breakdowns
- 🔧 **Mock tools via MCP** - test agent decision-making without real tool implementations

## Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd doitall

# Install dependencies using uv
uv sync
```

### 2. Set up API key

```bash
# Set your Anthropic API key
export ANTHROPIC_API_KEY="your-api-key-here"
```

### 3. Run your first evaluation

```bash
# Run a single task
uv run python scripts/run_eval.py --agent langchain-prebuilt --task marketing_001

# Run all tasks in a domain
uv run python scripts/run_eval.py --agent langchain-prebuilt --domain marketing

# Run all 21 tasks
uv run python scripts/run_eval.py --agent langchain-prebuilt --all
```

### 4. View results

Results are saved in `results/<run_id>/`:
- `report.md` - Human-readable evaluation report
- `metrics.json` - Detailed metrics data
- `results.json` - Individual task results

Agent outputs are saved in `outputs/<run_id>/<task_id>/`

## Project Structure

```
doitall/
├── datasets/              # Evaluation task definitions
│   ├── marketing/
│   │   ├── tasks.json
│   │   └── data/
│   ├── analytics/
│   ├── research/
│   ├── content_writing/
│   ├── sales/
│   ├── growth/
│   └── presentations/
├── agents/                # Agent implementations
│   ├── base.py           # Base agent interface
│   └── langchain-prebuilt/  # LangChain ReAct agent
├── evaluator/             # LLM judge system
│   ├── judge.py          # Main evaluation logic
│   ├── prompts.py        # Judge prompts
│   ├── metrics.py        # Metrics calculation
│   └── reports.py        # Report generation
├── scripts/               # Evaluation runners
│   ├── run_eval.py       # Main evaluation script
│   └── analyze_results.py # Compare multiple runs
├── outputs/               # Agent outputs (created on first run)
├── results/               # Evaluation results (created on first run)
├── config.yaml           # Global configuration
├── pyproject.toml        # Python dependencies
└── README.md             # This file
```

## Datasets

The framework includes 21 evaluation tasks across 7 domains:

### Domains

1. **Marketing** (3 tasks)
   - Social media campaigns
   - Email newsletters
   - Competitive analysis

2. **Analytics** (3 tasks)
   - Sales data analysis
   - Customer segmentation
   - Website traffic reporting

3. **Research** (3 tasks)
   - Market research synthesis
   - Comparative analysis
   - Trend analysis

4. **Content Writing** (3 tasks)
   - Blog posts
   - Product descriptions
   - Technical summaries

5. **Sales** (3 tasks)
   - Cold email sequences
   - Pitch decks
   - Discovery call scripts

6. **Growth** (3 tasks)
   - A/B test proposals
   - Funnel analysis
   - Growth roadmaps

7. **Presentations** (3 tasks)
   - Business review decks
   - Investor pitches
   - Training workshops

Each task includes:
- Task description and requirements
- Input data files
- Expected output format
- Scoring rubric (correctness, completeness, quality, creativity)
- Difficulty level (easy, medium, hard)

## Agents

The framework includes three agent implementations for comparison:

### 1. LangChain ReAct (`langchain-prebuilt`)

Standard LangChain ReAct agent with Claude Sonnet 4.5.

**Features:**
- Simple Thought → Action → Observation loop
- Loads MCP custom tools from `tools/mcp.json`
- Built-in file operations
- Full metrics tracking (tokens, time, cost)
- Easy to understand and modify

**Best for:** Quick start, standard tasks, learning agent patterns

**Usage:**
```bash
uv run python scripts/run_eval.py --agent langchain-prebuilt --all
```

See `agents/langchain-prebuilt/README.md` for details.

### 2. DeepAgents (`deepagents`)

Advanced LangChain agent with enhanced reasoning from https://github.com/langchain-ai/deepagents.

**Features:**
- Multi-step planning and reasoning
- Self-reflection and correction
- Enhanced error recovery
- Sophisticated tool chaining
- Uses `create_deep_agent` with custom system prompts

**Best for:** Complex tasks, multi-step reasoning, ambiguous requirements

**Installation:**
```bash
pip install git+https://github.com/langchain-ai/deepagents.git
```

**Usage:**
```bash
uv run python scripts/run_eval.py --agent deepagents --all
```

See `agents/deepagents/README.md` for details.

### 3. Anthropic SDK (`anthropic-sdk`)

Direct Anthropic API usage without LangChain framework.

**Features:**
- Complete control over agentic loop
- Precise token tracking from API
- No framework overhead
- Native Claude tool calling
- Transparent message flow

**Best for:** Full control, precise metrics, custom agent logic

**Usage:**
```bash
uv run python scripts/run_eval.py --agent anthropic-sdk --all
```

See `agents/anthropic_sdk/README.md` for details.

### Agent Comparison

| Feature | LangChain ReAct | DeepAgents | Anthropic SDK |
|---------|----------------|------------|---------------|
| **Setup** | Simple | Requires git install | Simple |
| **Reasoning** | Basic ReAct | Advanced planning | Manual loop |
| **Metrics** | Via callbacks | Limited | Precise (API) |
| **Control** | Moderate | Moderate | Complete |
| **Best For** | Standard tasks | Complex reasoning | Custom logic |
| **Learning Curve** | Low | Medium | Low |

### Adding New Agents

To add a new agent implementation:

1. Create a new directory in `agents/` (e.g., `agents/my-agent/`)
2. Implement a class that inherits from `BaseAgent`:

```python
from agents.base import BaseAgent, AgentResult

class MyAgent(BaseAgent):
    def execute_task(self, task: dict) -> AgentResult:
        # Your implementation here
        pass
```

3. Add agent to `config.yaml`:
```yaml
agents:
  enabled:
    - langchain-prebuilt
    - my-agent

  my-agent:
    model: "claude-sonnet-4-5"
    temperature: 0.7
```

4. Update `scripts/run_eval.py` to load your agent

See `agents/base.py` for the full interface.

## Evaluation System

### LLM Judge

The framework uses Claude Sonnet 4.5 as an impartial judge to evaluate agent outputs.

**Evaluation Criteria:**
- **Correctness** (default: 30%) - Factual accuracy
- **Completeness** (default: 25%) - All requirements addressed
- **Quality** (default: 30%) - Structure, clarity, professionalism
- **Creativity** (default: 15%) - Insight and originality

**Output:**
- Individual criterion scores (0-100)
- Overall weighted score
- Detailed feedback
- Success determination (pass/fail)

### Metrics Tracked

For each task execution:

```json
{
  "tokens_used": 15234,
  "input_tokens": 8000,
  "output_tokens": 7234,
  "time_seconds": 12.5,
  "tool_calls": 7,
  "tool_sequence": ["search_web", "write_file", ...],
  "agent_iterations": 4,
  "cost_usd": 0.042,
  "overall_score": 75.3,
  "success": true
}
```

## Configuration

Edit `config.yaml` to customize:

```yaml
# LLM settings
llm:
  provider: "anthropic"
  model: "claude-sonnet-4-5"
  temperature: 0.7

# Agent settings
agents:
  enabled:
    - langchain-prebuilt

  langchain-prebuilt:
    max_iterations: 15
    verbose: true

# Judge settings
judge:
  model: "claude-sonnet-4-5"
  temperature: 0.3
  max_retries: 3

# Evaluation settings
eval:
  output_dir: "outputs"
  results_dir: "results"
  save_intermediate: true
```

## Usage Examples

### Run specific tasks

```bash
# Single task
uv run python scripts/run_eval.py --agent langchain-prebuilt --task marketing_001

# All tasks in a domain
uv run python scripts/run_eval.py --agent langchain-prebuilt --domain marketing

# All tasks across all domains
uv run python scripts/run_eval.py --agent langchain-prebuilt --all
```

### Compare multiple agents

```bash
# Run evaluations with different agents
uv run python scripts/run_eval.py --agent langchain-prebuilt --all
uv run python scripts/run_eval.py --agent my-custom-agent --all

# Compare results
uv run python scripts/analyze_results.py 20260120_143022 20260120_150315
```

### Custom run ID

```bash
uv run python scripts/run_eval.py --agent langchain-prebuilt --all --run-id my-experiment-1
```

## Tools (MCP Integration)

The framework uses MCP (Model Context Protocol) to provide custom tools to agents. Tool definitions are centralized in `tools/mcp.json`.

### Tool Types

**Built-in Operations** (handled by agents directly):
- File read/write operations
- Text processing
- Native Claude capabilities

**MCP Custom Tools** (defined in `tools/mcp.json`):
- `search_web`: Web search (mock)
- `send_email`: Email sending (mock)
- `create_chart`: Data visualization (mock)
- `analyze_data`: Data analysis (mock)
- `create_presentation`: Slide deck creation (mock)
- `generate_image`: Image generation (mock)
- `translate_text`: Text translation (mock)
- `schedule_meeting`: Meeting scheduling (mock)

### Current Implementation

All MCP tools currently use **mock implementations** (they return simulated results). This allows testing agent decision-making without requiring real tool integrations.

See `tools/loader.py` for mock implementations.

### Implementing Real Tools

To implement real MCP tools using fastMCP:

1. Create FastMCP server in `tools/mcp_server.py`:
```python
from fastmcp import FastMCP

mcp = FastMCP("DoItAll Tools")

@mcp.tool()
def search_web(query: str) -> str:
    # Real web search implementation
    ...
```

2. Tools are automatically loaded from `tools/mcp.json` by all agents

3. Agents call tools via the common MCP interface

See `tools/README.md` for detailed implementation guide.

## Adding New Domains

To add a new domain:

1. Create directory structure:
```bash
mkdir -p datasets/my_domain/data
```

2. Create `datasets/my_domain/tasks.json`:
```json
{
  "domain": "my_domain",
  "tasks": [
    {
      "id": "my_domain_001",
      "domain": "my_domain",
      "title": "Task title",
      "description": "Task description",
      "difficulty": "medium",
      "input_files": ["data/input.txt"],
      "requirements": [...],
      "expected_output": {...},
      "scoring_rubric": {...}
    }
  ]
}
```

3. Add sample data files to `datasets/my_domain/data/`

4. Update `config.yaml`:
```yaml
datasets:
  domains:
    - marketing
    - analytics
    - my_domain  # Add your domain
```

## Results and Reports

### Output Structure

```
results/<run_id>/
├── report.md          # Markdown report
├── metrics.json       # Aggregated metrics
└── results.json       # Individual task results

outputs/<run_id>/<task_id>/
├── agent_output.txt   # Agent's output
└── agent_result.json  # Full result with metrics
```

### Report Contents

- Executive summary (success rate, average score)
- Score breakdowns by criterion
- Resource usage (tokens, time, cost)
- Performance by domain and difficulty
- Individual task results with detailed feedback

## Development

### Running Tests

```bash
# TODO: Add test suite
uv run pytest
```

### Code Structure

- `agents/base.py` - Base agent interface
- `evaluator/` - Evaluation system
  - `judge.py` - LLM judge
  - `prompts.py` - Evaluation prompts
  - `metrics.py` - Metrics calculation
  - `reports.py` - Report generation
- `scripts/run_eval.py` - Main runner

## Troubleshooting

### "ANTHROPIC_API_KEY environment variable not set"

Set your API key:
```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Or add to `.env` file (requires python-dotenv).

### "Agent failed with error"

Check:
1. API key is valid
2. Agent has access to required tools
3. Task input files exist
4. Configuration is correct

### Evaluation parsing errors

The judge may occasionally return unparseable responses. The framework includes fallback handling. Check:
1. Judge model configuration
2. Prompt templates in `evaluator/prompts.py`

## Roadmap

- [ ] Add more agent implementations (custom ReAct, Plan-Execute, Reflection)
- [ ] Implement real MCP tool integrations
- [ ] Add streaming support for agent execution
- [ ] Create web UI for viewing results
- [ ] Add more domains and tasks
- [ ] Support for multi-agent systems
- [ ] Benchmark suite for comparing frameworks

## Contributing

Contributions welcome! Areas of interest:
- New agent implementations
- Additional evaluation tasks and domains
- Improved evaluation metrics
- Tool implementations via MCP
- Documentation improvements

## License

[Add your license here]

## Citation

If you use this framework in your research, please cite:

```bibtex
[Add citation if applicable]
```

## Contact

[Add contact information]
