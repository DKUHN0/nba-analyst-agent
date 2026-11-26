# NBA Analyst Agent

A "talk to your data" agent that answers plain-English questions about NBA stats. You ask a question, the agent looks up the database schema, writes and runs its own SQL against a local DuckDB database, and replies with the answer.

```
You: Who led the league in points per game?
Agent: (inspects the schema → writes a SQL query → runs it → answers)
```

## What it handles well

- **Player lookups**: a player's stats, season by season or in total
- **Leaderboards**: top scorers, rebounders, assist leaders, and other rankings
- **Team stats**: team records and per-team totals and averages

## How it works

1. **Data loading** (`load_data.py`): pulls official stats from NBA.com using the [`nba_api`](https://github.com/swar/nba_api) Python package and loads them into a local DuckDB database (`nba.duckdb`).
2. **Tools** (`tools.py`): gives the agent two tools:
   - `get_schema`: shows the tables and columns so the agent knows what data exists
   - `run_sql`: runs a SQL query and returns the results
3. **Agent** (`agent.py`): uses Claude (Anthropic API) with tool use. The model decides which tool to call, writes SQL, reads the results, and writes the final answer.
4. **Data dictionary** (`data_dictionary.md`): documents every table and column.

## Evaluation

I built a 27-question test set (`eval_set.py`) and an automated grader (`eval_agent.py`) to measure accuracy.

| Run | Score |
|-----|-------|
| First eval | **25 / 27 (93%)** |

Both misses were problems with the answer checker, not wrong answers from the agent. Results from each run are saved in `results/`.

**Next steps:** add harder questions (multi-table joins, edge cases) and rerun several times to measure how consistent the agent is.

## Tech stack

Python · DuckDB · SQL · nba_api (NBA.com data) · Anthropic Claude API (tool use)

## Running it yourself

1. **Install the packages**
   ```bash
   pip install anthropic duckdb nba_api
   ```
2. **Set your Anthropic API key** (PowerShell)
   ```powershell
   $env:ANTHROPIC_API_KEY = "your-key-here"
   ```
3. **Build the database** (downloads the data from NBA.com, so you need an internet connection)
   ```bash
   python load_data.py
   ```
4. **Run the agent**
   ```bash
   python agent.py
   ```
5. **Run the evals** (optional)
   ```bash
   python eval_agent.py
   ```

`check.py` and `check_schema.py` are validation scripts that confirm the data loaded correctly.

## Project structure

```
agent.py            # the agent loop (Claude + tool use)
tools.py            # get_schema and run_sql tools
load_data.py        # builds nba.duckdb from the raw data
data_dictionary.md  # documents the tables and columns
eval_set.py         # 27 test questions with expected answers
eval_agent.py       # runs the test set and scores the agent
check.py            # data validation checks
check_schema.py     # schema validation
results/            # saved eval results
```

## Author

Dillon, Data Science (Economics concentration) at Colorado State University
