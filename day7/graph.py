from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from tools import llm, ZOMATO_MENU, save_order


class ZomatoOrder(BaseModel):
    """Structured food order extracted from a Zomato customer message."""

    name: str = Field(description="Customer's first name")
    item: Literal[
        "paneer butter masala",
        "chicken biryani",
        "veg biryani",
        "garlic naan",
        "gulab jamun",
    ] = Field(description="Exact matching Zomato menu item")
    qty: int = Field(description="Quantity ordered", ge=1)
    slot: str = Field(description="Requested delivery time or slot as stated by customer")
    veg_only: bool = Field(description="True if customer specifically requested pure veg / veg-only")


class ZomatoState(TypedDict, total=False):
    message: str
    order: dict
    approved: bool
    reply: str


extractor = llm.with_structured_output(ZomatoOrder)


def sales(state: ZomatoState) -> dict:
    """Sales & Support: parse customer request and compute order total."""
    parsed = extractor.invoke(state["message"])
    if parsed is None:
        raise ValueError("Could not extract a valid Zomato order from message.")
    order_dict = {
        **parsed.model_dump(),
        "total": ZOMATO_MENU[parsed.item] * parsed.qty,
    }
    return {"order": order_dict}


def owner_approval(state: ZomatoState) -> dict:
    """Pause execution and ask the restaurant owner / Zomato partner to approve."""
    decision = interrupt(
        {
            "question": "Approve this Zomato order?",
            "order": state["order"],
        }
    )
    approved = str(decision).strip().lower() in ("yes", "y", "true", "approve")
    return {"approved": approved}


def operations(state: ZomatoState) -> dict:
    """Operations: persist approved order and send confirmation."""
    o = state["order"]
    save_order(o)
    veg_tag = " [Veg-only]" if o["veg_only"] else ""
    return {
        "reply": (
            f"Order confirmed for {o['name']}! "
            f"{o['qty']} x {o['item']}{veg_tag} ({o['slot']}) — Rs {o['total']}."
        )
    }


def decline(state: ZomatoState) -> dict:
    """Polite response when the owner rejects the order."""
    return {
        "reply": (
            "Sorry, we couldn't confirm this Zomato order right now. "
            "Our kitchen partner will follow up shortly."
        )
    }


def after_approval(state: ZomatoState) -> Literal["operations", "decline"]:
    return "operations" if state.get("approved") else "decline"


builder = StateGraph(ZomatoState)
builder.add_node("sales", sales)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "sales")
builder.add_edge("sales", "owner_approval")
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
builder.add_edge("operations", END)
builder.add_edge("decline", END)

graph = builder.compile(checkpointer=InMemorySaver())