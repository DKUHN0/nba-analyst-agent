import os
import sys
from pathlib import Path

import anthropic

from tools import get_schema, run_sql

MODEL = "claude-sonnet-5-5"
MAX_STEPS = 8   # the agent may call tools at most 8 times per question

# The client reads your key from the ANTHROPIC_API_KEY environment variable.
client = anthropic.Anthropic()

# Load the data dictionary from the same folder as this file.
# errors="replace" keeps the script from crashing over accented characters.
DICTIONARY = (Path(__file__).parent / "data_dictionary.md").read_text(
    encoding="utf-8", errors="replace"
)

SYSTEM_PROMPT = (
    "You are an NBA data analyst. Answer questions by querying a DuckDB database "
    "using your tools.\n\n"
    "How to work:\n"
    "1. Write SQL based on the data dictionary below. If you are unsure about a "
    "table or column, call get_schema first.\n"
    "2. Run queries with run_sql. If a query returns an error, read the error, "
    "fix your SQL, and try again.\n"
    "3. Base every number in your answer on query results. Never use memory or "
    "outside knowledge for statistics.\n"
    "4. Give a clear, concise answer in plain English. Mention any assumptions "
    "you made (for example, a minimum games filter).\n"
    "5. If the data cannot answer the question, say so plainly.\n\n"
    "DATA DICTIONARY:\n" + DICTIONARY
)

# Tool descriptions. Claude reads these to decide when and how to call each tool.
TOOLS = [
    {
        "name": "get_schema",
        "description": (
            "Show the columns, types, and 3 sample rows of a table. "
            "Leave table_name empty to see all tables."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "One of: teams, players, player_game_logs, "
                                   "team_game_logs, player_season_stats",
                }
            },
            "required": [],
        },
    },
    {
        "name": "run_sql",
        "description": (
            "Run one read-only DuckDB SQL query (SELECT only). "
            "Returns up to 100 rows, or an error message."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "A single SELECT query."}
            },
            "required": ["query"],
        },
    },
]


def execute_tool(name, tool_input):
    """Connect a tool request from Claude to the matching Python function."""
    if name == "get_schema":
        return get_schema(tool_input.get("table_name"))
    if name == "run_sql":
        return run_sql(tool_input["query"])
    return "Unknown tool: " + name


def ask(question):
    """Answer one question. Returns the answer, the SQL used, and the step count."""
    messages = [{"role": "user", "content": question}]
    queries = []

    for step in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # If Claude is not asking for a tool, it is done: return its answer.
        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            return {"answer": answer, "queries": queries, "steps": step + 1}

        # Otherwise: save Claude's turn, run the tools it asked for, and send
        # the results back so it can continue.
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                if block.name == "run_sql":
                    queries.append(block.input.get("query", ""))
                output = execute_tool(block.name, block.input)
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    }
                )
        messages.append({"role": "user", "content": results})

    return {
        "answer": "I could not finish answering within the step limit.",
        "queries": queries,
        "steps": MAX_STEPS,
    }


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set. Redo the setx step and open a new PowerShell window.")
        sys.exit(1)

    print("NBA analyst ready. Type a question, or 'quit' to exit.")
    while True:
        q = input("\nYou: ").strip()
        if not q:
            continue
        if q.lower() in ("quit", "exit"):
            break
        result = ask(q)
        print("\nSQL used:")
        for sql in result["queries"]:
            print(sql.strip())
            print("---")
        print("Analyst:", result["answer"])