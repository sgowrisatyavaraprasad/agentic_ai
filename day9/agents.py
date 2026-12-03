import logging
import os
from typing import Literal, Optional

from langchain.agents import create_agent
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from tools import MENU, get_price, is_open, llm, save_order, search_faq, send_email

log = logging.getLogger("team")


class Order(BaseModel):
    name: str = Field(description="Customer's first name")
    item: Literal["paneer butter masala", "chicken biryani", "margherita pizza"] = Field(
        description="Zomato menu item"
    )
    qty: int = Field(description="Quantity ordered", ge=1)
    slot: str = Field(description="Preferred delivery/pickup time or slot as stated by customer")
    veg_only: bool = Field(description="True if customer requested strict veg / veg-only handling")


class OrderCheck(BaseModel):
    complete: bool = Field(
        description="True only if name, item, qty, slot, and veg_only preference are clear"
    )
    order: Optional[Order] = Field(default=None, description="Populate only when complete is true")


SALES_PROMPT = """You are Customer Support & Order Desk for a Zomato Partner Kitchen.
Use get_price, is_open, and search_faq; never guess prices, hours, or policies.
When a customer wants to place an order, check that you have:
1) customer name, 2) menu item, 3) quantity, 4) delivery/pickup time slot, and 5) veg-only preference.
Ask politely for any missing detail. Once complete, share the item subtotal and note that the
restaurant owner/manager will confirm the order. Keep replies under 65 words."""

sales_agent = create_agent(
    model=llm,
    tools=[get_price, is_open, search_faq],
    system_prompt=SALES_PROMPT,
)
checker = llm.with_structured_output(OrderCheck)


def sales(state: dict) -> dict:
    result = sales_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    update = {
        "reply": result["messages"][-1].content,
        "done": state.get("done", []) + ["sales"],
    }
    check = checker.invoke(state["message"])
    if check.complete and check.order:
        o = check.order.model_dump()
        o["total"] = MENU[o["item"]] * o["qty"]
        update["order"] = o
    log.info("sales: order=%s", update.get("order"))
    return update


def marketing(state: dict) -> dict:
    post = llm.invoke(
        [
            (
                "system",
                "You write short, appetizing Zomato & Instagram promo captions for a restaurant partner. "
                "Keep it under 40 words. Never invent prices, discounts, or offers not given by the owner.",
            ),
            ("human", state["message"]),
        ]
    ).content
    log.info("marketing: draft promo written")
    return {
        "post": post,
        "reply": "Draft Zomato/social promo for your review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }


def owner_approval(state: dict) -> dict:
    decision = interrupt({"question": "Approve this Zomato order for kitchen prep?", "order": state["order"]})
    approved = str(decision).strip().lower() in ("yes", "y", "approve", "approved")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}


def operations(state: dict) -> dict:
    o = state["order"]
    save_order(o)
    veg_tag = " · Veg-Only" if o["veg_only"] else ""
    invoice = (
        f"ZOMATO KITCHEN TICKET\n"
        f"Customer: {o['name']} · {o['qty']} x {o['item']}{veg_tag}\n"
        f"Slot: {o['slot']}\n"
        f"Subtotal: Rs {o['total']}"
    )
    owner_email = os.environ.get("OWNER_EMAIL")
    if owner_email:
        send_email(owner_email, f"Zomato Order Confirmed: {o['name']} · Rs {o['total']}", invoice)
    log.info("operations: saved and ticketed Rs %s", o["total"])
    return {
        "invoice": invoice,
        "reply": f"Order confirmed for {o['name']}!\n{invoice}",
        "done": state.get("done", []) + ["operations"],
    }


def decline(state: dict) -> dict:
    log.info("decline: owner declined order")
    return {
        "reply": "Sorry, we can't accept this order right now due to kitchen capacity. Our team will update you shortly."
    }