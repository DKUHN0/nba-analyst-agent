import duckdb

con = duckdb.connect("nba.duckdb", read_only=True)

for table in ["teams", "players", "player_game_logs", "team_game_logs", "player_season_stats"]:
    cols = con.execute(f"DESCRIBE {table}").fetchdf()["column_name"].tolist()
    print("\n" + table + ":")
    print(", ".join(cols))