# 🍽️ Zomato Order Agent (LangGraph + Human-in-the-Loop)

A multi-agent order-intake and owner-approval workflow built with **LangGraph**, **LangChain Groq**, and **Pydantic**, designed to run in **VS Code** with state checkpointing and human-in-the-loop approval (`interrupt()` / `Command(resume=...)`).

## 🏗️ Architecture & Workflow

Instead of relying on prompt instructions alone, the rule *"no order is saved without owner approval"* is enforced directly by the graph structure in `graph_2.py`:

```text
START ──▶ sales ──▶ owner_approval [interrupt()] ──┬── (yes) ──▶ operations (saves CSV) ──▶ END
                                                   └── (no)  ──▶ decline (polite reply) ──▶ END
```

* **`sales` (Sales & Support):** Uses `llm.with_structured_output(ZomatoOrder)` (powered by `openai/gpt-oss-120b` via Groq) to extract `name`, `item`, `qty`, `slot`, and `veg_only`, validates the item against `ZOMATO_MENU`, and calculates `total`.
* **`owner_approval` (Human-in-the-Loop):** Pauses execution with `interrupt()` and asks the restaurant owner to approve or reject the parsed order.
* **`operations`:** Runs only when approved (`yes`, `y`, `true`, or `approve`), appending the order to `data/zomato_orders.csv` via `save_order()` in `tools_2.py` and returning a confirmation message (including `[Veg-only]` when requested).
* **`decline`:** Runs when rejected, returning a polite message without modifying the CSV file.

## 📁 Project Structure

```text
my-ai-workforce/
├── app_2.py            # CLI entry point (runs the graph and handles interrupt/resume)
├── graph_2.py          # ZomatoOrder schema, ZomatoState, nodes, conditional edges, and InMemorySaver
├── tools_2.py          # Groq LLM setup, ZOMATO_MENU pricing, and CSV persistence
├── requirements.txt    # Python dependencies
├── .gitignore          # Prevents secrets (.env) and local environments (.venv) from being pushed
├── .env                # Local API key (NOT committed to GitHub)
└── data/
    └── zomato_orders.csv   # Auto-generated log of approved orders
```

> **Important Import Check:** Ensure your imports match your `_2.py` filenames:
> * In `app_2.py`: `from graph_2 import graph`
> * In `graph_2.py`: `from tools_2 import llm, ZOMATO_MENU, save_order`

## 🍛 Menu & CSV Schema (`tools_2.py`)

### Supported Menu Items (`ZOMATO_MENU`)

| Item | Price (Rs) |
| :--- | :---: |
| `paneer butter masala` | 280 |
| `chicken biryani` | 320 |
| `veg biryani` | 240 |
| `garlic naan` | 60 |
| `gulab jamun` | 110 |

### Saved Order Columns (`data/zomato_orders.csv`)

Approved orders are automatically saved with UTF-8 encoding using these columns:

```text
name, item, qty, slot, veg_only, total
```

## 🚀 Setup & Installation (VS Code)

1. **Clone the repository** and open the folder in VS Code:
   ```bash
   git clone https://github.com/<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv

   # Windows:
   .venv\Scripts\activate

   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your API key:**
   Create a `.env` file in the project root and add your Groq API key:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

## ▶️ Running & Testing

Start the application from the VS Code terminal:

```bash
python app_2.py
```

### Test Cases

* **Approve an order (`yes`):**
  > `Hi, I'm Karthik, 2 chicken biryani for 8 PM`
  * Approve with `yes` → Confirms the order (`Rs 640`) and appends a row to `data/zomato_orders.csv`.
* **Reject an order (`no`):**
  > `I'm Ananya, 3 garlic naan for 7:30 PM`
  * Reject with `no` → Sends a polite decline message and leaves `data/zomato_orders.csv` untouched.
* **Out-of-menu item:**
  > `2 margherita pizza for tonight`
  * Caught by `ZomatoOrder` Pydantic validation in `sales` before bothering the owner.

## 🛡️ Safety & Design Notes

* **No pre-approval writes:** `save_order()` is placed inside `operations` *after* `owner_approval`, ensuring rejected orders are never saved and approved orders are never duplicated when the paused node replays on resume.
* **Secret hygiene:** Ensure `.env` and `.venv/` are listed in `.gitignore` before running `git add .` so your `GROQ_API_KEY` is never exposed on GitHub.