"""Offline tests of the orchestration logic (no LLM / network)."""

from langchain_core.messages import HumanMessage

from portfolio_agents import graph as graph_module
from portfolio_agents.agents.supervisor import FINISH, Route, make_supervisor


class ScriptedRouter:
    def __init__(self, decisions):
        self.decisions = list(decisions)
        self.calls = 0

    def invoke(self, _messages):
        self.calls += 1
        return Route(next=self.decisions.pop(0), reason="scripted")


class FakeLLM:
    def __init__(self, decisions):
        self.router = ScriptedRouter(decisions)

    def with_structured_output(self, _schema):
        return self.router


def _stub_worker(name, visited):
    def node(state):
        visited.append(name)
        return {"messages": [HumanMessage(content=f"{name} done", name=name)]}

    return node


def test_graph_runs_workers_in_supervisor_order(monkeypatch):
    visited: list[str] = []
    order = ["read_portfolio_agent", "search_agent", "doc_writer_agent", FINISH]
    fake = FakeLLM(order)
    monkeypatch.setattr(
        graph_module,
        "make_read_portfolio_agent",
        lambda llm: _stub_worker("read_portfolio_agent", visited),
    )
    monkeypatch.setattr(
        graph_module, "make_search_agent", lambda llm, t: _stub_worker("search_agent", visited)
    )
    monkeypatch.setattr(
        graph_module, "make_doc_writer_agent",
        lambda llm: _stub_worker("doc_writer_agent", visited),
    )  # fmt: skip

    g = graph_module.build_graph(llm=fake, search_tool=object())
    out = g.invoke({"messages": [HumanMessage(content="report please")]})

    assert visited == order[:-1]
    assert out["next"] == FINISH
    assert [m.name for m in out["messages"][1:]] == order[:-1]


def test_supervisor_stops_after_max_steps():
    fake = FakeLLM(["search_agent"] * 10)
    supervisor = make_supervisor(fake, max_steps=2)
    assert supervisor({"messages": [], "steps": 2}) == {"next": FINISH, "steps": 3}
    assert fake.router.calls == 0


def test_report_tool_validates_sections(tmp_path, monkeypatch):
    from portfolio_agents.config import get_settings
    from portfolio_agents.tools.report_tools import REQUIRED_SECTIONS, write_report

    monkeypatch.setattr(get_settings(), "reports_dir", tmp_path)
    assert write_report.invoke({"content": "# nothing"}).startswith("ERROR")
    body = "\n".join(f"## {s}\ntext" for s in REQUIRED_SECTIONS)
    msg = write_report.invoke({"content": body, "file_name": "my report.md"})
    assert (tmp_path / "my_report.md").read_text() == body
    assert "Report saved" in msg


def test_supervisor_is_told_which_workers_already_ran():
    seen = []

    class Router:
        def invoke(self, messages):
            seen.extend(messages)
            return Route(next=FINISH, reason="scripted")

    class LLM:
        def with_structured_output(self, _schema):
            return Router()

    history = [HumanMessage(content="found news", name="search_agent")]
    make_supervisor(LLM())({"messages": history})
    assert "run so far: search_agent" in seen[-1].content
