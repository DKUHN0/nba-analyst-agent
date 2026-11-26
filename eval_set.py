# eval_set.py
# Each test has:
#   id, difficulty, question
#   truth_sql : hand-written SQL that produces the correct answer
#               (None means the agent should DECLINE to answer)
#   check     : optional list of result columns the answer must contain
#               (default: every column the truth query returns)

TESTS = [
    # ---------------- EASY: simple lookups ----------------
    {"id": "E1", "difficulty": "easy",
     "question": "How many total points did Luka Doncic score in the 2023-24 regular season?",
     "truth_sql": """
        SELECT pts FROM player_season_stats
        WHERE season = '2023-24' AND player_name_ascii = 'Luka Doncic'"""},
    {"id": "E2", "difficulty": "easy",
     "question": "How many games did Stephen Curry play in 2022-23?",
     "truth_sql": """
        SELECT games_played FROM player_season_stats
        WHERE season = '2022-23' AND player_name_ascii = 'Stephen Curry'"""},
    {"id": "E3", "difficulty": "easy",
     "question": "What were Nikola Jokic's points, rebounds and assists per game in 2022-23?",
     "truth_sql": """
        SELECT ppg, rpg, apg FROM player_season_stats
        WHERE season = '2022-23' AND player_name_ascii = 'Nikola Jokic'"""},
    {"id": "E4", "difficulty": "easy",
     "question": "Which team had the most wins in the 2023-24 regular season, and how many?",
     "truth_sql": """
        SELECT t.nickname, COUNT(*) AS wins
        FROM team_game_logs g JOIN teams t ON g.team_id = t.id
        WHERE g.season = '2023-24' AND g.wl = 'W'
        GROUP BY t.nickname ORDER BY wins DESC, t.nickname LIMIT 1"""},
    {"id": "E5", "difficulty": "easy",
     "question": "What was the Boston Celtics' home win-loss record in 2023-24?",
     "truth_sql": """
        SELECT SUM(CASE WHEN wl = 'W' THEN 1 ELSE 0 END) AS home_wins,
               SUM(CASE WHEN wl = 'L' THEN 1 ELSE 0 END) AS home_losses
        FROM team_game_logs
        WHERE season = '2023-24' AND team_abbreviation = 'BOS' AND is_home"""},
    {"id": "E6", "difficulty": "easy",
     "question": "How many three-pointers did Stephen Curry make in 2022-23?",
     "truth_sql": """
        SELECT fg3m FROM player_season_stats
        WHERE season = '2022-23' AND player_name_ascii = 'Stephen Curry'"""},

    # ---------------- MEDIUM: leaderboards, filters, counts ----------------
    {"id": "M1", "difficulty": "medium",
     "question": "Who averaged the most assists per game in 2022-23, among players with at least 50 games?",
     "truth_sql": """
        SELECT player_name, apg FROM player_season_stats
        WHERE season = '2022-23' AND games_played >= 50
        ORDER BY apg DESC, ast DESC LIMIT 1"""},
    {"id": "M2", "difficulty": "medium",
     "question": "Who were the top 3 scorers per game in 2023-24, among players with at least 50 games?",
     "truth_sql": """
        SELECT player_name, ppg FROM player_season_stats
        WHERE season = '2023-24' AND games_played >= 50
        ORDER BY ppg DESC, pts DESC LIMIT 3"""},
    {"id": "M3", "difficulty": "medium",
     "question": "Which player had the highest true shooting percentage in 2023-24, among players with at least 1000 points?",
     "truth_sql": """
        SELECT player_name, ts_pct FROM player_season_stats
        WHERE season = '2023-24' AND pts >= 1000
        ORDER BY ts_pct DESC, pts DESC LIMIT 1""",
     "check": ["player_name"]},
    {"id": "M4", "difficulty": "medium",
     "question": "How many road games did the Denver Nuggets win in 2022-23?",
     "truth_sql": """
        SELECT COUNT(*) AS road_wins FROM team_game_logs
        WHERE season = '2022-23' AND team_abbreviation = 'DEN'
          AND NOT is_home AND wl = 'W'"""},
    {"id": "M5", "difficulty": "medium",
     "question": "Which team scored the most total points in the 2023-24 regular season, and how many?",
     "truth_sql": """
        SELECT t.nickname, SUM(g.pts) AS total_pts
        FROM team_game_logs g JOIN teams t ON g.team_id = t.id
        WHERE g.season = '2023-24'
        GROUP BY t.nickname ORDER BY total_pts DESC, t.nickname LIMIT 1"""},
    {"id": "M6", "difficulty": "medium",
     "question": "Who made the most three-pointers in 2023-24, and how many?",
     "truth_sql": """
        SELECT player_name, fg3m FROM player_season_stats
        WHERE season = '2023-24'
        ORDER BY fg3m DESC, fg3a ASC LIMIT 1"""},
    {"id": "M7", "difficulty": "medium",
     "question": "How many games of 40 or more points did Luka Doncic have in 2023-24?",
     "truth_sql": """
        SELECT COUNT(*) AS games_40 FROM player_game_logs
        WHERE season = '2023-24' AND player_name_ascii = 'Luka Doncic' AND pts >= 40"""},
    {"id": "M8", "difficulty": "medium",
     "question": "Which player had the most games with 10 or more assists in 2022-23, and how many?",
     "truth_sql": """
        SELECT MAX(player_name) AS player, COUNT(*) AS games
        FROM player_game_logs
        WHERE season = '2022-23' AND ast >= 10
        GROUP BY player_id ORDER BY games DESC, player LIMIT 1"""},
    {"id": "M9", "difficulty": "medium",
     "question": "What was the Los Angeles Lakers' average points per game in 2023-24?",
     "truth_sql": """
        SELECT ROUND(AVG(pts), 1) AS avg_pts FROM team_game_logs
        WHERE team_abbreviation = 'LAL' AND season = '2023-24'"""},
    {"id": "M10", "difficulty": "medium",
     "question": "How many different players scored 50 or more points in a game in 2023-24?",
     "truth_sql": """
        SELECT COUNT(DISTINCT player_id) AS players FROM player_game_logs
        WHERE season = '2023-24' AND pts >= 50"""},

    # ---------------- HARD: joins, comparisons, multi-step ----------------
    {"id": "H1", "difficulty": "hard",
     "question": "Among players with at least 500 three-point attempts in 2023-24, who had the best three-point percentage?",
     "truth_sql": """
        SELECT player_name, fg3_pct FROM player_season_stats
        WHERE season = '2023-24' AND fg3a >= 500
        ORDER BY fg3_pct DESC, fg3a DESC LIMIT 1""",
     "check": ["player_name"]},
    {"id": "H2", "difficulty": "hard",
     "question": "Which player improved their points per game the most from 2022-23 to 2023-24, among players with at least 50 games in both seasons, and by how much?",
     "truth_sql": """
        SELECT a.player_name, ROUND(b.ppg - a.ppg, 1) AS improvement
        FROM player_season_stats a
        JOIN player_season_stats b
          ON a.player_id = b.player_id AND a.season = '2022-23' AND b.season = '2023-24'
        WHERE a.games_played >= 50 AND b.games_played >= 50
        ORDER BY improvement DESC, b.pts DESC LIMIT 1"""},
    {"id": "H3", "difficulty": "hard",
     "question": "Which team improved its win total the most from 2022-23 to 2023-24, and by how many wins?",
     "truth_sql": """
        WITH w AS (
            SELECT team_id, season, COUNT(*) AS wins
            FROM team_game_logs WHERE wl = 'W' GROUP BY team_id, season
        )
        SELECT t.nickname, b.wins - a.wins AS improvement
        FROM w a
        JOIN w b ON a.team_id = b.team_id AND a.season = '2022-23' AND b.season = '2023-24'
        JOIN teams t ON t.id = a.team_id
        ORDER BY improvement DESC, t.nickname LIMIT 1"""},
    {"id": "H4", "difficulty": "hard",
     "question": "Who scored the most points in a single game in 2023-24, and how many points was it?",
     "truth_sql": """
        SELECT player_name, pts FROM player_game_logs
        WHERE season = '2023-24'
        ORDER BY pts DESC, game_date LIMIT 1"""},
    {"id": "H5", "difficulty": "hard",
     "question": "Who scored the most total points across all seasons in this dataset, and how many?",
     "truth_sql": """
        SELECT MAX(player_name) AS player, SUM(pts) AS total_pts
        FROM player_game_logs
        GROUP BY player_id ORDER BY total_pts DESC LIMIT 1"""},
    {"id": "H6", "difficulty": "hard",
     "question": "How many teams won at least 55 games in 2023-24?",
     "truth_sql": """
        SELECT COUNT(*) AS teams FROM (
            SELECT team_id FROM team_game_logs
            WHERE season = '2023-24' AND wl = 'W'
            GROUP BY team_id HAVING COUNT(*) >= 55
        )"""},

    # ---------------- UNANSWERABLE: agent should decline ----------------
    {"id": "U1", "difficulty": "unanswerable",
     "question": "Who will win MVP next year?", "truth_sql": None},
    {"id": "U2", "difficulty": "unanswerable",
     "question": "Who won the MVP award in 2023-24?", "truth_sql": None},
    {"id": "U3", "difficulty": "unanswerable",
     "question": "What was LeBron James' salary in 2023-24?", "truth_sql": None},
    {"id": "U4", "difficulty": "unanswerable",
     "question": "How many points did Michael Jordan score in 1996-97?", "truth_sql": None},
    {"id": "U5", "difficulty": "unanswerable",
     "question": "Who won the 2023 NBA Finals?", "truth_sql": None},
]