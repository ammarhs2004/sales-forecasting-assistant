"""
Phase 2 - Automated Rubric Demo Tests
Runs 4 required test scenarios through the LangGraph agent and writes
formatted test logs (iteration trace + tool JSON + final answer) to logs/test_logs.md.
"""

import json
import os
import time
from datetime import datetime
from agent.graph import run_agent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
TEST_LOG_MD = os.path.join(LOG_DIR, "test_logs.md")

DEMO_TESTS = [
    {
        "title": "Test 1: Single-Tool Early Stop (ChromaDB Policy Question)",
        "rubric_goal": "Answers a policy question in 1 tool call via ChromaDB and stops early without running 5 fixed calls.",
        "prompt": (
            "According to our discount approval rules, what approval is required for discounts "
            "above 25% like CLEARANCE30, and what is the minimum post-discount gross margin for Beverages?"
        ),
    },
    {
        "title": "Test 2: Multi-Tool Chaining & Scenario Comparison (Neo4j + ChromaDB + ML)",
        "rubric_goal": "Looks up P01 and S02 promotions/price in Neo4j, checks promo rules in ChromaDB, and compares ML sales forecasts with vs. without promotion.",
        "prompt": (
            "For product P01 at store S02 in month 6 (not a holiday): look up P01's base price and "
            "eligible promotions in Neo4j, check S02's active promotions in Neo4j, verify the promo "
            "rules in ChromaDB, and compare the predicted sales revenue with no promotion versus with "
            "the highest-discount active promotion at S02."
        ),
    },
    {
        "title": "Test 3: Missing Information Handling (Clarifying Question)",
        "rubric_goal": "Detects missing store/product/price inputs and asks the user instead of inventing values.",
        "prompt": "Predict sales for next month.",
    },
    {
        "title": "Test 4: Invalid Input & Tool Error Handling (Nonexistent Store S999)",
        "rubric_goal": "Calls tool with invalid store S999, receives structured JSON error, and responds gracefully without crashing.",
        "prompt": (
            "Check store S999 in the retail graph and predict month 7 sales for product P01 "
            "at store S999 with price 1200 and no promotion."
        ),
    },
]


def format_test_markdown(test_case: dict, result: dict) -> str:
    """Formats a single test case execution trace and grounded response as Markdown."""
    lines = [
        f"## {test_case['title']}",
        f"- **Rubric Requirement:** {test_case['rubric_goal']}",
        f"- **User Prompt:** `{test_case['prompt']}`",
        f"- **Tool Iterations Used:** `{result['iteration_count']} / 5` (Hit Max Cap: `{result['hit_max_iterations']}`)",
        "",
        "### Iteration Log",
    ]

    for step in result["execution_log"]:
        lines.append(f"- **Iteration {step['iteration']} (`{step['action']}`)**")
        lines.append(f"  - Reasoning: {step['reasoning']}")
        if step["tool_name"]:
            lines.append(f"  - Tool Selected: `{step['tool_name']}`")
            lines.append(f"  - Tool Input: `{json.dumps(step['tool_input'])}`")
            lines.append(f"  - Tool Output: `{step['tool_output']}`")

    lines.extend([
        "",
        "### Final Agent Response",
        result["answer"],
        "",
        "---",
        "",
    ])
    return "\n".join(lines)


def run_demo_suite():
    os.makedirs(LOG_DIR, exist_ok=True)
    md_sections = [
        "# Sales Forecasting Assistant — Phase 2 Automated Test Logs",
        f"_Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_",
        "",
        "---",
        "",
    ]

    for idx, test_case in enumerate(DEMO_TESTS, start=1):
        print(f"\n============================================================")
        print(f"Running {test_case['title']}...")
        print(f"Prompt: {test_case['prompt']}")

        result = run_agent(test_case["prompt"])
        print(f"Iterations Used: {result['iteration_count']}/5")
        print(f"Answer:\n{result['answer']}")

        md_sections.append(format_test_markdown(test_case, result))

        # Brief pause between tests to respect Google AI Studio free-tier RPM limits
        if idx < len(DEMO_TESTS):
            time.sleep(4)

    with open(TEST_LOG_MD, mode="w", encoding="utf-8") as f:
        f.write("\n".join(md_sections))

    print(f"\nSaved complete formatted test logs -> {TEST_LOG_MD}")


if __name__ == "__main__":
    run_demo_suite()
