"""Shared LangGraph state passed between the supervisor and the worker agents."""

from __future__ import annotations

from langgraph.graph import MessagesState


class TeamState(MessagesState):
    """Conversation history (`messages`) plus routing information.

    - `next`: the worker chosen by the supervisor, or "FINISH".
    - `steps`: number of supervisor decisions so far (guards against infinite loops).
    """

    next: str
    steps: int
