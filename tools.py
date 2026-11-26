import re
import threading

import duckdb

DB_PATH = "nba.duckdb"
MAX_ROWS = 100          # never send more than this many rows back to the agent
TIMEOUT_SECONDS = 10    # cancel any query that runs longer than this

TABLES = ["teams", "players", "player_game_logs",
          "team_game_logs", "player_season_stats"]

# Words that should never appear in a read-only analytics query.
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|copy|pragma|"
    r"install|load|export|call|set)\b",
    re.IGNORECASE,
)


def _connect():
    # read_only=True is the real protection: even if every check below failed,
    # DuckDB itself would refuse to change the database.
    return duckdb.connect(DB_PATH, read_only=True)


def get_schema(table_name=None):
    """Return column names/types and 3 sample rows for one table, or all tables."""
    names = [table_name] if table_name else TABLES
    con = _connect()
    parts = []
    for name in names:
        # Only allow known table names so nothing else can be slipped into the SQL.
        if name not in TABLES:
            parts.append("Unknown table: " + str(name) + ". Valid tables: " + ", ".join(TABLES))
            continue
        cols = con.execute("DESCRIBE " + name).fetchdf()[["column_name", "column_type"]]
        sample = con.execute("SELECT * FROM " + name + " LIMIT 3").fetchdf()
        parts.append(
            "TABLE " + name + "\nColumns:\n" + cols.to_string(index=False)
            + "\nSample rows:\n" + sample.to_string(index=False)
        )
    con.close()
    return "\n\n".join(parts)


def run_sql(query):
    """Run one read-only SQL query. Returns results (or an error message) as text."""
    q = query.strip().rstrip(";")

    # Guardrail 1: must start with SELECT (or WITH, for CTEs).
    if not re.match(r"^(select|with)\b", q, re.IGNORECASE):
        return "Error: only SELECT queries are allowed."
    # Guardrail 2: exactly one statement.
    if ";" in q:
        return "Error: only one statement is allowed."
    # Guardrail 3: no write or system keywords.
    if FORBIDDEN.search(q):
        return "Error: query contains a forbidden keyword."

    con = _connect()
    # Guardrail 4: a timer cancels the query if it runs too long.
    timer = threading.Timer(TIMEOUT_SECONDS, con.interrupt)
    timer.start()
    try:
        df = con.execute(q).fetchdf()
    except Exception as e:
        # Returning the error as text lets the agent read it and fix its own SQL.
        return "SQL error: " + str(e)
    finally:
        timer.cancel()
        con.close()

    if len(df) == 0:
        return "Query ran successfully but returned 0 rows."
    text = df.head(MAX_ROWS).to_string(index=False)
    # Guardrail 5: cap the rows so a huge result can't flood the agent.
    if len(df) > MAX_ROWS:
        text += "\n(showing first " + str(MAX_ROWS) + " of " + str(len(df)) + " rows)"
    return text


# This block only runs when you type "python tools.py". It does not run when
# another file imports these functions, so it's safe to keep as a self-test.
if __name__ == "__main__":
    print("--- 1. get_schema('teams') ---")
    print(get_schema("teams"))

    print("\n--- 2. a normal query ---")
    print(run_sql("""
        SELECT player_name, games_played, ppg
        FROM player_season_stats
        WHERE season = '2023-24' AND games_played >= 50
        ORDER BY ppg DESC, pts DESC LIMIT 3
    """))

    print("\n--- 3. blocked: not a SELECT ---")
    print(run_sql("DROP TABLE teams"))

    print("\n--- 4. blocked: two statements ---")
    print(run_sql("SELECT 1; DROP TABLE teams"))

    print("\n--- 5. SQL mistake (agent should see this error) ---")
    print(run_sql("SELECT * FROM nope"))