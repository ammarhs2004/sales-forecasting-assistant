"""
Sales Forecasting Assistant - Clean Streamlit GUI
A simple, synchronous, beginner-readable chat window over our LangGraph agent.
Displays multi-turn chat, one-click demo prompts, retail ID cheat-sheets,
and a collapsible 5-iteration execution log under every answer.
"""

import json
import os
from datetime import datetime
import streamlit as st
from agent.graph import run_agent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
SESSION_LOG_PATH = os.path.join(LOG_DIR, "session_log.json")

# 1. Page Configuration
st.set_page_config(
    page_title="Sales Forecasting Assistant",
    page_icon="📊",
    layout="wide",
)

# 2. Initialize Session State (persists chat across Streamlit reruns)
if "ui_messages" not in st.session_state:
    st.session_state.ui_messages = []     # List of dicts for screen display
if "agent_history" not in st.session_state:
    st.session_state.agent_history = None # LangChain message list for multi-turn memory
if "session_logs" not in st.session_state:
    st.session_state.session_logs = []    # Saved to logs/session_log.json


def render_execution_trace(log_entries: list, iter_count: int, hit_max: bool):
    """Renders a clean collapsible box showing every LangGraph iteration."""
    label = f"🔍 Agent Execution Trace — {iter_count}/5 Tool Iterations Used"
    if hit_max:
        label += " (Max Cap Reached)"

    with st.expander(label, expanded=False):
        for step in log_entries:
            st.markdown(f"**Iteration {step['iteration']}** · `{step['action']}`")
            st.caption(f"Reasoning: {step['reasoning']}")
            if step["tool_name"]:
                st.markdown(f"- **Tool:** `{step['tool_name']}`")
                st.markdown(f"- **Input:** `{json.dumps(step['tool_input'])}`")
                st.code(str(step["tool_output"]), language="json")
            st.divider()


# 3. Sidebar: Quick Demo Prompts + Shared Retail World Reference
with st.sidebar:
    st.title("📊 Retail Assistant")
    st.caption("LangGraph · Gemini · Scikit-Learn · ChromaDB · Neo4j")

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.ui_messages = []
        st.session_state.agent_history = None
        st.rerun()

    st.subheader("Quick Demo Prompts")
    demo_prompts = {
        "1️⃣ Policy Search (1 Call)": (
            "According to our discount approval rules, what approval is required for "
            "discounts above 25% like CLEARANCE30, and what is the minimum margin for Beverages?"
        ),
        "2️⃣ Full Forecast Comparison": (
            "For product P01 at store S02 in month 6 (not a holiday): look up P01's base price "
            "and eligible promotions in Neo4j, check S02's active promotions in Neo4j, verify "
            "the promo rules in ChromaDB, and compare predicted sales with vs. without S02's best active promo."
        ),
        "3️⃣ Missing Info Check": "Predict sales for next month.",
        "4️⃣ Invalid Store (S999)": (
            "Check store S999 in the retail graph and predict month 7 sales for product P01 "
            "at store S999 with price 1200 and no promotion."
        ),
    }

    selected_demo = None
    for btn_label, prompt_text in demo_prompts.items():
        if st.button(btn_label, use_container_width=True):
            selected_demo = prompt_text

    st.divider()
    st.subheader("Retail ID Reference")
    with st.expander("🏬 Stores (S01–S05)"):
        st.markdown(
            "- **S01**: Cairo Downtown\n- **S02**: Maadi\n- **S03**: Nasr City\n"
            "- **S04**: Alexandria\n- **S05**: Giza"
        )
    with st.expander("📦 Products (P01–P08)"):
        st.markdown(
            "- **P01**: Wireless Earbuds (1200 EGP)\n- **P02**: Smart Watch (2500 EGP)\n"
            "- **P03**: Bluetooth Speaker (1800 EGP)\n- **P04**: Air Fryer (3500 EGP)\n"
            "- **P05**: Electric Kettle (900 EGP)\n- **P06**: Coffee Maker (2800 EGP)\n"
            "- **P07**: Orange Juice Pack (120 EGP)\n- **P08**: Sparkling Water Case (150 EGP)"
        )
    with st.expander("🏷️ Promotions"):
        st.markdown(
            "- **PROMO10**: 10% off\n- **BUNDLE15**: 15% bundle\n"
            "- **PROMO20**: 20% off\n- **CLEARANCE30**: 30% clearance"
        )


# 4. Main Chat Header & History Display
st.title("Sales Forecasting & Retail Planning Assistant")
st.caption("Ask about sales predictions, store/product graph relationships, or promotion & restock policies.")

if not st.session_state.ui_messages:
    st.info("👋 Choose a **Quick Demo Prompt** on the left sidebar or type any question below to begin.")

for msg in st.session_state.ui_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and "execution_log" in msg:
            render_execution_trace(msg["execution_log"], msg["iteration_count"], msg["hit_max"])


# 5. Handle New User Input (from chat box OR sidebar quick-demo button)
chat_box_input = st.chat_input("Ask a forecasting, policy, or store/product question...")
user_prompt = selected_demo or chat_box_input

if user_prompt:
    # Show user message
    st.session_state.ui_messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    # Run LangGraph agent synchronously and display grounded answer + trace
    with st.chat_message("assistant"):
        with st.spinner("Running LangGraph workflow (up to 5 tool iterations)..."):
            result = run_agent(user_prompt, chat_history=st.session_state.agent_history)

        st.session_state.agent_history = result["messages"]
        st.markdown(result["answer"])
        render_execution_trace(
            result["execution_log"],
            result["iteration_count"],
            result["hit_max_iterations"],
        )

    # Save turn in UI memory and write to logs/session_log.json
    st.session_state.ui_messages.append({
        "role": "assistant",
        "content": result["answer"],
        "execution_log": result["execution_log"],
        "iteration_count": result["iteration_count"],
        "hit_max": result["hit_max_iterations"],
    })

    st.session_state.session_logs.append({
        "turn": len(st.session_state.session_logs) + 1,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "user_message": user_prompt,
        "iteration_count": result["iteration_count"],
        "hit_max_iterations": result["hit_max_iterations"],
        "execution_log": result["execution_log"],
        "assistant_answer": result["answer"],
    })
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(SESSION_LOG_PATH, mode="w", encoding="utf-8") as f:
        json.dump(st.session_state.session_logs, f, indent=2, ensure_ascii=False)
