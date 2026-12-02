import logging
import sys
import uuid
from pathlib import Path
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(PROJECT_ROOT / "zomato_team.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

from src.agents import ROLE_CARDS
from src.team import STATE_OWNERSHIP_CONTRACT, build_team_graph


def print_design_summary() -> None:
    """Display the Role Cards and Shared-State Contract for Zomato Ops."""
    print("=== 1. ZOMATO WORKFORCE ROLE CARDS ===")
    for role, card in ROLE_CARDS.items():
        print(f"\n[{role.upper()}]")
        print("  Purpose :", card["purpose"])
        print("  Tools   :", card["permitted_tools"] or "None (writing only)")
        print("  Writes  :", ", ".join(card["writes"]))
        print("  Approval:", card["requires_owner_approval"])
        print("  Never   :", "; ".join(card["must_not"]))

    print("\n=== 2. SHARED-STATE CONTRACT ===")
    for key, spec in STATE_OWNERSHIP_CONTRACT.items():
        print(f"  {key:<24} | writer: {spec['writer']:<20} | readers: {spec['readers']}")


def run_scenario(title: str, request: str, approve: bool = True, reason: str = "Approved") -> None:
    """Execute one full scenario through the Zomato Supervisor workforce graph."""
    print(f"\n{'=' * 60}\nSCENARIO: {title}\n{'=' * 60}")
    print("Request (DEMO DATA):", request)

    graph = build_team_graph()
    tid = f"zomato-demo-{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": tid}, "recursion_limit": 15}

    try:
        result = graph.invoke(
            {
                "customer_request": request,
                "conversation_id": tid,
                "completed_steps": [],
                "step_count": 0,
                "max_steps": 8,
            },
            config,
        )
        while "__interrupt__" in result:
            payload = result["__interrupt__"][0].value
            print("\n[RESTAURANT PARTNER / MANAGER APPROVAL INTERRUPT]")
            print("  Action :", payload.get("action_type"))
            print("  Summary:", payload.get("summary"))
            print("  Sources:", payload.get("retrieved_sources"))
            print(f"  Decision -> approved={approve}, reason='{reason}'")
            result = graph.invoke(
                Command(resume={"approved": approve, "reason": reason}),
                config,
            )

        print("\nCompleted Steps :", " -> ".join(result.get("completed_steps", [])))
        print("Retrieved Sources:", result.get("retrieved_sources", []))
        if result.get("marketing_draft"):
            print("Promo/Menu Draft :", result["marketing_draft"])
        if result.get("operations_task"):
            print("Dispatch/Refund Task:", result["operations_task"])
        print("Final Response  :\n", result.get("final_response", ""))
    except GraphRecursionError:
        print("Safe stop: Recursion limit reached.")


if __name__ == "__main__":
    print_design_summary()

    # Scenario A: Simple food/policy enquiry -> Customer Support answers from DEMO menu/RAG, no approval needed
    run_scenario(
        title="1. Customer Food Enquiry (Customer Support only -> FINISH)",
        request="[DEMO] Hi, I am Ananya. I want to order a spicy Hyderabadi Chicken Biryani in Madhapur under ₹350. How long does delivery usually take?",
    )

    # Scenario B: Bulk/Catering order + promo banner draft + restaurant partner approval -> Dispatch Operations
    run_scenario(
        title="2. Bulk Order + Promo Draft -> Partner Approval (YES) -> Dispatch Operations",
        request=(
            "[DEMO] Hi, I am Vikram. I want to place a bulk party order for 15 Paneer Tikka Combos from DEMO-REST-101 in Madhapur "
            "for Sunday at 8 PM, and prepare a short weekend combo promo blurb."
        ),
        approve=True,
        reason="Kitchen capacity confirmed by Restaurant Partner",
    )

    # Scenario C: Restaurant Partner rejects late-night custom order -> Decline (Operations blocked)
    run_scenario(
        title="3. Custom Order Rejected by Partner (NO) -> Decline",
        request="[DEMO] Hi, I am Neha. Confirm a custom Jain thali order from DEMO-REST-105 tonight at 11:45 PM.",
        approve=False,
        reason="Kitchen closes at 11 PM; ask Neha to order before 10:30 PM",
    )

    # Scenario D: Restaurant Partner asks Marketing for a Zomato push-notification/campaign -> Approval before publishing
    run_scenario(
        title="4. Partner Marketing Request -> Promo Draft -> Partner Approval",
        request="Partner: Write a short Zomato push-notification copy offering 20% off on DEMO-REST-101 in Madhapur.",
        approve=True,
        reason="Approved for Zomato Gold campaign",
    )