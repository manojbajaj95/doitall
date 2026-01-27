# GA-Bench Roadmap

This document outlines the development roadmap for GA-Bench (Generalist Agent Benchmark).

## Vision

GA-Bench aims to become the **definitive benchmark for evaluating AI agents as generalists** - testing their ability to handle diverse, real-world tasks across multiple domains with rich, interactive environments.

## Current Status (v0.1.0)

✅ **Implemented**:
- 7 MCP servers (files, docs, sheets, email, calendar, chat, pdfs)
- Rubric-based evaluation system
- 3 agent implementations (anthropic-sdk, deepagents, langchain-prebuilt)
- World infrastructure with fake data generation
- Comprehensive documentation

📊 **Coverage**:
- 7 domains (marketing, analytics, research, content_writing, sales, growth, presentations)
- 1 task with new schema (marketing_001 as prototype)
- ~20 tasks in old schema format

## Milestones

### Q1 2026: Foundation & Architecture (v0.2.0)

**Goals**: Establish production-ready architecture with proper MCP client-server pattern and expand task coverage

#### Priority 1: Proper MCP Client-Server Architecture

**CRITICAL**: Migrate from in-process tool calls to proper MCP client-server pattern for all agents.

- [ ] **MCP Server Infrastructure**
  - [ ] Add HTTP/SSE transport layer to all 7 MCP servers
  - [ ] Implement proper FastMCP server startup scripts
  - [ ] Add server lifecycle management (start, stop, restart, health checks)
  - [ ] Create `world/server_runner.py` for managing all servers
  - [ ] Add connection pooling and retry logic
  - [ ] Implement proper error handling and logging
  - [ ] Add rate limiting and throttling

- [ ] **Agent Migration to MCP Client Pattern**
  - [ ] **LangChain agents** (deepagents, langchain-prebuilt):
    - [ ] Integrate `langchain-mcp-adapters` package
    - [ ] Use `MultiServerMCPClient` for server connections
    - [ ] Configure transport as `streamable_http`
    - [ ] Update tool loading to use `await client.get_tools()`
    - [ ] Test with both stateless and stateful sessions

  - [ ] **Anthropic SDK agent**:
    - [ ] Use Anthropic SDK built-in MCP support
    - [ ] Configure MCP server connections via SDK
    - [ ] Update tool execution to use client-server calls
    - [ ] Add proper error handling for server unavailability

  - [ ] **All agents**:
    - [ ] Remove direct FastMCP imports from agents
    - [ ] Use only client-side MCP adapters
    - [ ] Ensure proper server connection management
    - [ ] Add fallback behavior for server failures

- [ ] **Configuration & Deployment**
  - [ ] Add MCP server configuration to `config.yaml`:
    ```yaml
    world:
      mcp_servers:
        files:
          url: "http://localhost:8001/mcp"
          transport: "streamable_http"
        docs:
          url: "http://localhost:8002/mcp"
          transport: "streamable_http"
        # ... etc
    ```
  - [ ] Create Docker Compose setup for all servers
  - [ ] Add Kubernetes deployment configs (optional)
  - [ ] Create development vs. production configs

- [ ] **Testing & Validation**
  - [ ] Test server startup/shutdown
  - [ ] Test agent-server communication
  - [ ] Test connection resilience (server restart, network issues)
  - [ ] Performance testing (latency, throughput)
  - [ ] Load testing with multiple concurrent agents

#### Priority 2: Task Schema Migration

- [ ] **Refactor All Tasks to New Schema** (After MCP migration)
  - [x] Marketing (1/3 tasks - prototype)
  - [ ] Marketing (remaining 2 tasks)
  - [ ] Analytics (3 tasks)
  - [ ] Research (3 tasks)
  - [ ] Content Writing (3 tasks)
  - [ ] Sales (3 tasks)
  - [ ] Growth (3 tasks)
  - [ ] Presentations (3 tasks)

- [ ] **Enhanced Evaluation**
  - [ ] Implement all validation types (count, pattern, semantic, metric, structure)
  - [ ] Add confidence scores to rubric evaluation
  - [ ] Create evaluation dashboard/viewer
  - [ ] Add inter-rater reliability metrics

- [ ] **Testing & CI/CD**
  - [ ] Unit tests for all components (80%+ coverage)
  - [ ] Integration tests for end-to-end evaluation
  - [ ] GitHub Actions CI/CD pipeline
  - [ ] Pre-commit hooks for code quality

### Q2 2026: Expansion & Diversity (v0.3.0)

**Goals**: Significantly expand task diversity and domain coverage

#### New Domains:
- [ ] **Customer Support** (5 tasks)
  - Ticket triage and resolution
  - FAQ generation
  - Support escalation workflows

- [ ] **Engineering** (5 tasks)
  - Code review and documentation
  - Bug report analysis
  - Technical specification writing

