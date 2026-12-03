import csv
import logging
import os
import smtplib
from email.message import EmailMessage

import chromadb
import gspread
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

load_dotenv()  # reads GROQ_API_KEY and other env vars from .env

log = logging.getLogger("team")
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.2, max_retries=3)

MENU = {
    "paneer butter masala": 280,
    "chicken biryani": 340,
    "margherita pizza": 250,
}

HOURS = {
    "monday": "10 am to 11 pm",
    "tuesday": "10 am to 11 pm",
    "wednesday": "10 am to 11 pm",
    "thursday": "10 am to 11 pm",
    "friday": "11 am to 12 am",
    "saturday": "11 am to 12 am",
    "sunday": "11 am to 11 pm",
}

FAQS = {
    "delivery": "We deliver within 7 km of the partner kitchen. Delivery fee is Rs 40, free on orders above Rs 600.",
    "payment": "We accept UPI, cards, and cash on delivery. Orders above Rs 800 may require online/UPI confirmation.",
    "cancellation": "Orders can be cancelled free of charge within 5 minutes of placement before kitchen prep starts.",
    "packaging": "Tamper-evident sealed packaging and spill-proof containers are included on all orders.",
    "prep_time": "Average preparation and delivery time is 30 to 45 minutes depending on traffic and rush hours.",
    "veg_nonveg": "Veg and non-veg dishes are packed separately; pure-veg kitchen option is available on select items.",
    "allergens": "Paneer dishes contain dairy and cashews; biryani may contain whole spices and nuts.",
    "storage": "Consume hot meals within 2 hours or refrigerate promptly and reheat thoroughly within 24 hours.",
    "cooking_note": "Special kitchen instructions (like spice level or cutlery preferences) are free up to 30 characters.",
    "cutlery": "Cutlery and tissues are optional and included only when requested to reduce plastic waste.",
    "discounts": "Promo codes and bulk/party order discounts require restaurant partner/owner approval.",
    "hours": "Kitchen & delivery hours: Mon–Thu & Sun 10 am/11 am to 11 pm, Fri–Sat 11 am to 12 am.",
}

os.makedirs("data", exist_ok=True)
client = chromadb.PersistentClient(path="data/chroma")
faq = client.get_or_create_collection(name="zomato_kitchen_faq")
faq.upsert(ids=list(FAQS.keys()), documents=list(FAQS.values()))


@tool
def get_price(item: str, qty: int = 1) -> str:
    """Get the total item subtotal in rupees for a quantity of one Zomato menu item.

    Args:
        item: Menu item, e.g. "paneer butter masala", "chicken biryani", or "margherita pizza"
        qty: Number of items the customer wants
    """
    price = MENU.get(item.lower().strip())
    if price is None:
        return f"'{item}' is not on the menu. Available items: {', '.join(MENU)}."
    return f"{qty} x {item} = Rs {price * qty}"


@tool
def is_open(day: str) -> str:
    """Check Zomato kitchen & delivery hours for a day of the week, e.g. "friday"."""
    hours = HOURS.get(day.lower().strip())
    return f"Open {hours} on {day}." if hours else f"'{day}' is not a valid day of the week."


@tool
def search_faq(question: str) -> str:
    """Search Zomato order & kitchen policies: delivery radius/fees, payment, cancellation,
    packaging, prep time, veg/non-veg handling, allergens, storage, cutlery, and discounts."""
    results = faq.query(query_texts=[question], n_results=3)
    return "\n".join(results["documents"][0])


def save_order_csv(order: dict, path: str = "data/zomato_orders.csv") -> None:
    """Append one approved Zomato order to a local CSV fallback file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    is_new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["name", "item", "qty", "slot", "veg_only", "total"]
        )
        if is_new:
            writer.writeheader()
        writer.writerow(order)


def _get_sheet():
    sheet_id = os.environ.get("SHEET_ID")
    creds_path = os.environ.get("GOOGLE_CREDENTIALS_FILE", "credentials.json")
    if not sheet_id or not os.path.exists(creds_path):
        raise RuntimeError("Missing SHEET_ID or credentials.json")
    gc = gspread.service_account(filename=creds_path)
    return gc.open_by_key(sheet_id).sheet1


def save_order(order: dict) -> None:
    """Save an approved order to Google Sheets, falling back to CSV if unavailable."""
    row = [
        order["name"],
        order["item"],
        order["qty"],
        order["slot"],
        order["veg_only"],
        order["total"],
    ]
    try:
        sheet = _get_sheet()
        sheet.append_row(row)
        log.info("sheets: order row added for %s", order["name"])
    except Exception:
        log.exception("Sheets unavailable; saved order to CSV instead")
        save_order_csv(order)


def send_email(to: str, subject: str, body: str) -> None:
    """Send an order/kitchen summary email without blocking the workflow on failure."""
    sender = os.environ.get("GMAIL_ADDRESS")
    app_password = os.environ.get("GMAIL_APP_PASSWORD")
    if not to or not sender or not app_password:
        log.warning("Email skipped: missing OWNER_EMAIL, GMAIL_ADDRESS, or GMAIL_APP_PASSWORD")
        return

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, app_password)
            server.send_message(msg)
        log.info("gmail: sent '%s'", subject)
    except Exception:
        log.exception("Email failed")