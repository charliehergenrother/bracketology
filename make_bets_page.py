#!/usr/bin/env python3
"""Build the public men's Best Bets page from the Monte Carlo CSV.

Usage: ./make_bets_page.py [input.csv] [output.html]

Only the simulation odds and sportsbook odds are read. The "Already bet?" column
is never put on the page.
"""
import csv
import html
import json
import math
import os
import sys
from datetime import date

from builder import Builder

INPUT = "excelPath/montecarlooutput2027.csv"
OUTPUT = "bestbets.html"
TEAM_DATA = "data/men/2027/resumes/"   # saved by scraper.py
CUTOFF = 0.25   # a book is listed if a bet there returns at least this much on average, per dollar
TOP_SHADE = 1.0 # expected return that gets the darkest green

# position of each book's "plus odds" column in the CSV
BOOKS = [("FanDuel", 3), ("DraftKings", 5), ("Caesars", 7), ("BetMGM", 9), ("Bet365", 11)]

# CSV section title -> page table
SECTIONS = {
    "WIN CONFERENCE": "conference",
    "MAKE TOURNAMENT": None,
    "MAKE TOURNAMENT - YES": "tournament",
    "MAKE TOURNAMENT - NO": "tournament",
    "FINAL FOURS": "final four",
    "NATIONAL CHAMPIONS": "champion",
}
# page table, heading, name of the extra column (if any)
TABLES = [
    ("conference", "Win conference", "Conference"),
    ("tournament", "Make or miss the tournament", "Bet"),
    ("final four", "Final Four", None),
    ("champion", "National champion", None),
]

STYLE = """
    .page { font-family: Arial; }
    .page h1 { font-size: 22px; margin-bottom: 0; }
    .page h4 { margin-top: 6px; }
    .page h2 { font-size: 18px; margin: 28px 0 8px; }
    .bets_table { border-collapse: collapse; width: 100%; }
    .bets_table th { text-align: left; }
    .bets_table th, .bets_table td { padding: 4px 8px; border-bottom: 2px solid white; white-space: nowrap; }
    .scroll { overflow-x: auto; }
    .note { font-size: 13px; color: #555; }
"""


def number(text):
    try:
        return float(text)
    except ValueError:
        return None


def american(plus):
    """The CSV stores favorites as plus-equivalents below 100 (45.45 is -220)."""
    if plus >= 100:
        return "+{:,.0f}".format(plus)
    return "-{:,.0f}".format(10000 / plus)


def chance(plus):
    """The probability that "plus odds" imply."""
    return 100 / (plus + 100)


def percent(probability):
    """Three significant digits: 45.2%, 5.00%, 0.398%."""
    value = 100 * probability
    if value >= 99.95:
        return "over 99.9%"
    return "{:.{}f}%".format(value, max(0, 2 - math.floor(math.log10(value))))


def expected_return(price, fair):
    """Average profit per dollar at this price, if the fair odds are right."""
    return chance(fair) / chance(price) - 1


def read_bets(source):
    bets = {key: [] for key, _, _ in TABLES}
    table = None
    group = None    # conference name, or make/miss
    with open(source, newline="") as f:
        for row in csv.reader(f):
            if not row:
                continue
            if len(row) == 1:
                if row[0] in SECTIONS:
                    table = SECTIONS[row[0]]
                    if table == "tournament":
                        group = "Make" if row[0].endswith("YES") else "Miss"
                else:
                    group = row[0]
                continue
            if table is None:
                continue
            row += [""] * (13 - len(row))
            fair = number(row[1])
            # fair odds of 0 mean it happened in every simulation
            if fair is None or fair < 0:
                continue
            offers = []
            for book, column in BOOKS:
                price = number(row[column])
                if price is not None and price > 0 and expected_return(price, fair) >= CUTOFF:
                    offers.append((price, book))
            if offers:
                offers.sort(key=lambda offer: -offer[0])
                bets[table].append({"team": row[0], "group": group, "fair": fair,
                                    "offers": offers, "value": expected_return(offers[0][0], fair)})
    for rows in bets.values():
        rows.sort(key=lambda bet: -bet["value"])
    return bets


