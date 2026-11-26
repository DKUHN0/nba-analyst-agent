import duckdb

con = duckdb.connect("nba.duckdb", read_only=True)


def show(title, sql):
    """Print a labeled, fully visible result table."""
    print("\n=== " + title + " ===")
    print(con.execute(sql).fetchdf().to_string(index=False))


show("1. TOP 5 SCORERS, 2023-24 (min 50 games)", """
    SELECT player_name, games_played, ppg, rpg, apg, ts_pct
    FROM player_season_stats
    WHERE season = '2023-24' AND season_type = 'Regular Season'
      AND games_played >= 50
    ORDER BY ppg DESC, pts DESC LIMIT 5
""")

show("2. GAMES PER SEASON (expect ~1230)", """
    SELECT season, COUNT(DISTINCT game_id) AS games
    FROM team_game_logs
    GROUP BY season ORDER BY season
""")

show("3. WINS vs LOSSES (must be equal each season)", """
    SELECT season,
           SUM(CASE WHEN wl = 'W' THEN 1 ELSE 0 END) AS wins,
           SUM(CASE WHEN wl = 'L' THEN 1 ELSE 0 END) AS losses
    FROM team_game_logs
    GROUP BY season ORDER BY season
""")

show("4. GAMES PER TEAM (fewest / most in each season)", """
    SELECT season, MIN(g) AS fewest, MAX(g) AS most FROM (
        SELECT season, team_id, COUNT(*) AS g
        FROM team_game_logs GROUP BY season, team_id
    ) GROUP BY season ORDER BY season
""")

show("5. DUPLICATE PLAYER-GAME ROWS (expect none)", """
    SELECT player_id, game_id, COUNT(*) AS n
    FROM player_game_logs
    GROUP BY player_id, game_id
    HAVING COUNT(*) > 1
    LIMIT 10
""")

show("6. GAME_ID LENGTHS (expect only 10)", """
    SELECT LENGTH(game_id) AS id_length, COUNT(*) AS rows
    FROM team_game_logs GROUP BY id_length
""")