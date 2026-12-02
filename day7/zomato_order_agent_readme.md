# 🍽️ Zomato Order Agent (LangGraph + Human-in-the-Loop)

A multi-agent order-intake and owner-approval workflow built with **LangGraph**, **LangChain Groq**, and **Pydantic**, designed to run in **VS Code** with state checkpointing and human-in-the-loop approval (`interrupt()` / `Command(resume=...)`).

---

## 🏗️ Architecture & Workflow

Instead of relying on prompt instructions alone, the rule *"no order is saved without owner approval"* is enforced directly by the graph structure:

```text
START ──▶ sales ──▶ owner_approval [interrupt()] ──┬── (yes) ──▶ operations (saves CSV) ──▶ END
                                                   └── (no)  ──▶ decline (polite reply) ──▶ END
```

* **`sales` (Sales & Support):** Extracts structured order details (`ZomatoOrder` via Pydantic) and calculates the total price from `ZOMATO_MENU`.
* **`owner_approval` (Human-in-the-Loop):** Pauses execution with `interrupt()` and surfaces a concise order summary for the restaurant owner to approve or reject.
* **`operations`:** Executes only after an explicit `"yes"` approval, appending the confirmed order to `data/zomato_orders.csv`.
* **`decline`:** Executes on `"no"`, returning a polite response without modifying the orders file.

---

## 📁 Project Structure

```text
my-ai-workforce/
├── app_2.py            # CLI entry point (runs the graph and handles interrupt/resume)
├── graph.py            # LangGraph state, nodes, conditional edges, and checkpointer
├── tools.py            # Groq LLM setup, ZOMATO_MENU pricing, and CSV persistence
├── requirements.txt    # Python dependencies
├── .gitignore          # Prevents secrets (.env) and local environments (.venv) from being pushed
├── .env                # Local API key (NOT committed to GitHub)
└── data/
    └── zomato_orders.csv   # Auto-generated log of approved orders
```

---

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

---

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
  * Caught by Pydantic validation in `sales` before bothering the owner.

---

## 🛡️ Safety & Design Notes

* **No pre-approval writes:** `save_order()` lives inside the `operations` node *after* `owner_approval`, ensuring rejected orders are never saved and approved orders are never duplicated when the interrupted node resumes.
* **Secret hygiene:** Always ensure `.env` and `.venv/` are listed in `.gitignore` before running `git add .` so your `GROQ_API_KEY` is never exposed on GitHub.