def team_out(team):
    """The name the rest of the site shows."""
    with open(TEAM_DATA + team + ".json") as f:
        return html.unescape(json.load(f)["team_out"])


def team_cell(team):
    name = html.escape(team_out(team))
    if os.path.exists("team_pages/" + team + ".html"):
        name = '<a href="team_pages/' + team + '.html">' + name + '</a>'
    if os.path.exists("assets/" + team + ".webp"):
        name = '<img class="tiny_logo" src="assets/' + team + '.webp"/> ' + name
    return "<td>" + name + "</td>"


def write_table(f, rows, heading, extra):
    f.write("<h2>" + heading + "</h2>\n")
    if not rows:
        f.write("<p>No bets above the cutoff right now.</p>\n")
        return
    columns = ["Team"] + ([extra] if extra else []) + ["My chance", "Book's chance", "Fair odds", "Sportsbook odds", "Expected return"]
    f.write('<div class="scroll"><table class="bets_table">\n<tr class="header_row">')
    f.write("".join("<th>" + column + "</th>" for column in columns) + "</tr>\n")
    highest = max([min(bet["value"], TOP_SHADE) for bet in rows] + [CUTOFF + 0.01])
    for index, bet in enumerate(rows):
        # darker green for better value, topping out at TOP_SHADE
        lightness = 85 - 35 * (min(bet["value"], TOP_SHADE) - CUTOFF) / (highest - CUTOFF)
        shade = '' if index % 2 else ' class="gray_row"'    # same stripes as the other pages
        f.write("<tr" + shade + ">" + team_cell(bet["team"]))
        if extra:
            f.write("<td>" + html.escape(bet["group"]) + "</td>")
        sure = bet["fair"] == 0    # every simulation: don't publish it as 100%
        f.write("<td>" + percent(chance(bet["fair"])) + "</td>")
        f.write("<td>" + percent(chance(bet["offers"][0][0])) + "</td>")    # at the best price
        f.write("<td>" + ("beyond -99,900" if sure else american(bet["fair"])) + "</td>")
        f.write("<td>" + ", ".join(book + " " + american(price) for price, book in bet["offers"]) + "</td>")
        f.write('<td style="background-color: hsl(120, 50%, {:.1f}%)">{:+.0%}</td></tr>\n'.format(lightness, bet["value"]))
    f.write("</table></div>\n")


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else INPUT
    target = sys.argv[2] if len(sys.argv) > 2 else OUTPUT
    bets = read_bets(source)

    with open(target, "w") as f:
        f.write('<!DOCTYPE html>\n\n<html>\n<head>\n  <meta charset="utf-8">\n')
        f.write("  <title>Men's Best Bets</title>\n")
        f.write('  <link rel="icon" type="image/x-icon" href="assets/chergieball.ico">\n')
        f.write('  <link rel="stylesheet" href="styling.css">\n')
        f.write("  <style>" + STYLE + "  </style>\n</head>\n\n")
        Builder.output_link_row(None, f)    # same menu as the rest of the site
        f.write('<body>\n<div class="page">\n<h1>Men\'s Best Bets</h1>\n')
        f.write('<h4>Updated: ' + date.today().strftime("%m/%d/%y") + '</h4>\n')    # as on the bracket pages
        for key, heading, extra in TABLES:
            write_table(f, bets[key], heading, extra)
        f.write('<p class="note">Model estimates, not betting advice. Odds change quickly. '
                'Gambling problem? Call 1-800-GAMBLER.</p>\n</div>\n</body>\n</html>\n')
    print("Wrote", target, "with", sum(len(rows) for rows in bets.values()), "bets")


if __name__ == "__main__":
    main()
