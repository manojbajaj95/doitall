# GA-Bench: Generalist Agent Benchmark

**GA-Bench** is a comprehensive evaluation framework for assessing AI agent performance on everyday tasks across multiple domains. Unlike specialized benchmarks that focus on narrow capabilities, GA-Bench evaluates agents as **generalists** - testing their ability to handle diverse, real-world tasks that non-technical users commonly perform.

## 🎯 Overview

GA-Bench follows an **eval-agent-judge** pattern with a novel twist: the **World** - a simulated environment of applications (docs, email, calendar, spreadsheets, etc.) that agents interact with via **MCP (Model Context Protocol) servers**.

### Key Components

1. **Dataset**: Task definitions with rubric-based evaluation criteria across 7 domains
2. **World**: Simulated application environment exposed via MCP servers
3. **Agents**: AI agents being evaluated (anthropic-sdk, deepagents)
4. **Evaluator**: Rubric-based LLM judge with detailed scoring

### Supported Domains

- 🎨 **Marketing**: Social campaigns, newsletters, competitive analysis
- 📊 **Analytics**: Data analysis, visualization, insights generation
- 🔬 **Research**: Information gathering, synthesis, reporting
- ✍️ **Content Writing**: Articles, blog posts, copywriting
- 💼 **Sales**: Outreach, proposals, pipeline management
- 📈 **Growth**: User acquisition, retention strategies
- 🎤 **Presentations**: Slide deck creation, storytelling

## 🏗️ Architecture

### Dataset Structure

Tasks use a **rubric-based schema** for precise evaluation:

```json
{
  "task_id": "marketing_001",
  "domain": "marketing",
  "input_prompt": "Create a 5-post social media campaign...",
  "expected_response": "A comprehensive campaign with...",
  "rubric": [
    {
      "criterion": "Contains exactly 5 unique posts",
      "weight": 20,
      "validation_type": "count"
    },
    {
      "criterion": "Each post has 3-5 hashtags",
      "weight": 15,
      "validation_type": "pattern"
    },
    {
      "criterion": "Posts emphasize sustainability",
      "weight": 15,
      "validation_type": "semantic"
    }
  ],
  "world_context": {
    "files": [],
    "docs": ["product_info"],
    "apps_needed": ["docs", "files"]
  }
}
```

### World (MCP Servers)

The World provides 7 simulated applications via MCP servers:

| Application | MCP Server | Purpose |
|------------|------------|---------|
| **Files** | `files_server.py` | File management (read, write, search) |
| **Docs** | `docs_server.py` | Document creation and management |
| **Sheets** | `sheets_server.py` | Spreadsheet operations (A1 notation) |
| **Email** | `email_server.py` | Email management (inbox, sent, drafts) |
| **Calendar** | `calendar_server.py` | Event scheduling and management |
| **Chat** | `chat_server.py` | Messaging and conversations |
| **PDFs** | `pdfs_server.py` | PDF document processing |

Each server exposes tools via the Model Context Protocol (MCP), allowing agents to interact with simulated applications.

### Rubric-Based Evaluation

Evaluation uses detailed rubrics with multiple validation types:

- **count**: Verify specific quantities (e.g., "exactly 5 posts")
- **pattern**: Check format/patterns (e.g., "3-5 hashtags per post")
- **semantic**: LLM-based content quality assessment
- **metric**: Numeric thresholds
- **structure**: Format and organization requirements

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/ga-bench.git
cd ga-bench

# Install dependencies (uses uv for fast package management)
uv sync

# Set up environment
export ANTHROPIC_API_KEY=your_api_key_here
```

### Running Evaluations

```bash
# Run a single task
uv run python scripts/run_eval.py --agent anthropic-sdk --task marketing_001

# Run all tasks in a domain
uv run python scripts/run_eval.py --agent anthropic-sdk --domain marketing

# Run all tasks across all domains
uv run python scripts/run_eval.py --agent anthropic-sdk --all

# Specify a custom run ID
uv run python scripts/run_eval.py --agent anthropic-sdk --task marketing_001 --run-id my_test_run
```

### Output Structure

All evaluation outputs are organized by run ID for clean separation:

```
outputs/
└── {run_id}/
    ├── {task_id}/
    │   ├── agent_output.txt
    │   └── agent_result.json
    └── temp/  # Agent working files

results/
└── {run_id}/
    ├── results.json      # Detailed results
    ├── metrics.json      # Aggregate metrics
    └── report.md         # Human-readable report
