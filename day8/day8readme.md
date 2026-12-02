# 🍽️ Zomato Multi-Agent Workforce Supervisor (LangGraph)

A multi-agent workforce orchestration runner built with **LangGraph** for Zomato food delivery support, bulk catering coordination, promotional copywriting, and restaurant partner human-in-the-loop approvals.

The entry point (`day8_2.py`) prints the agent **Role Cards** and **Shared-State Contract**, then executes four end-to-end demo scenarios with approval interrupts (`__interrupt__` / `Command(resume=...)`) and recursion/step guardrails.

---

## 📂 Project Structure

```text
<project-root>/
├── day8_2.py             # Main scenario runner & design summary printer
├── zomato_team.log       # Runtime execution & audit log file
└── src/
    ├── agents.py         # Defines ROLE_CARDS (purpose, tools, state writes, approval rules, guardrails)
    └── team.py           # Defines STATE_OWNERSHIP_CONTRACT and build_team_graph()