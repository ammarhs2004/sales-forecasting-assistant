"""
Phase 2 - Explicit LangGraph Sales Forecasting Agent
Builds a transparent StateGraph (NO prebuilt create_react_agent wrappers) matching
the PDF Target Architecture: decision_node -> conditional edge -> tool_node / generation_node.
"""

import json
import os
from typing import TypedDict
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from tools.ml_tool import predict_sales
from tools.rag_tool import search_sales_docs
from tools.graph_tool import query_retail_graph

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
MAX_ITERATIONS = 5

SYSTEM_PROMPT = """You are the Retail Sales Forecasting Assistant for an Egyptian retail chain.
Rules:
1. Ground every forecast, price, supplier detail, and policy rule strictly in tool JSON results. NEVER invent numbers or sources.
2. Call ONE tool at a time so you can inspect its JSON output before deciding the next step.
3. If the user asks to predict sales without specifying store_id and product_id, do NOT guess—immediately ask the user for the missing parameters (store_id, product_id, month, and price).
4. If store_id and product_id are given for a forecast without a price, look up base_price_egp with query_retail_graph_tool first.
5. Always call the relevant tool even if a user-provided ID looks unfamiliar (e.g. 'S999') so your answer reports the official tool error."""


@tool
def predict_sales_tool(
    store_id: str, product_id: str, month: int, price: float,
    promo_active: int, discount_pct: float, holiday: int = 0
) -> str:
    """Predicts monthly sales revenue (EGP) via RandomForest ML. Args: store_id (S01..S05),
    product_id (P01..P08), month (1-12), price (pre-discount base price >0), promo_active (0/1), discount_pct (0-100), holiday (0/1)."""
    return predict_sales(store_id, product_id, month, price, promo_active, discount_pct, holiday)


@tool
def search_sales_docs_tool(query: str, top_k: int = 3) -> str:
    """Searches ChromaDB Markdown policy docs for promo rules, discount approvals, margins, seasons, lead times, and store targets."""
    return search_sales_docs(query, top_k)


@tool
def query_retail_graph_tool(query_type: str, entity_id: str) -> str:
    """Queries Neo4j entity relationships. query_type must be one of: 'product_details', 'store_info', 'promotion_details', 'supplier_products'."""
    return query_retail_graph(query_type, entity_id)


TOOLS = [predict_sales_tool, search_sales_docs_tool, query_retail_graph_tool]
TOOL_MAP = {t.name: t for t in TOOLS}


def _get_llm():
    return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), max_retries=4)


class AgentState(TypedDict):
    messages: list            # Conversation messages + ToolMessages
    iteration_count: int      # Counts tool-calling iterations (max 5)
    execution_log: list       # Structured step-by-step audit log
    hit_max_iterations: bool  # True if LLM still wanted tools after 5 iterations


def decision_node(state: AgentState) -> dict:
    """Decision LLM: inspects history + tool outputs and chooses tool call vs. final answer."""
    response = _get_llm().bind_tools(TOOLS).invoke(state["messages"])
    tool_calls = getattr(response, "tool_calls", None) or []
    reasoning = response.text.strip()

    # Case A: LLM wants more tools, but all 5 iterations are already used up
    if tool_calls and state["iteration_count"] >= MAX_ITERATIONS:
        tc = tool_calls[0]
        log_entry = {
            "iteration": state["iteration_count"], "action": "max_iterations_reached",
            "reasoning": reasoning or "Requested another tool after reaching the 5-iteration cap.",
            "tool_name": tc["name"], "tool_input": tc["args"], "tool_output": "Skipped: max 5 iterations reached.",
        }
        return {"hit_max_iterations": True, "execution_log": state["execution_log"] + [log_entry]}

    # Case B: LLM selects a tool within the 5-iteration budget -> increment iteration_count
    if tool_calls:
        next_iter = state["iteration_count"] + 1
        tc = tool_calls[0]
        log_entry = {
            "iteration": next_iter, "action": "call_tool",
            "reasoning": reasoning or f"Calling {tc['name']} to retrieve grounded data.",
            "tool_name": ", ".join(c["name"] for c in tool_calls),
            "tool_input": tc["args"] if len(tool_calls) == 1 else [c["args"] for c in tool_calls],
            "tool_output": None,
        }
        return {"messages": state["messages"] + [response], "iteration_count": next_iter, "execution_log": state["execution_log"] + [log_entry]}

    # Case C: No tool needed (ready to answer OR asking user for missing parameters)
    log_entry = {
        "iteration": state["iteration_count"], "action": "final_or_clarify",
        "reasoning": "No further tool calls needed; answering or asking user for missing inputs.",
        "tool_name": None, "tool_input": None, "tool_output": None,
    }
    return {"messages": state["messages"] + [response], "execution_log": state["execution_log"] + [log_entry]}