```

## 🔧 Configuration

Edit `config.yaml` to customize:

```yaml
# LLM Configuration
llm:
  provider: "anthropic"
  model: "claude-sonnet-4-5"
  temperature: 0.7
  max_tokens: 4096

# Agents to evaluate
agents:
  enabled:
    - anthropic-sdk
    - deepagents

# World MCP Servers
world:
  enabled: true
  mcp_servers:
    enabled:
      - files
      - docs
      - sheets
      - email
      - calendar
      - chat
      - pdfs
  data_generation:
    seed: 42
    consistency: true
```

## 📚 MCP Server Architecture

### Current Implementation (Proof of Concept)

The current implementation uses `fastmcp` with in-process tool loading for proof of concept:

```python
from world.mcp_servers import docs_server

# Tools are accessed directly from FastMCP instance
tool = docs_server.mcp.get_tool("create_document")
result = tool.fn(title="My Doc", content="Content")
```

**Limitations**:
- In-process execution (no true client-server separation)
- Not suitable for multi-tenant or distributed deployments
- Limited scalability

### Proper Production Architecture (Recommended)

For production use, MCP servers should run as separate processes and agents connect via official MCP helpers:

#### 1. Install Dependencies

```bash
# For LangChain agents
uv add langchain-mcp-adapters

# FastMCP for building servers
uv add fastmcp
```

#### 2. Start MCP Servers

Each MCP server should run as a separate HTTP service:

```bash
# Start each MCP server on its designated port
uv run python -m world.mcp_servers.docs_server --port 8002 &
uv run python -m world.mcp_servers.sheets_server --port 8003 &
uv run python -m world.mcp_servers.email_server --port 8004 &
# ... etc for other servers
```

#### 3. Connect with LangChain MCP Adapters

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

# Configure MCP servers
client = MultiServerMCPClient({
    "docs": {
        "transport": "streamable_http",
        "url": "http://localhost:8002/mcp"
    },
    "sheets": {
        "transport": "streamable_http",
        "url": "http://localhost:8003/mcp"
    },
    "email": {
        "transport": "streamable_http",
        "url": "http://localhost:8004/mcp"
    }
    # ... other servers
})

# Load tools from all servers
tools = await client.get_tools()

# Use tools with your agent
agent = create_agent(llm, tools)
result = agent.invoke({"input": "Create a document..."})
```

#### 4. Use with Anthropic SDK (Built-in MCP Helper)

The Anthropic SDK has built-in MCP support:

```python
import anthropic

# Connect to MCP server
client = anthropic.Anthropic()

# The SDK can connect to MCP servers directly
# See: https://docs.anthropic.com/en/docs/build-with-claude/tool-use
```

### References