- [ ] **Operations** (5 tasks)
  - Project planning and tracking
  - Resource allocation
  - Incident management

- [ ] **Finance** (5 tasks)
  - Budget analysis and forecasting
  - Expense categorization
  - Financial reporting

- [ ] **Human Resources** (5 tasks)
  - Job description creation
  - Interview scheduling
  - Performance review preparation

#### Enhanced World:
- [ ] **Stateful Sessions**
  - Maintain state across multiple task sequences
  - Support for multi-turn interactions
  - Session history and context preservation

- [ ] **Richer MCP Servers**
  - Attachments support in Email server
  - Recurring events in Calendar server
  - Formulas and charts in Sheets server
  - Threading in Chat server
  - OCR capabilities in PDFs server

- [ ] **New MCP Servers**
  - Code repository server (Git operations)
  - Project management server (tasks, sprints)
  - Database server (SQL queries)
  - API server (REST/GraphQL calls)

### Q3 2026: Intelligence & Interaction (v0.4.0)

**Goals**: Add advanced evaluation capabilities and multi-modal support

#### Multi-Modal Support:
- [ ] **Visual Understanding**
  - Image analysis tasks
  - Chart and graph interpretation
  - UI/UX mockup understanding
  - Screenshot-based tasks

- [ ] **Visual Generation**
  - Chart/graph creation from data
  - Simple diagram generation
  - Presentation slide layouts

- [ ] **Audio Processing** (if applicable)
  - Transcription tasks
  - Audio file analysis

#### Advanced Evaluation:
- [ ] **Comparative Evaluation**
  - Head-to-head agent comparisons
  - Statistical significance testing
  - Performance profiling by task type

- [ ] **Human-in-the-Loop**
  - Manual review interface
  - Human feedback integration
  - Gold standard dataset curation

- [ ] **Adversarial Testing**
  - Automated adversarial task generation
  - Robustness testing
  - Edge case identification

- [ ] **Agent Skill Profiling**
  - Automatic skill assessment
  - Weakness identification
  - Personalized task recommendations

### Q4 2026: Scale & Production (v1.0.0)

**Goals**: Production-ready benchmark with public leaderboard

#### Infrastructure:
- [ ] **Public Leaderboard**
  - Automated evaluation runs
  - Historical performance tracking
  - Community submissions
  - Anonymous benchmarking options

- [ ] **API & SDK**
  - REST API for programmatic access
  - Python SDK for easy integration
  - CI/CD integration examples
  - Webhooks for result notifications

- [ ] **Performance Optimization**
  - Parallel evaluation execution
  - Caching layer for MCP responses
  - Distributed evaluation support
  - Cost optimization features

- [ ] **Enterprise Features**
  - Private benchmarks
  - Custom domains and tasks
  - Team collaboration features
  - Advanced analytics and reporting

#### Ecosystem:
- [ ] **Community Contributions**
  - Task contribution portal
  - Agent submission guidelines
  - Community-vetted evaluations
  - Bounty program for high-quality tasks

- [ ] **Integrations**
  - LangSmith integration
  - Weights & Biases integration
  - MLflow integration
  - Custom integration SDK

## Architecture Principles

### MCP Client-Server Pattern

**Core Principle**: All agents MUST use proper MCP client-server communication pattern, not direct in-process calls.

#### Why Client-Server Pattern?

1. **Scalability**: Servers can be deployed independently and scaled horizontally
2. **Multi-tenancy**: Multiple agents can share the same server instances
3. **Isolation**: Server failures don't crash agents
4. **Flexibility**: Servers can be in different languages/environments
5. **Production-ready**: Proper separation of concerns for deployment
6. **Testing**: Easier to mock and test server interactions
7. **Monitoring**: Better observability and debugging

#### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Evaluation Runner                        │
│                    (scripts/run_eval.py)                     │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                         Agents                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Anthropic SDK│  │  DeepAgents  │  │  LangChain   │     │
│  │   (w/ MCP)   │  │  (w/ MCP)    │  │   (w/ MCP)   │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP/SSE
                              │ (MCP Protocol)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    MCP Client Adapters                       │
│         (langchain-mcp-adapters / Anthropic SDK)            │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP/SSE
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      MCP Servers (FastMCP)                   │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐   │
│  │ Files  │ │  Docs  │ │ Sheets │ │ Email  │ │Calendar│   │
│  │ :8001  │ │ :8002  │ │ :8003  │ │ :8004  │ │ :8005  │   │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘   │
│  ┌────────┐ ┌────────┐                                      │
│  │  Chat  │ │  PDFs  │                                      │
│  │ :8006  │ │ :8007  │                                      │
│  └────────┘ └────────┘                                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    World Data Storage                        │
│            (In-memory + Persistent Storage)                  │
└─────────────────────────────────────────────────────────────┘
```

#### Implementation Example

**Bad (Current PoC)**:
```python
# Direct in-process call - NOT production ready
from world.mcp_servers import docs_server
tool = docs_server.mcp.get_tool("create_document")
result = tool.fn(title="Doc", content="Content")
```

**Good (Production)**:
```python
# Proper client-server pattern
from langchain_mcp_adapters.client import MultiServerMCPClient

