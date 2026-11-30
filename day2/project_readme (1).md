# Conversational AI Assistants & Groq API Experiments

This repository contains a collection of Python experiments demonstrating how to build stateful, rule-bound virtual assistants using the **Groq API** (via the OpenAI Python SDK). The notebook progresses from simple API calls to multi-turn chatbots with sliding-window memory, few-shot prompting, error handling, and structured JSON output extraction.

## 📋 Overview

Using the `openai/gpt-oss-20b` model hosted on Groq, this project builds interactive CLI assistants for two fictional businesses: **Sweet Crumbs Home Bakery** and **Brew & Bites Café**.

### Key Concepts Covered

* **Stateful Chat & Sliding Window Memory:** Maintaining conversation history across turns while capping context size using `MAX_TURNS` to manage token usage.
* **Guardrails & System Prompting:** Enforcing strict business rules (`ROLE`, `FACTS`, `RULES`, `FORMAT`), preventing hallucinations on unknown menu items, and supporting bilingual responses (English & Telugu).
* **Few-Shot Prompting:** Seeding the message history with sample user-assistant pairs to guide intent classification and response style.
* **Structured Output (JSON Extraction):** Instructing the LLM to output a valid JSON summary block once all order details are collected, and parsing it programmatically in Python.
* **Error Handling & Decorators:** Gracefully catching `RateLimitError` and `APIConnectionError` exceptions, and implementing a `@log_call` decorator for helper functions.

## 🛠️ Prerequisites & Setup

To run the code in this notebook, you will need:

1. A **Groq API Key**.
2. Python 3.x with the `openai` library installed.

### Installation

```bash
pip install openai
```

### Configuration (Google Colab)

Store your API key in **Colab Secrets** under the name `GROQ_API_KEY` and initialize the client:

```python
from google.colab import userdata
from openai import OpenAI

client = OpenAI(
    api_key=userdata.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
```

## 🧪 Notebook Breakdown

### 1. Setup & Basic Connection Test
Installs the `openai` SDK and verifies the Groq endpoint by requesting a joke with a simple `"You are a funny joker"` system prompt.

### 2. Sweet Crumbs Bakery Assistant (With Guardrails)
Implements a stateful chat loop (`MAX_TURNS = 8`) for **Sweet Crumbs Home Bakery** (`plum cake`: ₹500, `chocolate cake`: ₹650, `cupcake`: ₹80).
* Includes strict fallback rules: if asked about items not in `FACTS` (e.g., *"special food"*), the assistant replies with *"I'll check with the owner."*
* Includes a `@log_call` decorator and `get_price()` helper function, alongside `RateLimitError` and `APIConnectionError` exception handling.

### 3. Guardrail Removal Experiment
Tests how the model behaves when the `RULES` section is removed from the system prompt. Without strict fallback instructions, the assistant improvises and agrees to offer *"low-sugar"* and *"sugar-less"* versions of cakes not explicitly listed in `FACTS`.

### 4. Few-Shot Prompting Initialization
Pre-populates the `history` list with example exchanges (`question`, `Order`, `complaint`, `compliment`) before starting the interactive loop to demonstrate context priming.

### 5. Automated JSON Order Extraction
Enhances the system prompt with a `CRITICAL` instruction requiring the bot to emit a structured JSON block once it collects all order parameters:

```json
{
  "name": "",
  "item": "",
  "qty": 1,
  "date": "",
  "eggless": true
}
```
The Python loop detects curly braces `{}` in the bot's reply, parses the JSON string using `json.loads()`, and prints the extracted order data to the console.

### 6. Short-Term Memory Window (`MAX_TURNS = 2`)
Demonstrates the impact of shrinking the conversation history buffer to `MAX_TURNS = 2`, keeping only the system prompt and the most recent exchange in context.

### 7. Brew & Bites Café ("Brewster" Virtual Barista)
Adapts the chatbot architecture to a new persona—**Brewster**, a cheerful barista for **Brew & Bites Café**:
* **Menu:** Espresso (₹120), Cappuccino (₹180), Iced Latte (₹200), Blueberry Muffin (₹150), Croissant (₹130).
* **Customizations:** Supports oat milk add-ons (+₹30) and warmed muffins, with a `get_total_cost()` helper function to calculate customization surcharges.