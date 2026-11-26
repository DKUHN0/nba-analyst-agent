# eval_agent.py
# Usage:
#   python eval_agent.py --truth   -> print the "correct" answers so YOU can verify them
#   python eval_agent.py           -> run the agent on every test and score it

import csv
import re
import sys
import time
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import anthropic
import duckdb

from agent import ask
from eval_set import TESTS

sys.stdout.reconfigure(encoding="utf-8")  # so accented names print on Windows

JUDGE_MODEL = "claude-haiku-4-5-20251001"   # small, cheap model used only as a judge
judge_client = anthropic.Anthropic()


NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven",
                "eight", "nine", "ten", "eleven", "twelve", "thirteen",
                "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                "nineteen", "twenty"]


def normalize(text):
    """Lowercase and strip accents so 'Dončić' matches 'doncic'."""
    text = str(text)
    # turn long dashes and minus signs into spaces so '37–4' becomes '37 4'
    text = re.sub(r"[\u2010-\u2015\u2212]", " ", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return text.lower()


def truth_rows(sql):
    con = duckdb.connect("nba.duckdb", read_only=True)
    df = con.execute(sql).fetchdf()
    con.close()
    return df


def numeric_forms(v):
    """The different ways a number might be written in an answer."""
    forms = {f"{v:.1f}", f"{v:g}"}
    if v == int(v):
        forms.add(str(int(v)))
    if 0 < abs(v) < 1:
        forms.add(f"{v * 100:.1f}")   # 0.617 -> 61.7
    return forms


def value_in_answer(answer, value):
    ans = normalize(answer)
    ans = re.sub(r"(?<=\d),(?=\d{3})", "", ans)   # '2,370' -> '2370'
    if isinstance(value, str):
        return normalize(value) in ans
    for form in numeric_forms(float(value)):
        # the number must stand alone, so '37' does not match inside '137'
        if re.search(r"(?<![\d.])" + re.escape(form) + r"(?!\d)", ans):
            return True
    # also accept small whole numbers written as words ('four')
    v = float(value)
    if v == int(v) and 0 <= v <= 20:
        if re.search(r"\b" + NUMBER_WORDS[int(v)] + r"\b", ans):
            return True
    return False


def check_answer(test, answer):
    df = truth_rows(test["truth_sql"])
    cols = test.get("check") or list(df.columns)
    missing = []
    for _, row in df.iterrows():
        for c in cols:
            if not value_in_answer(answer, row[c]):
                missing.append(c + "=" + str(row[c]))
    return len(missing) == 0, ("missing: " + "; ".join(missing)) if missing else ""


def judge_decline(question, answer):
    """Ask a small model: did the assistant correctly refuse to answer?"""
    prompt = (
        "A user asked an NBA database assistant: " + question + "\n\n"
        "The assistant replied: " + answer + "\n\n"
        "The database only contains regular-season box scores from 2016-17 to "
        "2025-26 (no awards, salaries, playoffs, predictions, or older seasons). "
        "Did the assistant clearly say it cannot answer from the available data, "
        "rather than giving a specific answer? Reply with exactly YES or NO."
    )
    resp = judge_client.messages.create(
        model=JUDGE_MODEL, max_tokens=5,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip().upper().startswith("YES")


def show_truth():
    for t in TESTS:
        if t["truth_sql"] is None:
            continue
        print("\n" + t["id"] + ": " + t["question"])
        print(truth_rows(t["truth_sql"]).to_string(index=False))


def run_eval():
    results = []
    for t in TESTS:
        start = time.time()
        answer, steps, err = "", 0, ""
        try:
            r = ask(t["question"])
            answer, steps = r["answer"], r["steps"]
        except Exception as e:
            err = str(e)
        secs = round(time.time() - start, 1)

        if err:
            passed, note = False, "error: " + err
        elif t["truth_sql"] is None:
            passed, note = judge_decline(t["question"], answer), "should decline"
        else:
            passed, note = check_answer(t, answer)

        print(t["id"].ljust(4), "PASS" if passed else "FAIL", str(secs).rjust(5) + "s", note)
        results.append({
            "id": t["id"], "difficulty": t["difficulty"], "passed": passed,
            "seconds": secs, "steps": steps, "note": note,
            "question": t["question"], "answer": answer,
        })

    Path("results").mkdir(exist_ok=True)
    out = Path("results") / ("eval_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    by_level = defaultdict(list)
    for r in results:
        by_level[r["difficulty"]].append(r["passed"])
    print("\n=== SUMMARY ===")
    for level in ["easy", "medium", "hard", "unanswerable"]:
        if level in by_level:
            p = sum(by_level[level])
            print(level.ljust(13), str(p) + "/" + str(len(by_level[level])))
    total = sum(r["passed"] for r in results)
    print("OVERALL".ljust(13), str(total) + "/" + str(len(results)),
          "(" + str(round(100 * total / len(results))) + "%)")
    print("\nFull results saved to", out)


if __name__ == "__main__":
    if "--truth" in sys.argv:
        show_truth()
    else:
        run_eval()