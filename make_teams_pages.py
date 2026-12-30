#!/usr/bin/env python3
"""Build the men's and women's Teams pages: every team by conference, with records and seeds.

Usage: ./make_teams_pages.py

Reads the team files and projected seeds that scraper.py saves, so run it after the brackets.
"""
import glob
import html
import json
import os
import re
from datetime import date

from builder import Builder

YEAR = "2027"

# name in data/, output page, team page folder, title
PAGES = [
    ("men", "menteams.html", "team_pages", "Men's Teams"),
    ("women", "womenteams.html", "team_pagesw", "Women's Teams"),
]

STYLE = """
    .conference_links { font-family: Arial; text-align: center; margin: 0 20px 10px; line-height: 1.8; }
    .conference_links a { margin: 0 8px; white-space: nowrap; }
    .conference_grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 30px;
        align-items: start; margin: 0 20px; font-family: Arial; }
    .conference_box { overflow-x: auto; }
    .conference_box h3 { margin-bottom: 6px; }
    .teams_table { border-collapse: collapse; width: 100%; }
    .teams_table th { text-align: left; }
    .teams_table th, .teams_table td { padding: 3px 6px; border-bottom: 2px solid white; white-space: nowrap; }
"""


def anchor(conference):
    return re.sub(r"[^A-Za-z0-9]+", "-", conference).strip("-")


def record(games):
    wins = sum(game["team_score"] > game["opp_score"] for game in games)
    return wins, len(games) - wins


def win_pct(wins_losses):
    """A team with no games yet sorts as if it were even."""
    wins, losses = wins_losses
    return wins / (wins + losses) if wins + losses else 0.5


def seed_rank(seed):
    """Sort order for a saved seed: 1 to 16 (play-in after a straight seed), FFO, NFO, then no seed."""
    if seed == "FFO":
        return (100, 0)
    if seed == "NFO":
        return (101, 0)
    if seed == "-":
        return (102, 0)
    return (int(seed.split()[0]), "play-in" in seed)


def load_seeds(sex, which):
    path = "data/" + sex + "/" + YEAR + "/seeds_" + which + ".json"
    if not os.path.exists(path):
        raise SystemExit("Missing " + path + ". Run the " + sex + "'s " + which + " bracket first.")
    with open(path) as f:
        return json.load(f)


def load_conferences(sex, current):
    """conference -> teams, ordered by conference record, then current seed, then overall record."""
    conferences = dict()
    for path in glob.glob("data/" + sex + "/" + YEAR + "/resumes/*.json"):
        with open(path) as f:
            data = json.load(f)
        team = {"team": os.path.basename(path)[:-len(".json")],
                "name": html.unescape(data["team_out"]),
                "overall": record(data["games"]),
                "conference": record([game for game in data["games"] if game["conference_game"]])}
        conferences.setdefault(data["conference"], list()).append(team)
    for teams in conferences.values():
        teams.sort(key=lambda t: (-win_pct(t["conference"]), -t["conference"][0],
                                  seed_rank(current.get(t["team"], "-")),
                                  -win_pct(t["overall"]), -t["overall"][0], t["name"]))
    return conferences


def team_row(team, team_pages, current, future, index):
    slug = team["team"]
    name = html.escape(team["name"], quote=False)
    if os.path.exists(team_pages + "/" + slug + ".html"):
        name = '<a href="' + team_pages + '/' + slug + '.html">' + name + '</a>'
    logo = ""
    if os.path.exists("assets/" + slug + ".webp"):
        logo = '<img class="team_logo" src="assets/' + slug + '.webp"/>'
    shade = '' if index % 2 else ' class="gray_row"'    # same stripes as the other pages
    cells = [logo, name, "{}-{}".format(*team["overall"]), "{}-{}".format(*team["conference"]),
             current.get(slug, "-"), future.get(slug, "-")]
    return "<tr" + shade + ">" + "".join("<td>" + cell + "</td>" for cell in cells) + "</tr>\n"


def write_page(sex, target, team_pages, title):
    current = load_seeds(sex, "current")
    conferences = load_conferences(sex, current)
    future = load_seeds(sex, "future")
    names = sorted(conferences, key=str.lower)

    with open(target, "w") as f:
        Builder.output_meta(None, f, title)
        Builder.output_link_row(None, f)    # same menu as the rest of the site
        f.write("<body>\n<style>" + STYLE + "</style>\n")
        f.write('<div class="title_row">\n  <h3>' + title + '</h3>\n</div>\n')
        f.write('<div class="date_row">\n  <h4>Updated: ' + date.today().strftime("%m/%d/%y") + '</h4>\n</div>\n')
        f.write('<div class="conference_links">\n')
        for conference in names:
            f.write('  <a href="#' + anchor(conference) + '">' + html.escape(conference, quote=False) + '</a>\n')
        f.write('</div>\n<div class="conference_grid">\n')
        for conference in names:
            f.write('<div class="conference_box" id="' + anchor(conference) + '">\n')
            f.write('<h3>' + html.escape(conference, quote=False) + '</h3>\n<table class="teams_table">\n')
            f.write('<tr class="header_row"><th></th><th>Team</th><th>Record</th><th>Conf.</th>'
                    '<th>Seed</th><th>Future seed</th></tr>\n')
            for index, team in enumerate(conferences[conference]):
                f.write(team_row(team, team_pages, current, future, index))
            f.write('</table>\n</div>\n')
        f.write('</div>\n</body>\n</html>\n')
    print("Wrote", target, "with", sum(len(teams) for teams in conferences.values()), "teams")


def main():
    for page in PAGES:
        write_page(*page)


if __name__ == "__main__":
    main()