- [LangChain MCP Documentation](https://docs.langchain.com/oss/python/langchain/mcp)
- [langchain-mcp-adapters on GitHub](https://github.com/langchain-ai/langchain-mcp-adapters)
- [Model Context Protocol Spec](https://modelcontextprotocol.io)
- [Anthropic MCP Tools Guide](https://docs.anthropic.com/en/docs/build-with-claude/tool-use)

## 🎯 Adding New Tasks

### 1. Create Task Definition

```json
{
  "task_id": "marketing_004",
  "domain": "marketing",
  "input_prompt": "Your task description...",
  "expected_response": "Expected output description...",
  "rubric": [
    {
      "criterion": "Specific requirement",
      "weight": 25,
      "validation_type": "semantic"
    }
  ],
  "world_context": {
    "docs": ["relevant_doc_id"],
    "apps_needed": ["docs", "email"]
  }
}
```

### 2. Prepare World Data

If your task requires specific documents or data:

```python
# In world/initialize.py
def initialize_your_domain_world():
    """Initialize world data for your domain."""
    # Load data file
    content = load_dataset_file("your_domain", "data.txt")

    # Add to appropriate MCP server
    docs_tool = docs_server.mcp.get_tool("create_document")
    result = docs_tool.fn(
        title="Document Title",
        content=content,
        tags="relevant,tags"
    )
```

### 3. Run Evaluation

```bash
uv run python scripts/run_eval.py --agent anthropic-sdk --task marketing_004
```

## 📊 Evaluation Metrics

Each evaluation provides:

- **Per-Criterion Scores**: Individual rubric criterion scores
- **Total Score**: Weighted sum of all criteria
- **Percentage**: (Total Score / Max Score) × 100
- **Success**: true if percentage ≥ 70%
- **Detailed Feedback**: Justification for each criterion
- **Overall Feedback**: Summary of strengths and weaknesses

### Aggregate Metrics

- **Success Rate**: % of tasks completed successfully
- **Average Score**: Mean score across all tasks
- **Token Usage**: Total input/output tokens
- **Execution Time**: Total time spent
- **Cost**: Estimated API cost (USD)

## 🤖 Available Agents

### Anthropic SDK (`anthropic-sdk`)

Direct Anthropic API usage without LangChain framework.

**Features:**
- Complete control over agentic loop
- Precise token tracking from API
- Native Claude tool calling
- Transparent message flow

**Usage:**
```bash
uv run python scripts/run_eval.py --agent anthropic-sdk --all
```

### DeepAgents (`deepagents`)

Advanced LangChain agent with enhanced reasoning.

**Features:**
- Multi-step planning and reasoning
- Self-reflection and correction
- Enhanced error recovery
- Uses `create_deep_agent`

**Installation:**
```bash
pip install git+https://github.com/langchain-ai/deepagents.git
```

**Usage:**
```bash
uv run python scripts/run_eval.py --agent deepagents --all
```

## 🧪 Testing

```bash
# Run tests
uv run pytest

# Run with coverage
uv run pytest --cov=agents --cov=evaluator --cov=world
```

## 🤝 Contributing

Contributions are welcome! To add new domains, tasks, or agents:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/new-domain`
3. Add your tasks to `datasets/your_domain/tasks.json`
4. Add corresponding data files to `datasets/your_domain/data/`
5. Update world initialization if needed
6. Run evaluations to validate
7. Submit a pull request

## 📝 Project Structure

```
ga-bench/
├── agents/               # Agent implementations
│   ├── anthropic_sdk/   # Direct Anthropic SDK agent
│   ├── deepagents/      # LangChain DeepAgents
│   └── base.py          # Base agent interface
├── datasets/            # Evaluation tasks by domain
│   ├── marketing/
│   ├── analytics/
│   └── ...
├── evaluator/           # LLM judge and metrics
│   ├── judge.py         # Rubric-based evaluation
│   ├── prompts.py       # Evaluation prompts
│   └── metrics.py       # Metrics calculation
├── world/               # MCP servers and world state
│   ├── mcp_servers/     # 7 MCP server implementations
│   ├── data_generators/ # Fake data generation
│   ├── initialize.py    # World data initialization
│   └── config.py        # World configuration
├── scripts/
│   └── run_eval.py      # Main evaluation runner
├── config.yaml          # Framework configuration
└── README.md            # This file
```

## 🗺️ Roadmap

### Short-term
- [ ] Migrate to `langchain-mcp-adapters` for proper client-server architecture
- [ ] Add Anthropic SDK built-in MCP helpers support
- [ ] Implement proper MCP server HTTP endpoints
- [ ] Add more validation types (SQL queries, API calls)
- [ ] Implement caching for MCP tool responses

### Medium-term
- [ ] Expand to 15+ domains
- [ ] Add visual/UI interaction tasks
- [ ] Implement stateful sessions across task sequences
- [ ] Create leaderboard and public benchmark results
- [ ] Add multi-agent collaboration tasks

### Long-term
- [ ] Human-in-the-loop evaluation mode
- [ ] Adversarial task generation
- [ ] Agent skill profiling and recommendations
- [ ] Integration with LangSmith for deployment

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- Built with [FastMCP](https://github.com/jlowin/fastmcp) and [LangChain](https://langchain.com)
- Inspired by the [APEX paper](https://arxiv.org/abs/2501.05669) on agent evaluations
- Model Context Protocol by [Anthropic](https://anthropic.com)
- MCP adapters by [LangChain](https://docs.langchain.com/oss/python/langchain/mcp)

## 📬 Contact

For questions, issues, or contributions:
- Open an issue on GitHub
- Join our Discord community
- Email: bench@ga-bench.dev

---

**GA-Bench**: Evaluating agents as generalists, one task at a time. 🚀

## Sources

- [LangChain MCP Documentation](https://docs.langchain.com/oss/python/langchain/mcp)
- [langchain-mcp-adapters on GitHub](https://github.com/langchain-ai/langchain-mcp-adapters)
- [LangChain MCP Adapters Reference](https://reference.langchain.com/python/langchain_mcp_adapters/)
- [LangChain MCP Adapter Guide by Composio](https://composio.dev/blog/langchain-mcp-adapter-a-step-by-step-guide-to-build-mcp-agents)
