"""
Fetch ARCL league standings and schedule for playoff/ranking predictions.

Given a league_id and season_id, fetches:
  - DivHome.aspx   -> division/group standings tables
  - LeagueSchedule.aspx -> full match schedule (completed results + remaining fixtures)

Saves the raw HTML plus a generic per-table CSV dump, since arcl.org's exact
markup hasn't been inspected here (network access to arcl.org is blocked in
this environment). Run this from a machine that can reach arcl.org, then
share the CSVs/HTML back for analysis.

Usage:
    python fetch_arcl_league.py --league_id 10 --season_id 70
"""
import argparse
import csv
import re
import subprocess

BASE_URL = "https://arcl.org/Pages/UI"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def fetch_url(url):
    result = subprocess.run(
        ["curl", "-s", "-L", "-H", f"User-Agent: {USER_AGENT}", url],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        raise Exception(f"curl failed: {result.stderr}")
    return result.stdout


def extract_tables(html):
    """Generic HTML table extractor: returns a list of tables, each a list of rows (list of cell strings)."""
    tables = []
    for table_html in re.findall(r"<table[^>]*>(.*?)</table>", html, re.DOTALL | re.IGNORECASE):
        rows = []
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.DOTALL | re.IGNORECASE):
            cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.DOTALL | re.IGNORECASE)
            clean_cells = []
            for c in cells:
                clean = re.sub(r"<[^>]+>", " ", c)
                clean = clean.replace("&nbsp;", " ").replace("&amp;", "&")
                clean = re.sub(r"\s+", " ", clean).strip()
                clean_cells.append(clean)
            if clean_cells:
                rows.append(clean_cells)
        if rows:
            tables.append(rows)
    return tables


def save_tables_csv(tables, prefix):
    paths = []
    for i, rows in enumerate(tables):
        path = f"{prefix}_table_{i}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description="Fetch ARCL league standings + schedule")
    parser.add_argument("--league_id", default="10")
    parser.add_argument("--season_id", default="70")
    args = parser.parse_args()

    standings_url = f"{BASE_URL}/DivHome.aspx?league_id={args.league_id}&season_id={args.season_id}"
    schedule_url = f"{BASE_URL}/LeagueSchedule.aspx?league_id={args.league_id}&season_id={args.season_id}"

    print(f"Fetching standings: {standings_url}")
    standings_html = fetch_url(standings_url)
    with open("arcl_standings.html", "w", encoding="utf-8") as f:
        f.write(standings_html)

    print(f"Fetching schedule: {schedule_url}")
    schedule_html = fetch_url(schedule_url)
    with open("arcl_schedule.html", "w", encoding="utf-8") as f:
        f.write(schedule_html)

    standings_tables = extract_tables(standings_html)
    schedule_tables = extract_tables(schedule_html)

    print(f"Found {len(standings_tables)} table(s) on standings page")
    print(f"Found {len(schedule_tables)} table(s) on schedule page")

    standings_paths = save_tables_csv(standings_tables, "arcl_standings")
    schedule_paths = save_tables_csv(schedule_tables, "arcl_schedule")

    print("\nSaved raw HTML: arcl_standings.html, arcl_schedule.html")
    print(f"Saved standings CSVs: {', '.join(standings_paths) or '(none found)'}")
    print(f"Saved schedule CSVs: {', '.join(schedule_paths) or '(none found)'}")
    print("\nShare these files (or their contents) back for playoff/ranking analysis.")


if __name__ == "__main__":
    main()
