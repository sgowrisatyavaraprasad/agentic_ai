# Day 6 — LangGraph E-Commerce Support Router

An intent-classified, multi-agent e-commerce customer support workflow built with **LangGraph**, **LangChain**, **ChromaDB**, and **Groq** (`openai/gpt-oss-120b`).

## Architecture Overview

```text
START ──► classify ──► [order | faq | other] ──► END
```

* **State (`SupportState`):** Tracks `message`, `intent`, and `reply` across graph steps.
* **Intent Classifier (`IntentRoute`):** Uses structured output (`Literal["order", "faq", "other"]`) to classify incoming messages and route them cleanly.
* **Specialized Agents & Tools:**
  * **FAQ Agent:** Uses `search_faq` (backed by a ChromaDB `all-MiniLM-L6-v2` knowledge base) and `check_product` to answer policy, shipping, return, and product questions.
  * **Order Agent:** Uses `check_product` and `create_order` to verify stock/pricing and place orders.
  * **Other Node:** Handles greetings and general messages politely.
* **Streaming & Visualization:** Compiles a `StateGraph`, renders the graph diagram, and streams per-node updates with `graph.stream(..., stream_mode="updates")`.

## Setup & Usage

1. Install dependencies in Google Colab:

   ```bash
   !pip install -q langchain langchain-groq langgraph chromadb pydantic
   ```

2. Configure `GROQ_API_KEY` via Colab Secrets (with a `getpass` fallback if needed) and initialize the model:

   ```python
   llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
   ```

3. Run the notebook cells in order: **Setup & Knowledge Base** → **State, Classifier & Agents** → **Graph & Routing** → **Stream Test Cases**.

## Repository Structure

* `Day_6/LangGraph.ipynb` — Main LangGraph router workflow and test cases
* `Day_6/README.md` — Workflow documentation
