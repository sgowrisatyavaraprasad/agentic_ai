import asyncio
import logging
import os
import uuid

from langgraph.errors import GraphRecursionError
from langgraph.types import Command
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[logging.FileHandler("team.log"), logging.StreamHandler()],
)
logging.getLogger("httpx").setLevel(logging.WARNING)

from team import graph  # noqa: E402 (loads .env via tools.py)

log = logging.getLogger("team")
OWNER_CHAT_ID = int(os.environ["OWNER_CHAT_ID"])
pending: dict[str, int] = {}  # thread_id -> customer chat_id


def run_team(payload, tid: str):
    config = {"configurable": {"thread_id": tid}, "recursion_limit": 15}
    return graph.invoke(payload, config)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hi! Welcome to our Zomato Kitchen Assistant. Ask about dishes, delivery/hours, or place an order."
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(f"Your chat id is {update.effective_chat.id}")


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    if text.lower().startswith("owner:"):
        text = text[6:].strip()
    if chat_id == OWNER_CHAT_ID:
        text = "Owner: " + text

    tid = str(uuid.uuid4())
    log.info("telegram: new request from %s", "owner" if chat_id == OWNER_CHAT_ID else "customer")

    try:
        result = await asyncio.to_thread(run_team, {"message": text, "done": []}, tid)
    except GraphRecursionError:
        await update.message.reply_text(
            "Sorry, that took longer than expected. The kitchen manager will reply shortly."
        )
        return
    except Exception:
        log.exception("team error")
        await update.message.reply_text("Sorry, something went wrong. Please try again in a minute.")
        return

    if "__interrupt__" in result:
        o = result["__interrupt__"][0].value["order"]
        pending[tid] = chat_id
        veg_tag = " (Veg-Only)" if o["veg_only"] else ""
        buttons = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("Approve", callback_data=f"yes|{tid}"),
                    InlineKeyboardButton("Decline", callback_data=f"no|{tid}"),
                ]
            ]
        )
        await context.bot.send_message(
            OWNER_CHAT_ID,
            f"New Zomato order: {o['name']} · {o['qty']} x {o['item']}{veg_tag}"
            f" · {o['slot']} · Rs {o['total']}",
            reply_markup=buttons,
        )

    await update.message.reply_text(result.get("reply", "Thanks! We'll get back to you."))


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if query.from_user.id != OWNER_CHAT_ID:
        return

    answer, tid = query.data.split("|")
    customer = pending.pop(tid, None)
    if customer is None:
        await query.edit_message_text("Already handled.")
        return

    result = await asyncio.to_thread(run_team, Command(resume=answer), tid)
    await query.edit_message_text(
        query.message.text + ("\nApproved" if answer == "yes" else "\nDeclined")
    )
    await context.bot.send_message(customer, result["reply"])


def main() -> None:
    app = Application.builder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()