def tool_node(state: AgentState) -> dict:
    """Executes requested tool(s) safely in try/except and records JSON results."""
    last_msg = state["messages"][-1]
    tool_messages, outputs = [], []
    for tc in last_msg.tool_calls:
        try:
            tool_fn = TOOL_MAP.get(tc["name"])
            raw_out = tool_fn.invoke(tc["args"]) if tool_fn else json.dumps({"status": "error", "error": f"Unknown tool {tc['name']}"})
        except Exception as e:
            raw_out = json.dumps({"status": "error", "error": f"Tool execution error: {str(e)}"})
        tool_messages.append(ToolMessage(content=str(raw_out), tool_call_id=tc["id"]))
        outputs.append(str(raw_out))

    updated_log = list(state["execution_log"])
    updated_log[-1] = {**updated_log[-1], "tool_output": outputs[0] if len(outputs) == 1 else outputs}
    return {"messages": state["messages"] + tool_messages, "execution_log": updated_log}


def route_after_decision(state: AgentState) -> str:
    """Conditional edge: routes to tool_node (iterations 1..5) or generation_node."""
    if state["hit_max_iterations"]:
        return "generation_node"
    if getattr(state["messages"][-1], "tool_calls", None) and state["iteration_count"] <= MAX_ITERATIONS:
        return "tool_node"
    return "generation_node"


def generation_node(state: AgentState) -> dict:
    """Generation LLM: produces grounded final answer (or partial summary if 5-call cap hit)."""
    if state["hit_max_iterations"]:
        prompt = HumanMessage(content="Max 5 tool iterations reached. Summarize ONLY what was found so far from tool outputs and state what remains unresolved.")
        return {"messages": state["messages"] + [_get_llm().invoke(state["messages"] + [prompt])]}
    if isinstance(state["messages"][-1], AIMessage) and state["messages"][-1].text.strip():
        return {}
    prompt = HumanMessage(content="Provide your final grounded answer strictly from the tool outputs above.")
    return {"messages": state["messages"] + [_get_llm().invoke(state["messages"] + [prompt])]}


workflow = StateGraph(AgentState)
workflow.add_node("decision_node", decision_node)
workflow.add_node("tool_node", tool_node)
workflow.add_node("generation_node", generation_node)
workflow.add_edge(START, "decision_node")
workflow.add_conditional_edges("decision_node", route_after_decision, {"tool_node": "tool_node", "generation_node": "generation_node"})
workflow.add_edge("tool_node", "decision_node")
workflow.add_edge("generation_node", END)
APP = workflow.compile()


def run_agent(user_message: str, chat_history: list = None) -> dict:
    """Runs one user turn through the compiled LangGraph workflow and returns answer + logs."""
    history = list(chat_history) if chat_history else [SystemMessage(content=SYSTEM_PROMPT)]
    history.append(HumanMessage(content=user_message))
    final_state = APP.invoke({"messages": history, "iteration_count": 0, "execution_log": [], "hit_max_iterations": False})
    return {
        "answer": final_state["messages"][-1].text.strip(),
        "iteration_count": final_state["iteration_count"],
        "hit_max_iterations": final_state["hit_max_iterations"],
        "execution_log": final_state["execution_log"],
        "messages": final_state["messages"],
    }
