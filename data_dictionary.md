\# NBA Database: Data Dictionary



Database engine: DuckDB (SQL dialect similar to PostgreSQL).

Coverage: NBA regular seasons 2016-17 through 2025-26. Playoffs are NOT loaded.

Seasons are text in the form '2023-24' (the season that starts in 2023).



\## Tables



\### teams

One row per NBA franchise (30 rows).

\- id: unique team ID (join to team\_id in the game log tables)

\- full\_name: e.g. 'Los Angeles Lakers'

\- abbreviation: e.g. 'LAL'

\- nickname: e.g. 'Lakers'

\- city, state: team location

\- year\_founded: year the franchise was founded



\### players

One row per player who has appeared in the NBA, including historical players.

\- id: unique player ID (join to player\_id in player\_game\_logs)

\- full\_name: e.g. 'Luka Dončić' (may contain accents)

\- full\_name\_ascii: same name without accents, e.g. 'Luka Doncic'

\- first\_name, last\_name

\- is\_active: true if currently active



\### player\_game\_logs

One row per player per game they played (players who did not play have no row).

\- season: e.g. '2023-24'

\- season\_type: always 'Regular Season' in the current data

\- season\_id: internal NBA.com code like '22023'. Ignore it and use season instead.

\- game\_id: unique game ID (text, 10 characters)

\- game\_date: date of the game

\- player\_id, player\_name, player\_name\_ascii: player identity (ascii version has no accents)

\- team\_id, team\_abbreviation, team\_name: the team the player played for in that game

\- matchup: text like 'LAL vs. BOS' (home) or 'LAL @ BOS' (away)

\- is\_home: true if the player's team was at home

\- opponent: opponent team abbreviation, e.g. 'BOS'

\- wl: 'W' or 'L' for the player's team

\- min: minutes played

\- pts: points

\- reb, oreb, dreb: total, offensive, defensive rebounds

\- ast: assists

\- stl: steals

\- blk: blocks

\- tov: turnovers

\- pf: personal fouls

\- fgm, fga, fg\_pct: field goals made, attempted, percentage

\- fg3m, fg3a, fg3\_pct: three-pointers made, attempted, percentage

\- ftm, fta, ft\_pct: free throws made, attempted, percentage

\- plus\_minus: team point margin while the player was on the court

\- fantasy\_pts: NBA.com fantasy points



\### team\_game\_logs

One row per team per game (two rows per game, one for each team).

\- Same columns as player\_game\_logs for team totals (pts, reb, ast, fgm, fga,

&#x20; fg3m, fg3a, ftm, fta, tov, stl, blk, pf, plus\_minus, wl, matchup, is\_home,

&#x20; opponent, season, season\_type, game\_id, game\_date, team\_id,

&#x20; team\_abbreviation, team\_name), but there are no player columns.

&#x20; Also has min, oreb, dreb, reb, fg\_pct, fg3\_pct, ft\_pct. It has no fantasy\_pts column.

&#x20; season\_id is an internal code. Ignore it and use season instead.

\## View (use this for season totals and averages)



\### player\_season\_stats

One row per player per season. Already computed correctly; PREFER THIS VIEW over

aggregating player\_game\_logs yourself for season-level questions.

\- season, season\_type, player\_id, player\_name, player\_name\_ascii

\- games\_played: number of games played

\- minutes, pts, reb, ast, stl, blk, tov: season totals

\- fgm, fga, fg3m, fg3a, ftm, fta: season totals

\- ppg, rpg, apg: points, rebounds, assists per game

\- fg\_pct, fg3\_pct, ft\_pct: season shooting percentages (as decimals, e.g. 0.475)

\- ts\_pct: true shooting percentage = pts / (2 \* (fga + 0.44 \* fta))

Players traded mid-season appear once, with stats combined across teams.



\## Rules and conventions



1\. Percentages are decimals between 0 and 1, not 0 to 100.

2\. Season percentages must be computed from sums (makes divided by attempts),

&#x20;  never by averaging per-game percentages. The view already does this.

3\. fg\_pct, fg3\_pct, ft\_pct are NULL when attempts are 0. NULL does not mean 0%.

4\. Leaderboard questions ("who led the league in...") need a minimum games

&#x20;  filter so players with tiny samples do not dominate. Use games\_played >= 50

&#x20;  for per-game stats unless the user specifies otherwise, and say so in the answer.

&#x20;  For percentages, also require a sensible minimum number of attempts.

5\. Always add a tiebreaker when using ORDER BY ... LIMIT, for example

&#x20;  ORDER BY ppg DESC, pts DESC, so results are the same on every run.

6\. To find a player by name, match on player\_name\_ascii with ILIKE and no accents,

&#x20;  for example WHERE player\_name\_ascii ILIKE '%doncic%'.

7\. A team's win-loss record comes from team\_game\_logs: count rows where wl = 'W'.

8\. Home games are rows where is\_home is true.

9\. If the data cannot answer a question (predictions, playoffs, seasons before

&#x20;  2016-17, injuries, salaries, draft info, awards like MVP), say so clearly.

&#x20;  Do not guess or use outside knowledge to fill in numbers.

