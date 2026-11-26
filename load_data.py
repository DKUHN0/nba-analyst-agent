"""
load_data.py -- Phase 1 of the NBA Analyst Agent

What this script does:
  1. Downloads NBA data from NBA.com through the `nba_api` package
  2. Caches the raw downloads to disk so you never re-download by accident
  3. Cleans the data (types, names, home/away, etc.)
  4. Loads everything into a DuckDB database file (nba.duckdb)
  5. Creates a `player_season_stats` view with correctly computed averages
  6. Runs sanity checks

Setup:   pip install nba_api pandas duckdb
Run:     python load_data.py      (run it locally; NBA.com often blocks cloud servers)
"""

import time
import unicodedata
from pathlib import Path

import duckdb
import pandas as pd
from nba_api.stats.endpoints import leaguegamelog
from nba_api.stats.static import players, teams

# ----------------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------------
# Seasons look like "2023-24". This builds 2016-17 through 2025-26 (10 seasons).
SEASONS = [f"{y}-{str(y + 1)[-2:]}" for y in range(2016, 2026)]

# Start with the regular season only. Add "Playoffs" later if you want it;
# the season_type column keeps the two from ever being mixed up.
SEASON_TYPES = ["Regular Season"]

RAW_DIR = Path("data/raw")
DB_PATH = "nba.duckdb"
RAW_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def to_ascii(name: str) -> str:
    """'Luka Dončić' -> 'Luka Doncic'.

    Users will type names without accents. Storing an accent-free copy lets
    the agent match names with a simple WHERE clause.
    """
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()


def fetch_game_logs(season: str, kind: str, season_type: str) -> pd.DataFrame:
    """Download one season of game logs. kind: 'P' = player rows, 'T' = team rows.

    Results are cached as CSV in data/raw/, so if the script crashes halfway
    you resume where you left off instead of hitting the API again.
    """
    cache = RAW_DIR / f"{kind}_{season}_{season_type.replace(' ', '_')}.csv"
    if cache.exists():
        # GAME_ID looks like '0022300001'. Read it as text or pandas will
        # turn it into the number 22300001 and drop the leading zeros.
        return pd.read_csv(cache, dtype={"GAME_ID": str})

    print(f"  downloading {kind} logs for {season} ({season_type})...")
    log = leaguegamelog.LeagueGameLog(
        season=season,
        player_or_team_abbreviation=kind,
        season_type_all_star=season_type,
        timeout=60,
    )
    df = log.get_data_frames()[0]
    df["SEASON"] = season  # the API's own SEASON_ID is cryptic ('22023'), so add ours
    df.to_csv(cache, index=False)
    time.sleep(2)  # be polite; hammering the API can get you temporarily blocked
    return df


def clean_game_logs(df: pd.DataFrame, season_type: str) -> pd.DataFrame:
    """Shared cleaning for both player and team game logs."""
    df = df.copy()
    df.columns = df.columns.str.lower()  # SQL is easier with lowercase names
    df["game_date"] = pd.to_datetime(df["game_date"])
    df["season_type"] = season_type

    # MATCHUP looks like 'LAL vs. BOS' (home game) or 'LAL @ BOS' (away game).
    # Turning that text into real columns makes questions like
    # "best home record" easy to answer with SQL.
    df["is_home"] = df["matchup"].str.contains("vs.", regex=False)
    df["opponent"] = df["matchup"].str.split().str[-1]

    df = df.drop(columns=["video_available"], errors="ignore")  # useless for us
    return df


