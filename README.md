# Multi-Agent Portfolio Analyst

A **LangGraph** multi-agent system that reads an investment portfolio, researches the market, and
automatically writes a structured investment report. It was built for Mini Project 3, *Implementing
multi-agent systems using LangGraph*.

The LLM is **Google Gemini**, web research uses **Tavily**, and live prices come from **Yahoo Finance**.

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/architecture-dark.svg">
  <img alt="Animated architecture: command line, team supervisor, three worker agents, their tools and Google Gemini" src="docs/diagrams/architecture-light.svg" width="100%">
</picture>

Animated with Archify from the code; sources are in [docs/diagrams/source](docs/diagrams/source).

Same structure as text:

```mermaid
flowchart TD
    U([User query]) --> S{team_supervisor}
    S -->|next| R[read_portfolio_agent]
    S -->|next| W[search_agent]
    S -->|next| D[doc_writer_agent]
    R -->|report back| S
    W -->|report back| S
    D -->|report back| S
    S -->|FINISH| E([End])
    R -.tools.-> T1[(analyze_portfolio / read_portfolio<br/>JSON + yfinance)]
    W -.tools.-> T2[(Tavily search)]
    D -.tools.-> T3[(write_report → reports/*.md)]
```

| Agent | Role | Tools |
|---|---|---|
| `team_supervisor` | Reads the query and the conversation, then routes to the next worker or `FINISH` (structured output with a reason) | – |
| `read_portfolio_agent` | Loads the portfolio JSON and computes value, returns, weights, sector allocation and concentration risks | `analyze_portfolio`, `read_portfolio` |
| `search_agent` | Researches the market landscape, sectors and holdings, with cited sources | `TavilySearch` |
| `doc_writer_agent` | Writes and saves the report with the required outline | `write_report` |

## One request, step by step

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/sequence-dark.svg">
  <img alt="Animated sequence of a full report request: supervisor, reader, searcher, writer" src="docs/diagrams/sequence-light.svg" width="100%">
</picture>

```mermaid
sequenceDiagram
    actor U as You
    participant S as team_supervisor
    participant R as read_portfolio_agent
    participant W as search_agent
    participant D as doc_writer_agent
    U->>S: request a full report
    S->>R: next
    R-->>S: figures (live prices from Yahoo Finance)
    S->>W: next
    W-->>S: findings with sources (Tavily)
    S->>D: next
    D-->>S: summary (report saved to reports/)
    S-->>U: FINISH
```

### How the agents communicate and decide
- **Shared state** (`TeamState`): the message history plus a `next` routing field and a step counter.
- **Hub-and-spoke coordination**: every worker hands its result back to the supervisor as a message
  tagged with its name, so the supervisor always sees the full picture before deciding.
- **Decisions**: the supervisor is an LLM router that uses structured output and only calls the
  workers the query needs. A market question calls only `search_agent`; a report runs
  portfolio → search → writer. A max-step guard prevents infinite loops.
- **Grounded numbers**: all financial figures are computed by deterministic, unit-tested Python
  (`services/`), never by the LLM.
- **Output validation**: `write_report` refuses a report that is missing any required section, so
  the writer has to fix it.

Report outline: Introduction on market landscape · Portfolio Overview · Investment Strategy ·
Performance Analysis · Recommendations · Conclusion · References.

## Project structure
```
src/portfolio_agents/
├── config.py          # settings from .env
├── llm.py             # Gemini factory (single provider switch point)
├── schemas.py         # Pydantic models: Holding, Portfolio, metrics
├── state.py           # LangGraph shared state
├── services/          # pure logic: portfolio metrics, market data
├── tools/             # LangChain tools used by agents
├── agents/            # supervisor + worker factories
├── prompts/           # system prompts (Markdown)
├── graph.py           # StateGraph wiring
└── cli.py             # command-line interface
data/                  # sample portfolio
tests/                 # offline unit tests
reports/               # generated reports (git-ignored)
```

## Setup
```bash
git clone https://github.com/ismvviil/Multi-agent-systems.git
cd Multi-agent-systems
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"
copy .env.example .env          # then add GOOGLE_API_KEY and TAVILY_API_KEY
```
- Gemini key: https://aistudio.google.com/apikey
- Tavily key (free tier): https://app.tavily.com

## Usage
```bash
# Full report (default query uses data/sample_portfolio.json)
portfolio-agents

# Custom requests: the supervisor only calls the agents each one needs
portfolio-agents "Analyze data/sample_portfolio.json and write a full investment report"
portfolio-agents "Summarize the holdings and risks in data/sample_portfolio.json"
portfolio-agents "What is the latest news on the semiconductor sector?"

# Export the graph diagram
portfolio-agents --graph docs/graph.md
```
Reports are saved to `reports/`. See an example in [docs/sample_report.md](docs/sample_report.md).

### Portfolio format
```json
[
  {"symbol": "AAPL", "sector": "Technology", "quantity": 13,
   "purchase_price": 1202.57, "total_invested": 15633.41, "purchase_date": "2022-03-12"}
]
```

## Evaluation

- **Routing:** the supervisor chose the right agents in 8 of 8 test requests (small test, run once).
- **Reports:** 4 generated reports had all 7 sections, and their returns, weights and totals matched a recalculation.

Method and limits: [docs/evaluation.md](docs/evaluation.md).

## Development
```bash
pytest              # offline tests (LLM and network are faked)
ruff check . && ruff format .
pre-commit install
```
Workflow: feature branches, Conventional Commits and `--no-ff` merges into `main`. See [CLAUDE.md](CLAUDE.md).

> Disclaimer: this is an educational project, not financial advice.

## Second domain: education study assistant
The same supervisor design applied to personalized learning (section 2 of the project brief).

```bash
python -m portfolio_agents.study
python -m portfolio_agents.study "What are my weak subjects in data/sample_student.json?"
```

- **Roles:** `student_reader` reads grades, `resource_finder` searches the web with Tavily,
  `plan_writer` writes `reports/study_plan.md`.
- **Communication:** shared message state; each worker reports back to `study_supervisor`.
- **Decisions:** the supervisor picks only the workers the request needs; the average and weak
  subjects are computed in Python, not guessed by the model.
- **Benefit of several agents:** each has one job and its own tools, so it is easy to test, debug
  and extend (for example, adding a quiz agent).
