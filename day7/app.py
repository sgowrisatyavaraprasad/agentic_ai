import uuid
from langgraph.types import Command
from graph import graph


def main() -> None:
    while True:
        msg = input("\nZomato Customer (or 'quit'): ").strip()
        if not msg:
            continue
        if msg.lower() == "quit":
            break

        config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        try:
            result = graph.invoke({"message": msg}, config)
            if "__interrupt__" in result:
                order = result["__interrupt__"][0].value["order"]
                print(
                    f"OWNER APPROVAL NEEDED: {order['name']} · "
                    f"{order['qty']} x {order['item']} · slot={order['slot']} · "
                    f"veg_only={order['veg_only']} · Rs {order['total']}"
                )
                answer = input("Approve order? (yes / no): ").strip()
                result = graph.invoke(Command(resume=answer), config)

            print("Zomato Bot:", result["reply"])
        except Exception as exc:
            print(
                "Zomato Bot: Sorry, I couldn't read that order. "
                "Please include your name, menu item, quantity, and delivery slot."
            )
            print("   (details:", exc, ")")


if __name__ == "__main__":
    main()