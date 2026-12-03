# 🍽️ Zomato Restaurant & Delivery Operations Multi-Agent Assistant

A multi-agent Telegram bot built with **LangGraph**, **LangChain**, **Groq**, and **ChromaDB** that automates customer support, menu inquiries, promo copywriting, and human-in-the-loop order approvals for a Zomato partner kitchen.

---

## ✨ Features

* **Supervisor Multi-Agent Architecture (`LangGraph`)**: Intelligently routes requests between specialized workers (`sales`, `marketing`, `operations`) and enforces human-in-the-loop approval before order confirmation.
* **Customer Support & Order Desk (`Sales`)**: Answers menu pricing, operating hours, and kitchen policy questions using RAG (`ChromaDB`) and structured tool calls, while extracting validated orders (`Pydantic`).
* **Promo Copywriter (`Marketing`)**: Generates concise, appetizing Zomato and social media promo captions strictly grounded in owner-provided details.
* **Human-in-the-Loop Owner Approval**: Pauses graph execution (`interrupt`) and sends interactive **Approve / Decline** inline buttons to the restaurant owner on Telegram before generating a kitchen ticket.
* **Order Persistence & Notifications (`Operations`)**: Logs approved orders to **Google Sheets** (with automatic fallback to local **CSV**) and dispatches kitchen ticket emails via **Gmail SMTP**.

---

## 🏗️ Architecture & Workflow

```text
                        ┌────────────────┐
                        │  Telegram Bot  │
                        │    (bot.py)    │
                        └───────┬────────┘
                                │
                                ▼
                     ┌─────────────────────┐
               ┌────►│     Supervisor      │◄────┐
               │     │      (team.py)      │     │
               │     └─┬────────┬────────┬─┘     │
               │       │        │        │       │
      ┌────────┴──┐    │        │        │    ┌──┴──────────┐
      │   Sales   │◄───┘        │        └───►│  Marketing  │
      │(agents.py)│             │             │ (agents.py) │
      └───────────┘             ▼             └─────────────┘
                      ┌──────────────────┐
                      │  Owner Approval  │ (LangGraph interrupt)
                      │   (agents.py)    │
                      └────┬────────┬────┘
                 Approved  │        │  Declined
                           ▼        ▼
                  ┌────────────┐  ┌─────────┐
                  │ Operations │  │ Decline │
                  └─────┬──────┘  └─────────┘
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
  Google Sheets     Local CSV      Owner Email
```

---

## 📂 Project Structure

```text
├── bot.py              # Telegram bot entrypoint, message routing & inline button callbacks
├── team.py             # LangGraph StateGraph, supervisor routing & InMemorySaver checkpointer
├── agents.py           # Sales, Marketing, Owner Approval, Operations, and Decline nodes
├── tools.py            # Menu, hours, ChromaDB FAQ search, Google Sheets/CSV & SMTP helpers
├── requirements.txt    # Python dependencies
├── credentials.json    # Google Service Account credentials (not committed to Git)
├── .env                # Environment variables (not committed to Git)
└── data/               # Auto-created directory for ChromaDB persistence & CSV order backups
```

---

## 🛠️ Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Create a `.env` file in the root directory:

```env
# LLM (Groq)
GROQ_API_KEY=your_groq_api_key

# Telegram Bot
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
OWNER_CHAT_ID=123456789

# Google Sheets Integration (Optional - falls back to data/zomato_orders.csv)
SHEET_ID=your_google_sheet_id
GOOGLE_CREDENTIALS_FILE=credentials.json

# Email Notifications (Optional)
GMAIL_ADDRESS=your_sender_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_gmail_app_password
OWNER_EMAIL=owner_recipient_email@gmail.com
```

> **Tip:** Start the bot and send `/myid` in Telegram to retrieve your numeric `OWNER_CHAT_ID`.

### 4. Google Sheets Setup (Optional)
1. Create a Service Account in Google Cloud Console and enable the **Google Sheets API**.
2. Download the JSON key file and save it as `credentials.json` in the project root.
3. Share your target Google Sheet with the service account's `client_email` as an **Editor**.

---

## 🚀 Running the Bot

```bash
python bot.py
```

Logs are written both to the console and to `team.log`.

---

## 💬 Usage Examples

### Customer Flow
* **Menu & Policy Questions:**
  > *"What are your hours on Friday, and how much is 2 chicken biryani?"*
* **Placing an Order:**
  > *"Hi, I'm Aarav. I'd like 2 paneer butter masala for the 8:30 PM slot, veg-only please."*
  * The bot calculates the subtotal (`Rs 560`) and notifies the owner on Telegram with **Approve** and **Decline** buttons.
  * Once approved, the customer receives a **Zomato Kitchen Ticket**, the order is logged to Google Sheets/CSV, and an email confirmation is sent to the owner.

### Owner Flow
* **Drafting Promotions:** Messages sent from `OWNER_CHAT_ID` (or prefixed internally as `Owner:`) route to the **Marketing** agent:
  > *"Write a weekend promo for our Chicken Biryani and Margherita Pizza combo."*
* **Order Approval:** Tap **Approve** or **Decline** directly on incoming order notification cards in Telegram.

---

## 🔒 Security Note

Make sure `.env`, `credentials.json`, `team.log`, and `data/` are added to your `.gitignore` before pushing to GitHub:

```gitignore
.env
credentials.json
team.log
data/
__pycache__/
venv/
```