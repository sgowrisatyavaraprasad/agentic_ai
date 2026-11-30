# Zomoto AI Assistant & Groq API Experiments

This repository contains a collection of Python experiments demonstrating how to use the **Groq API** (via the OpenAI Python SDK) to build a rule-bound customer service assistant for **Zomoto**, a custom bakery service.

## 📋 Overview

The notebook explores prompt engineering techniques, system instructions, temperature settings, and stateful vs. stateless chat loops using the `openai/gpt-oss-20b` model hosted on Groq.

### Key Concepts Covered
* **API Integration:** Connecting to Groq's OpenAI-compatible endpoint in Google Colab.
* **System Prompting (`ROLE`, `FACTS`, `RULES`, `FORMAT`):** Constraining the LLM to only answer based on provided business facts and deferring unknown queries to the owner.
* **Multilingual Support:** Instructing the assistant to respond in either English or Telugu depending on the customer's input.
* **Chat Loops:** Implementing interactive CLI-style conversations and observing token usage metrics.

---

## 🛠️ Prerequisites & Setup

To run the code from the notebook, you will need:
1. A **Groq API Key**.
2. Python 3.x with the `openai` library installed.

### Installation

```bash
pip install openai
```

### Configuration (Google Colab)
If running in Google Colab, store your API key in **Colab Secrets** under the name `GROQ_API_KEY`:

```python
from google.colab import userdata
from openai import OpenAI

client = OpenAI(
    api_key=userdata.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
```

---

## 🧪 Notebook Breakdown

### 1. Basic Connection & Joke Test
Verifies the Groq API connection by setting a simple system persona (`"You are a funny joker"`) and requesting a joke.

### 2. Zomoto Assistant: Tagline Generation
Introduces a structured system prompt defining Zomoto's menu and business rules:
* **Menu:** Plum cake (Rs 500), Chocolate cake (Rs 650), Cupcake (Rs 80).
* **Constraints:** 24-hour advance notice required; never promise a delivery time; under 50 words; English or Telugu.
* **Task:** Generates a marketing tagline and logs token usage (`CompletionUsage`).

### 3. Guardrail Testing (Missing Facts)
Tests the fallback rule (`"If the answer isn't in FACTS, say 'I'll check with the owner.'"`) by removing the `FACTS` block and asking about delivery times.

### 4. Interactive Stateless Chat Loop
Implements a `while True` input loop allowing a user to converse with the Zomoto assistant until typing `bye` or `ok`. 
* *Note:* Because message history is not appended to the `messages` list in each iteration, the model treats every prompt as a brand-new conversation (stateless).

### 5. Hardcoded Prompt & Multilingual Test
Runs a 2-turn input loop accepting English and Telugu queries (e.g., *"నాకు ఒక చాకో కప్పు-కేక్ కావాలి"*), demonstrating how the model handles strict fallback rules when faced with hardcoded user prompts.

### 6. Guardrail Testing (With Facts Included)
Re-tests the delivery time question with the full `FACTS` and `RULES` blocks intact to verify that the model refuses to guarantee a specific delivery window even when it knows the 24-hour baking policy.