client = MultiServerMCPClient({
    "docs": {
        "transport": "streamable_http",
        "url": "http://localhost:8002/mcp"
    }
})

tools = await client.get_tools()
agent = create_agent(llm, tools)
result = agent.invoke({"input": "Create a document..."})
```

#### Migration Checklist for Contributors

When adding new agents or modifying existing ones:

- [ ] ✅ Agent uses MCP client adapter (langchain-mcp-adapters or Anthropic SDK)
- [ ] ✅ Agent connects to servers via HTTP/SSE, not direct imports
- [ ] ✅ Agent handles server connection errors gracefully
- [ ] ✅ Agent configuration includes server URLs from config.yaml
- [ ] ✅ Agent tests include server mocking/stubbing
- [ ] ❌ Agent does NOT import from `world.mcp_servers` directly
- [ ] ❌ Agent does NOT call `tool.fn()` or `mcp.get_tool()` directly
- [ ] ❌ Agent does NOT use in-process FastMCP instances

## Long-term Vision (2027+)

### Dynamic & Adaptive Benchmarking
- **Self-Evolving Tasks**: Tasks that adapt based on agent performance
- **Meta-Learning**: Learn from evaluation patterns to create better tasks
- **Automated Task Generation**: LLM-generated evaluation tasks

### Real-World Integration
- **Live Environment Testing**: Test agents in actual application environments
- **Production Monitoring**: Monitor deployed agents using benchmark tasks
- **Continuous Evaluation**: Ongoing assessment of production agents

### Multi-Agent Systems
- **Collaborative Tasks**: Tasks requiring multiple agents
- **Agent Communication**: Evaluate inter-agent communication
- **Hierarchical Agents**: Test agent delegation and management

### Specialized Tracks
- **Domain-Specific Benchmarks**: Deep evaluation in specific industries
- **Compliance & Safety**: Evaluate agent safety and compliance
- **Efficiency Track**: Focus on cost, latency, and resource usage

## Research Directions

### Evaluation Science
- Better rubric design methodologies
- Automated rubric generation
- Cross-benchmark comparisons
- Evaluation metric standardization

### Agent Capabilities
- Reasoning and planning assessment
- Memory and learning evaluation
- Tool use sophistication metrics
- Error recovery and adaptability

### World Simulation
- More realistic application environments
- User behavior simulation
- Network effects and concurrency
- Edge cases and failure modes

## Community Priorities

We welcome community input on priorities! Areas where we'd love contributions:

**High Priority**:
1. Additional domains (healthcare, legal, education)
2. More diverse task types
3. Multi-lingual tasks
4. Accessibility and inclusion tasks

**Medium Priority**:
1. Alternative evaluation approaches
2. Novel agent architectures
3. Cost-optimized agents
4. Specialized MCP servers

**Research**:
1. Novel benchmark methodologies
2. Agent capability taxonomies
3. Evaluation reliability studies
4. Cross-benchmark correlations

## How to Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

**Quick ways to contribute**:
- Add new tasks to existing domains
- Implement new agent architectures
- Improve MCP server realism
- Enhance evaluation rubrics
- Write documentation and tutorials
- Report bugs and suggest features

## Versioning Strategy

We follow [Semantic Versioning](https://semver.org/):

- **Major (x.0.0)**: Breaking changes to task schema or API
- **Minor (0.x.0)**: New features (domains, tasks, agents) - backwards compatible
- **Patch (0.0.x)**: Bug fixes and minor improvements

## Release Schedule

- **Minor releases**: Quarterly (Q1, Q2, Q3, Q4)
- **Patch releases**: As needed for critical bugs
- **Major releases**: Annually or when breaking changes accumulate

## Feedback & Discussion

We'd love your input on this roadmap!

- **GitHub Issues**: [github.com/your-org/ga-bench/issues](https://github.com/your-org/ga-bench/issues)
- **GitHub Discussions**: [github.com/your-org/ga-bench/discussions](https://github.com/your-org/ga-bench/discussions)
- **Discord**: Join our community
- **Email**: roadmap@ga-bench.dev

## Progress Tracking

Track our progress:
- [GitHub Project Board](https://github.com/your-org/ga-bench/projects)
- [Milestones](https://github.com/your-org/ga-bench/milestones)
- Monthly progress updates in [CHANGELOG.md](CHANGELOG.md)

---

**Last Updated**: January 27, 2026

This roadmap is a living document and will be updated based on community feedback and project evolution.

🚀 **Let's build the future of agent evaluation together!**
