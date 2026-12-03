import json
import logging
from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from agents import decline, marketing, operations, owner_approval, sales
from tools import llm

log = logging.getLogger("team")


class TeamState(TypedDict, total=False):
    message: str
    reply: str
    order: dict
    approved: bool
    invoice: str
    post: str
    done: list
    next: str


class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"]
    reason: str = Field(description="One short reason")


SUPERVISOR_PROMPT = """You coordinate the Zomato Restaurant & Delivery Operations team. Choose who acts next.
- marketing: the OWNER asks for a promo caption, offer post, or Zomato listing highlight (messages starting "Owner:").
- sales: a CUSTOMER asks a menu/policy/hours question or wants to place an order.
- operations: a complete order exists (has_order is true) and hasn't been processed yet.
- FINISH: the request has been handled.
Each worker acts at most once per request."""

decider = llm.with_structured_output(Decision)


def supervisor(state: TeamState) -> dict:
    done = state.get("done", [])
    if "approved" in state:
        nxt, why = "FINISH", "order handled"
    elif "marketing" in done:
        nxt, why = "FINISH", "promo drafted"
    elif "sales" in done and not state.get("order"):
        nxt, why = "FINISH", "customer answered"
    else:
        summary = {
            "message": state["message"],
            "done": done,
            "has_order": "order" in state,
        }
        d = decider.invoke([("system", SUPERVISOR_PROMPT), ("human", json.dumps(summary))])
        nxt, why = d.next, d.reason
    log.info("supervisor -> %s (%s)", nxt, why)
    return {"next": nxt}


def route(state: TeamState) -> str:
    return state["next"]


def after_approval(state: TeamState) -> str:
    return "operations" if state["approved"] else "decline"


builder = StateGraph(TeamState)
for name, fn in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("owner_approval", owner_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(name, fn)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "sales": "sales",
        "marketing": "marketing",
        "operations": "owner_approval",  # always requires owner approval first
        "FINISH": END,
    },
)
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
for name in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(name, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())