"""
Phase 2 - Interactive CLI Chat Interface
Supports multi-turn conversation (so users can reply to clarifying questions),
prints every iteration's execution log in the terminal, and saves session turns
to logs/session_log.json.
"""

import json
import os
from datetime import datetime
from agent.graph import run_agent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
SESSION_LOG_PATH = os.path.join(LOG_DIR, "session_log.json")


def print_execution_log(execution_log: list, total_iterations: int, hit_max: bool):
    """Displays each LangGraph step clearly in the terminal."""
    print(f"\n--- Agent Execution Trace (Tool Iterations Used: {total_iterations}/5) ---")
    for step in execution_log:
        print(f"  [Iter {step['iteration']}] Action   : {step['action']}")
        print(f"           Reasoning: {step['reasoning']}")
        if step["tool_name"]:
            print(f"           Tool     : {step['tool_name']}")
            print(f"           Input    : {json.dumps(step['tool_input'])}")
            out_preview = str(step["tool_output"])
            if len(out_preview) > 220:
                out_preview = out_preview[:220] + "..."
            print(f"           Output   : {out_preview}")
    if hit_max:
        print("  [!] Note: Maximum of 5 iterations reached; partial grounded answer generated.")
    print("------------------------------------------------------------")


def save_session_log(session_turns: list):
    """Saves all conversation turns and tool traces to logs/session_log.json."""
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(SESSION_LOG_PATH, mode="w", encoding="utf-8") as f:
        json.dump(session_turns, f, indent=2, ensure_ascii=False)


def main():
    print("============================================================")
    print("  Sales Forecasting Assistant (LangGraph + Gemini + 3 Tools)")
    print("  Commands: 'reset' to clear chat memory | 'exit' to quit")
    print("============================================================")

    chat_history = None
    session_turns = []
    turn_number = 0

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting chat. Goodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit"):
            print("Session saved to logs/session_log.json. Goodbye!")
            break

        if user_input.lower() == "reset":
            chat_history = None
            print("Conversation memory cleared.")
            continue

        try:
            result = run_agent(user_input, chat_history=chat_history)
            chat_history = result["messages"]
            turn_number += 1

            print_execution_log(
                result["execution_log"],
                result["iteration_count"],
                result["hit_max_iterations"],
            )
            print(f"\nAssistant:\n{result['answer']}")

            session_turns.append({
                "turn": turn_number,
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "user_message": user_input,
                "iteration_count": result["iteration_count"],
                "hit_max_iterations": result["hit_max_iterations"],
                "execution_log": result["execution_log"],
                "assistant_answer": result["answer"],
            })
            save_session_log(session_turns)

        except Exception as e:
            print(f"\n[Error] Agent turn failed safely without crashing: {e}")


if __name__ == "__main__":
    main()
