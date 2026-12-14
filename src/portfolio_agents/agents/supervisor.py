"""team_supervisor: an LLM router that picks the next worker (or FINISH)."""

from __future__ import annotations

import logging
from typing import Any, Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field, create_model

from portfolio_agents.agents import load_prompt
from portfolio_agents.state import TeamState

logger = logging.getLogger(__name__)

FINISH = "FINISH"


class Route(BaseModel):
    """Routing decision of the supervisor."""

    next: Literal["read_portfolio_agent", "search_agent", "doc_writer_agent", "FINISH"] = Field(
        description="The worker to act next, or FINISH when the request is satisfied."
    )
    reason: str = Field(description="One-sentence justification of the decision.")


def make_route(workers: tuple[str, ...]) -> type[Route]:
    """A `Route` whose choices are another team's workers."""
    return create_model("TeamRoute", __base__=Route, next=(Literal[(*workers, FINISH)], ...))


def make_supervisor(
    llm: BaseChatModel,
    max_steps: int = 12,
    prompt_name: str = "supervisor",
    route: type[Route] = Route,
):
    router = llm.with_structured_output(route)
    system = SystemMessage(content=load_prompt(prompt_name))

    def team_supervisor(state: TeamState) -> dict[str, Any]:
        steps = state.get("steps", 0) + 1
        if steps > max_steps:
            logger.warning("Max supervisor steps (%d) reached, finishing.", max_steps)
            return {"next": FINISH, "steps": steps}
        ran = [m.name for m in state["messages"] if m.name]
        status = HumanMessage(
            content=f"Workers that have run so far: {', '.join(ran) or 'none'}. Who acts next?"
        )
        decision: Route = router.invoke([system, *state["messages"], status])
        logger.info("supervisor -> %s (%s)", decision.next, decision.reason)
        return {"next": decision.next, "steps": steps}

    return team_supervisor