# ----------------------------------------------------------------------------
# MAIN PIPELINE
# ----------------------------------------------------------------------------
def main():
    # --- 1. Static tables (teams, players): no network needed ----------------
    teams_df = pd.DataFrame(teams.get_teams())
    players_df = pd.DataFrame(players.get_players())
    players_df["full_name_ascii"] = players_df["full_name"].map(to_ascii)

    # --- 2. Game logs: the big tables ------------------------------------------
    player_frames, team_frames = [], []
    for season in SEASONS:
        for season_type in SEASON_TYPES:
            print(f"{season} / {season_type}")
            p = fetch_game_logs(season, "P", season_type)
            t = fetch_game_logs(season, "T", season_type)
            player_frames.append(clean_game_logs(p, season_type))
            team_frames.append(clean_game_logs(t, season_type))

    player_logs = pd.concat(player_frames, ignore_index=True)
    team_logs = pd.concat(team_frames, ignore_index=True)

    # Minutes: the API can return null for some rows. Treat as 0 minutes played.
    player_logs["min"] = pd.to_numeric(player_logs["min"], errors="coerce").fillna(0)
    # NOTE: fg_pct, fg3_pct, ft_pct are null when attempts = 0. We leave them
    # null on purpose: "0 of 0" is not 0%. The agent should know that.
    player_logs["player_name_ascii"] = player_logs["player_name"].map(to_ascii)

    # --- 3. Load into DuckDB ----------------------------------------------------
    con = duckdb.connect(DB_PATH)
    for name, df in [
        ("teams", teams_df),
        ("players", players_df),
        ("player_game_logs", player_logs),
        ("team_game_logs", team_logs),
    ]:
        con.execute(f"DROP TABLE IF EXISTS {name}")
        con.register("tmp_df", df)  # lets SQL see the pandas DataFrame
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
        print(f"loaded {name}: {len(df):,} rows")

    # --- 4. The season stats view -----------------------------------------------
    # IMPORTANT: season percentages must be computed from SUMS, not by averaging
    # each game's percentage. A 1-for-1 night and a 10-for-20 night are not
    # equally important. Doing it here means the agent can't get it wrong.
    # Grouping by player_id (not name) also handles players traded mid-season:
    # their stats are combined across teams.
    con.execute("""
        CREATE OR REPLACE VIEW player_season_stats AS
        SELECT
            season,
            season_type,
            player_id,
            MAX(player_name)        AS player_name,
            MAX(player_name_ascii)  AS player_name_ascii,
            COUNT(*)                AS games_played,
            SUM(min)                AS minutes,
            SUM(pts)                AS pts,
            SUM(reb)                AS reb,
            SUM(ast)                AS ast,
            SUM(stl)                AS stl,
            SUM(blk)                AS blk,
            SUM(tov)                AS tov,
            SUM(fgm) AS fgm, SUM(fga) AS fga,
            SUM(fg3m) AS fg3m, SUM(fg3a) AS fg3a,
            SUM(ftm) AS ftm, SUM(fta) AS fta,
            ROUND(SUM(pts) * 1.0 / COUNT(*), 1) AS ppg,
            ROUND(SUM(reb) * 1.0 / COUNT(*), 1) AS rpg,
            ROUND(SUM(ast) * 1.0 / COUNT(*), 1) AS apg,
            ROUND(SUM(fgm)  * 1.0 / NULLIF(SUM(fga),  0), 3) AS fg_pct,
            ROUND(SUM(fg3m) * 1.0 / NULLIF(SUM(fg3a), 0), 3) AS fg3_pct,
            ROUND(SUM(ftm)  * 1.0 / NULLIF(SUM(fta),  0), 3) AS ft_pct,
            -- True shooting % = points / (2 * (FGA + 0.44 * FTA))
            ROUND(SUM(pts) * 1.0 /
                  NULLIF(2 * (SUM(fga) + 0.44 * SUM(fta)), 0), 3) AS ts_pct
        FROM player_game_logs
        GROUP BY season, season_type, player_id
    """)

    # --- 5. Sanity checks ---------------------------------------------------------
    print("\n--- SANITY CHECKS ---")
    print(con.execute("""
        SELECT season, COUNT(DISTINCT game_id) AS games
        FROM team_game_logs GROUP BY season ORDER BY season
    """).fetchdf())

    latest = SEASONS[-1]
    print(f"\nTop 5 scorers in {latest} (min 50 games):")
    print(con.execute(f"""
        SELECT player_name, games_played, ppg, ts_pct
        FROM player_season_stats
        WHERE season = '{latest}' AND season_type = 'Regular Season'
          AND games_played >= 50
        ORDER BY ppg DESC LIMIT 5
    """).fetchdf())

    con.close()
    print("\nDone. Database written to", DB_PATH)


if __name__ == "__main__":
    main()
