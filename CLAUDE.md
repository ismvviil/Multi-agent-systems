# CLAUDE.md

Guidance for Claude Code (and humans) working in this repository.

## Project
Mini Project 3: a LangGraph multi-agent system that analyses an investment portfolio (JSON) and
writes a structured Markdown report. LLM: Google Gemini (`langchain-google-genai`). Web search: Tavily.

Agents: `team_supervisor` routes to `read_portfolio_agent`, `search_agent` and `doc_writer_agent`;
each worker reports back to the supervisor, which decides the next step or `FINISH`.

## Commands
```bash
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -e ".[dev]"
cp .env.example .env                             # add GOOGLE_API_KEY and TAVILY_API_KEY
portfolio-agents "Analyze data/sample_portfolio.json and write a full report"
pytest                                           # tests run offline (no API keys needed)
ruff check . && ruff format .
```

## Layout
- `src/portfolio_agents/config.py`: settings (pydantic-settings, `.env`)
- `src/portfolio_agents/llm.py`: LLM factory; the only place that knows about Gemini
- `src/portfolio_agents/schemas.py`: Pydantic domain models (Holding, Portfolio)
- `src/portfolio_agents/state.py`: LangGraph shared state
- `src/portfolio_agents/tools/`: plain LangChain tools (pure logic, unit-tested)
- `src/portfolio_agents/agents/`: one module per agent (worker factory + supervisor)
- `src/portfolio_agents/prompts/`: system prompts as Markdown files
- `src/portfolio_agents/graph.py`: builds and compiles the StateGraph
- `src/portfolio_agents/cli.py`: command-line entry point
- `data/`: sample portfolios. `reports/`: generated output (git-ignored)

## Conventions
- Python 3.11+, type hints everywhere, ruff line length 100.
- Keep business logic in `tools/` (deterministic, testable); agents only orchestrate.
- Prompts live in `prompts/*.md`, never inline long strings in code.
- Tests must not hit the network: mock the LLM / Tavily / yfinance.
- Never commit `.env` or API keys.

## Git workflow
- `main` is always runnable. Work on branches: `feat/...`, `fix/...`, `docs/...`, `chore/...`, `test/...`.
- Conventional Commits (`feat: add search agent`). Small, focused commits.
- Merge to `main` with `--no-ff` after tests and ruff pass.
