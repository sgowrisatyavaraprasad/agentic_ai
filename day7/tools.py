import csv
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3)

ZOMATO_MENU = {
    "paneer butter masala": 280,
    "chicken biryani": 320,
    "veg biryani": 240,
    "garlic naan": 60,
    "gulab jamun": 110,
}

FIELDNAMES = ["name", "item", "qty", "slot", "veg_only", "total"]


def save_order(order: dict, path: str = "data/zomato_orders.csv") -> None:
    """Append one owner-approved Zomato order to CSV."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    is_new = not os.path.exists(path)
    row = {field: order.get(field) for field in FIELDNAMES}
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if is_new:
            writer.writeheader()
        writer.writerow(row)