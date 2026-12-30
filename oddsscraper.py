#!/usr/bin/env python3

ODDS_PATH = "/mnt/c/Users/charl/Downloads/"

def do_fd_setup(oddsfile):
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "Championship Winner" in line or " Regular Season Conference Winner" in line:
            break
    odds_tables = line.replace(">", ">\n")
    return odds_tables

def scrape_fanduel_conference():
    oddsfile = ODDS_PATH + "fd conf"
    odds_tables = do_fd_setup(oddsfile)
    results = dict()
    conference = ""
    team = ""
    for line in odds_tables.split("\n"):
        if "NCAAB Odds" in line:
            break
        if " Regular Season Conference Winner 2026-27 (Without IL Schools)</span>" in line or \
                " Regular Season Conference Winner 2026-27</span>" in line:
            conference = line[:line.find(" Regular")]
            results[conference] = dict()
            continue
        if conference and conference in line and "button" in line and "selection unavailable" not in line:
            line_items = line.split(",")
            team = line_items[1][1:]
            odds = line_items[2][1:line_items[2].find('"')]
            results[conference][team] = int(odds)
            team = ""
    return results

def scrape_fanduel_main_list(oddsfile):
    odds_tables = do_fd_setup(oddsfile)
    results = dict()
    team = ""
    start_table = False
    for line in odds_tables.split("\n"):
        if "Show less" in line:
            break
        if not start_table:
            if "To Reach the Final" in line or "Championship Winner" in line:
                start_table = True
            continue
        if "</span>" in line:
            if not team:
                team = line[:line.index("</span>")]
            else:
                odds = line[:line.index("</span>")]
                results[team] = int(odds)
                team = ""
    return results

def scrape_fanduel_tournament():
    oddsfile = ODDS_PATH + "fd tourn"
    odds_tables = do_fd_setup(oddsfile)
    results = dict()
    start_table = False
    for line in odds_tables.split("\n"):
        if not start_table:
            if " To Make the 2026 NCAA Tournament" in line:
                start_table = True
            continue
        if " To Make the 2026 NCAA Tournament Field of 68," in line:
            team = line[line.find('aria-label')+12:line.find(" To Make the")]
            side = line[line.find("68, ")+4]
            if "+" in line:
                odds = int(line[line.find("+")+1:line.find('" role')])
            else:
                odds = int(line[line.find(", -")+2:line.find('" role')])
            if side == "Y":
                results[team] = {side: odds}
            else:
                results[team][side] = odds
    return results

def scrape_fanduel():
    results = dict()
    results['championship'] = scrape_fanduel_main_list(ODDS_PATH + "fd champ")
    #results['final_four'] = scrape_fanduel_main_list(ODDS_PATH + "fd ff")
    results['conference'] = scrape_fanduel_conference()
    #results['tournament'] = scrape_fanduel_tournament()
    return results

def do_dk_setup(oddsfile):
    f = open(oddsfile, "r")
    for line in f:
        if "Team to Reach" in line or "Men's NCAA Basketball Champion" in line \
                or "Men's CBB Regular Season Conference" in line or "Make the 2026 Men's" in line:
            break
    odds_tables = line.replace(">", ">\n")
    return odds_tables

def scrape_draftkings_tournament():
    oddsfile = ODDS_PATH + "dk tourn"
    odds_tables = do_dk_setup(oddsfile)
    results = dict()
    yes_counter = 0
    no_counter = 0
    for line in odds_tables.split("\n"):
        if "Make the 2026 Men's" in line:
            team = line[5:line.find(" Make the")]
            continue
        if "Yes</span>" in line:
            yes_counter = 1
            continue
        if yes_counter and yes_counter < 3:
            yes_counter += 1
            continue
        if yes_counter == 3:
            odds = line[:line.find("</span>")]
            yes_counter = 0
            try:
                results[team] = {"Y": int(odds)}
            except ValueError:  #aren't em dashes fun
                results[team] = {"Y": -int(odds[1:])}
        if "No</span>" in line:
            no_counter = 1
            continue
        if no_counter and no_counter < 3:
            no_counter += 1
            continue
        if no_counter == 3:
            odds = line[:line.find("</span>")]
            no_counter = 0
            try:
                results[team]["N"] = int(odds)
            except ValueError:  #aren't em dashes fun
                results[team]["N"] = -int(odds[1:])
    return results

def scrape_draftkings_conference(filename, results):
    oddsfile = ODDS_PATH + filename
    found_team = False
    found_odds = False
    odds_tables = do_dk_setup(oddsfile)
    for line in odds_tables.split("\n"):
        if " Regular Season Conference Winner" in line or " Regular Season Winner" in line:
            conference = line[:line.find(" Regular")]
            results['conference'][conference] = dict()
        if "cb-market__button-title" in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</span>")]
            found_team = False
        if "cb-market__button-odds" in line:
            found_odds = True
            continue
        if found_odds:
            odds = line[:line.find("</span>")]
            found_odds = False
            try:
                results['conference'][conference][team] = int(odds)
            except ValueError:  #aren't em dashes fun
                results['conference'][conference][team] = -int(odds[1:])

def scrape_draftkings_main_list(oddsfile):
    found_team = False
    found_odds = False
    odds_tables = do_dk_setup(oddsfile)
    results = dict()
    for line in odds_tables.split("\n"):
        if "cb-market__button-title" in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</span>")]
            found_team = False
        if "cb-market__button-odds" in line:
            found_odds = True
            continue
        if found_odds:
            odds = line[:line.find("</span>")]
            found_odds = False
            try:
                results[team] = int(odds)
            except ValueError:  # the dash DK uses isn't a minus sign I guess
                results[team] = -int(odds[1:])
    return results


def scrape_draftkings():
    results = dict()
    results['championship'] = scrape_draftkings_main_list(ODDS_PATH + "dk champ")
    results['final_four'] = scrape_draftkings_main_list(ODDS_PATH + "dk ff")
    results["conference"] = {}
    scrape_draftkings_conference("dk conf1", results)
    scrape_draftkings_conference("dk conf2", results)
    scrape_draftkings_conference("dk conf3", results)
    #results['tournament'] = scrape_draftkings_tournament()
    return results

def do_caesars_setup(oddsfile):
    return odds_tables

def scrape_caesars_main_list(oddsfile):
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "Champion" in line:
            break
    odds_tables = line.replace(">", ">\n")
    nc_results = dict()
    ff_results = dict()
    team = ""
    found_team = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if "text-ellipsis line-clamp" in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find(" </div>")]
            found_team = False
            continue
        if "market-button-odds" in line:
            found_odds = True
            continue
        if found_odds:
            if team != "":
                odds = int(line[:line.find("</span>")])
                if team not in nc_results:
                    nc_results[team] = odds
                else:
                    ff_results[team] = odds
            found_odds = False
            continue
    return nc_results, ff_results

def scrape_caesars_final_four():
    results = dict()
    oddsfile = ODDS_PATH + "cs ff"
    odds_tables = do_caesars_setup(oddsfile)
    found_team = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if "heading-sm !" in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</span>")]
            found_team = False
            continue
        if "market-button-odds" in line:
            found_odds = True
            continue
        if found_odds:
            odds = int(line[:line.find("</span>")])
            results[team] = odds
            found_odds = False
            continue
    return results

def scrape_caesars_conference():
    oddsfile = ODDS_PATH + "cs conf"
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "Conference Mens Regular Season" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    team = ""
    conference = ""
    found_team = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if " Mens Regular <" in line:
            conference = line[5:line.find(" Mens Regular <")]
            if " Conference" == conference[-11:]:
                conference = conference[:-11]
            results[conference] = dict()
            continue
        if "text-ellipsis line-clamp" in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find(" </div>")]
            found_team = False
            continue
        if "market-button-odds" in line and conference != "" and team not in results[conference]:
            found_odds = True
            continue
        if found_odds:
            if team != "":
                odds = int(line[:line.find("</span>")])
                results[conference][team] = odds
            found_odds = False
            continue
    return results

def scrape_caesars_tournament():
    oddsfile = ODDS_PATH + "cs tourn"
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "NCAA Mens Tournament" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    team = ""
    found_team = False
    found_odds = False
    current_side = ""
    for line in odds_tables.split("\n"):
        if "text-ellipsis line-clamp" in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find(" To Make The Tournament")]
            results[team] = dict()
            found_team = False
            continue
        if " To Make The Tournament, Yes, " in line:
            current_side = "Y"
        if " To Make The Tournament, No, " in line:
            current_side = "N"
        if "market-button-odds" in line:
            found_odds = True
            continue
        if found_odds:
            if team != "":
                odds = int(line[:line.find("</span>")])
                results[team][current_side] = odds
            found_odds = False
            continue
    return results

def scrape_caesars():
    results = dict()
    results['championship'], results['final_four'] = scrape_caesars_main_list(ODDS_PATH + "cs champ")
    results['conference'] = scrape_caesars_conference()
    results['tournament'] = scrape_caesars_tournament()
    return results

def scrape_betmgm_main_list(oddsfile):
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "National Championship" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    found_team = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if 'class="name"' in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</div>")]
            found_team = False
            continue
        if "fr-custom-style" in line:
            found_odds = True
            continue
        if found_odds:
            odds = int(line[:line.find("</ms-font-resizer>")])
            results[team] = odds
            found_odds = False
            continue
        if "Show Less" in line:
            break
    return results

def scrape_betmgm_tournament():
    oddsfile = ODDS_PATH + "bm all"
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "To Make the 202" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    found_bet_type = False
    table_start = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if not table_start:
            if "To Make the 202" in line:
                table_start = True
            else:
                continue
        if "To Make the 202" in line:
            team = line[:line.find(" To Make")].strip()
            results[team] = dict()
            continue
        if 'class="name"' in line:
            found_bet_type = True
            continue
        if found_bet_type:
            bet_type = line[0]
            found_bet_type = False
            continue
        if "fr-custom-style" in line:
            found_odds = True
            continue
        if found_odds:
            odds = int(line[:line.find("</ms-font-resizer>")])
            results[team][bet_type] = odds
            found_odds = False
            continue
    return results

def scrape_betmgm_conference():
    oddsfile = ODDS_PATH + "bm all"
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "regular season winner" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    found_team = False
    found_odds = False
    table_start = False
    conference = ""
    for line in odds_tables.split("\n"):
        if not table_start:
            if "regular season winner" in line:
                table_start = True
            else:
                continue
        if "Tournament winner" in line:
            conference = ""
            continue
        if "regular season winner" in line:
            conference = line[9:line.find(" regular season winner")]
            results[conference] = dict()
            continue
        if "Regular Season Winner" in line:
            conference = line[9:line.find(" Regular Season Winner")]
            if conference == "ce USA": # they forgot the year!
                conference = "Conference USA"
            results[conference] = dict()
            continue
        if 'class="name"' in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</div>")]
            found_team = False
            continue
        if "fr-custom-style" in line:
            found_odds = True
            continue
        if found_odds:
            if conference != "":
                odds = int(line[:line.find("</ms-font-resizer>")])
                results[conference][team] = odds
            found_odds = False
            continue
        if "Wooden" in line or "To Make the 202" in line:
            break
    return results

def scrape_betmgm():
    results = dict()
    results['championship'] = scrape_betmgm_main_list(ODDS_PATH + "bm all")
    results['tournament'] = scrape_betmgm_tournament()
    results['conference'] = scrape_betmgm_conference()
    return results

def scrape_bet365_main_list(oddsfile):
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "NCAAB Championship 2026" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    found_team = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if 'rgl-816be9' in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</span>")].rstrip()
            found_team = False
            continue
        if 'rgl-f8e95e' in line:
            found_odds = True
            continue
        if found_odds:
            odds = int(line[:line.find("</span>")])
            results[team] = odds
            found_odds = False
            continue
    return results

def scrape_bet365_conference():
    oddsfile = ODDS_PATH + "bt conf.html"
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "Regular Season 2026" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    found_team = False
    found_odds = False
    for line in odds_tables.split("\n"):
        if "Regular Season 2026" in line:
            conference = line[:line.find(" Regular Season 2026")]
            results[conference] = dict()
            continue
        if " To Make " in line:
            print("eeby")
            conference = ""
            continue
        if 'rgl-816be9' in line:
            found_team = True
            continue
        if found_team:
            team = line[:line.find("</span>")].rstrip()
            found_team = False
            continue
        if 'rgl-f8e95e' in line:
            found_odds = True
            continue
        if found_odds and conference != "":
            odds = int(line[:line.find("</span>")])
            results[conference][team] = odds
            found_odds = False
            continue
    return results


def scrape_bet365_tournament():
    oddsfile = ODDS_PATH + "bt tourn.html"
    f = open(oddsfile, "r")
    for line in f.read().split("\n"):
        if "Make NCAA Tournament" in line:
            break
    odds_tables = line.replace(">", ">\n")
    results = dict()
    found_yes = 3
    found_no = 3
    for line in odds_tables.split("\n"):
        if "NCAAB Championship 2025/26 -" in line:
            team = line[29:line.find("</div>")]
            continue
        if "Yes</span>" in line:
            found_yes = 1
            continue
        if found_yes < 2:
            found_yes += 1
            continue
        if found_yes == 2:
            odds = int(line[:line.find("</span>")])
            results[team] = {'Y': odds}
            found_yes += 1
            continue
        if "No</span>" in line:
            found_no = 1
            continue
        if found_no < 2:
            found_no += 1
            continue
        if found_no == 2:
            odds = int(line[:line.find("</span>")])
            results[team]['N'] = odds
            found_no += 1
            continue
    return results

def scrape_bet365():
    results = dict()
    results['championship'] = scrape_bet365_main_list(ODDS_PATH + "bt champ.html")
    results['final_four'] = scrape_bet365_main_list(ODDS_PATH + "bt ff.html")
    results['conference'] = scrape_bet365_conference()
    #results['tournament'] = scrape_bet365_tournament()
    return results

def get_string_odds(odds):
    if odds < 0:
        return str(odds)
    return "+" + str(odds)

def get_plus_odds(odds):
    if int(odds) < 0:
        return str((100/(int(odds)/(int(odds) - 100))) - 100)
    return odds

def translate_team_name(team):
    ad_hoc_dict = {
        "Miami": "Miami-FL",
        "WV Mountaineers": "West-Virginia",
        "St. Johns": "Saint-Johns",
        "St. John's": "Saint-Johns",
        "UConn": "Connecticut",
        "San Jose St": "San-Jose-State",
        "Saint Mary's": "Saint-Marys-College",
        "Saint Mary's CA": "Saint-Marys-College",
        "Saint Marys": "Saint-Marys-College",
        "NC State": "North-Carolina-State",
        "Texas A&amp;M": "Texas-AM",
        "GW Revolutionaries": "George-Washington",
        "Saint Joseph's": "Saint-Josephs",
        "St. Bonaventure": "Saint-Bonaventure",
        "Miami (OH)": "Miami-OH",
        "Seattle": "Seattle-University",
        "Florida Atlantic": "FAU",
        "Florida International": "FIU",
        "UNC Greensboro": "UNCG",
        "Citadel": "The-Citadel",
        "McNeese State": "McNeese",
        "Alabama Crimson": "Alabama",
        "Albany Great": "Albany",
        "Arizona State Sun": "Arizona-State",
        "Arkansas State Red": "Arkansas-State",
        "Army Black": "Army",
        "California Golden": "California",
        "Campbell Fighting": "Campbell",
        "Canisius Golden": "Canisius",
        "Central Connecticut State Blue": "Central-Connecticut",
        "Cornell Big": "Cornell",
        "Dartmouth Big": "Dartmouth",
        "Delaware Fightin' Blue": "Delaware",
        "DePaul Blue": "DePaul",
        "Detroit Mercy": "Detroit",
        "Duke Blue": "Duke",
        "Evansville Purple": "Evansville",
        "Gardner Webb Runnin'": "Gardner-Webb",
        "Georgia Tech Yellow": "Georgia-Tech",
        "Hawaii Rainbow": "Hawaii",
        "Illinois Fighting": "Illinois",
        "Kent State Golden": "Kent-State",
        "Lehigh Mountain": "Lehigh",
        "Louisiana Ragin'": "Louisiana",
        "Maine Black": "Maine",
        "Marist Red": "Marist",
        "Marquette Golden": "Marquette",
        "Marshall Thundering": "Marshall",
        "Massachusetts": "UMass",
        "Miami (FL)": "Miami-FL",
        "Middle Tennessee Blue": "Middle-Tennessee",
        "Minnesota Golden": "Minnesota",
        "Mississippi Valley State Delta": "Mississippi-Valley-State",
        "Nevada Wolf": "Nevada",
        "Niagara Purple": "Niagara",
        "North Carolina Tar": "North-Carolina",
        "North Carolina A&amp;T": "North-Carolina-AT",
        "North Dakota Fighting": "North-Dakota",
        "North Texas Mean": "North-Texas",
        "Notre Dame Fighting": "Notre-Dame",
        "Oakland Golden": "Oakland",
        "Oral Roberts Golden": "Oral-Roberts",
        "Penn State Nittany": "Penn-State",
        "Pennsylvania": "Penn",
        "Presbyterian Blue": "Presbyterian-College",
        "Queens University": "Queens",
        "Rutgers Scarlet": "Rutgers",
        "Southern Indiana Screaming": "Southern-Indiana",
        "Southern Miss Golden": "Southern-Miss",
        "St. John's Red": "Saint-Johns",
        "St. Thomas (MN)": "Saint-Thomas",
        "TCU Horned": "TCU",
        "Tennessee Tech Golden": "Tennessee-Tech",
        "Texas Tech Red": "Texas-Tech",
        "Tulane Green": "Tulane",
        "Tulsa Golden": "Tulsa",
        "UMass Lowell River": "UMass-Lowell",
        "UNC Wilmington": "UNCW",
        "USC Upstate": "South-Carolina-Upstate",
        "Valparais": "Valparaiso",
        "Wake Forest Demon": "Wake-Forest",
        "William &amp; Mary": "William-Mary",
       
        "Cal St. Bakersfield": "Cal-State-Bakersfield",
        "CSU Bakersfield": "Cal-State-Bakersfield",
        "Cal St. Fullerton": "Cal-State-Fullerton",
        "Cal St. Northridge": "Cal-State-Northridge",
        "CSUN": "Cal-State-Northridge",
        "E Kentucky": "Eastern-Kentucky",
        "Florida Gulf Coast": "FGCU",
        "GA Southern": "Georgia-Southern",
        "Hawai'i": "Hawaii",
        "Loyola MD": "Loyola-Maryland",
        "N.C. State": "North-Carolina-State",
        "Pitt": "Pittsburgh",
        "Presbyterian": "Presbyterian-College",
        "St. Mary's": "Saint-Marys-College",
        "Western KY": "Western-Kentucky",
        "W Carolina": "Western-Carolina",
        "Georgia Bulldogs": "Georgia",

        "Miami Florida": "Miami-FL",
        "Miami Ohio": "Miami-OH",
        "Mississippi": "Ole-Miss",
        "VA Commonwealth": "VCU",
        "Central Florida": "UCF",
        "Florida Intl": "FIU",
        "Indiana U.": "Indiana",
        "Washington U": "Washington",
        "Albany NY": "Albany",
        "Queens NC": "Queens",
        "Queens (NC)": "Queens",
        "NC Asheville": "UNC-Asheville",
        "Sam Houston": "Sam-Houston-State",
        "IU Indy": "IU-Indianapolis",
        "Brown U": "Brown",
        "Mount Saint Mary's": "Mount-Saint-Marys",
        "Mount St. Mary's": "Mount-Saint-Marys",
        "St. Peter's": "Saint-Peters",
        "Saint Peter's": "Saint-Peters",
        "MD Eastern Shore": "Maryland-Eastern-Shore",
        "UMES": "Maryland-Eastern-Shore",
        "NC Central": "North-Carolina-Central",
        "Central Connecticut State": "Central-Connecticut",
        "LIU": "Long-Island",
        "Southeast Missouri State": "Southeast-Missouri",
        "SE Missouri State": "Southeast-Missouri",
        "ETSU": "East-Tennessee-State",
        "NC Greensboro": "UNCG",
        "A&amp;M-Corpus Christi": "Texas-AM-Corpus-Christi",
        "East Texas A&amp;M": "East-Texas-AM",
        "N'Western State": "Northwestern-State",
        "SE Louisiana": "Southeastern-Louisiana",
        "Stephen Austin": "Stephen-F-Austin",
        "Stephen F. Austin": "Stephen-F-Austin",
        "Texas A&amp;M Corpus": "Texas-AM-Corpus-Christi",
        "Texas A&amp;M Corpus Christi": "Texas-AM-Corpus-Christi",
        "UT Rio Grande Valley": "UTRGV",
        "Kansas City": "UMKC",
        "Nebraska Omaha": "Omaha",
        "S Dakota State": "South-Dakota-State",
        "Saint Thomas MN": "Saint-Thomas",
        "St. Thomas Minnesota": "Saint-Thomas",
        "St. Thomas": "Saint-Thomas",
        "Alabama A&amp;M": "Alabama-AM",
        "Alcorn": "Alcorn-State",
        "Florida A&amp;M": "Florida-AM",
        "Grambling": "Grambling-State",
        "Mississippi Valley": "Mississippi-Valley-State",
        "Prairie View A&amp;M": "Prairie-View-AM",
        "Southern University": "Southern",
        "UAPB Golden": "Arkansas-Pine-Bluff",
        "UT Arlington": "UTA",
        "Houston U": "Houston",
        "USC-Upstate": "South-Carolina-Upstate",
        "New Orleans": "LSU-New-Orleans",
        "New Orleans U": "LSU-New-Orleans",
        "Nicholls State": "Nicholls",
        "Louisiana-Monroe": "ULM",
        "Prairie View": "Prairie-View-AM",
        "Boston U": "Boston-University",
        "IUPUI": "IU-Indianapolis",
        "LIU Brooklyn": "Long-Island",
        "UL Lafayette": "Louisiana",
        "UL Monroe": "ULM",
        "UT Martin": "Tennessee-Martin",
        "Wisc Green Bay": "Green-Bay",
        "Wisc Milwaukee": "Milwaukee",
        "Binghampton": "Binghamton",
        "UMASS Lowell": "UMass-Lowell",
        "Cal Baptist": "California-Baptist",
    }
    if team in ad_hoc_dict:
        return ad_hoc_dict[team]
    fixed_team = team.strip().replace(" ", "-")
    return fixed_team

def run_combine(book_results, book_abbreviation, full_results):
    for team in book_results:
        if book_abbreviation == "CS":
            if team == "Loyola Ramblers":
                stripped_team = "Loyola-Chicago"
            elif team == "Loyola Greyhounds":
                stripped_team = "Loyola-Maryland"
            else:
                stripped_team = team[:team.rfind(' ')]
            fixed_team = translate_team_name(stripped_team)
        elif book_abbreviation == "BM":
            adjusted_team = team
            if team[-3:] == " St":
                adjusted_team = team[:-3] + " State"
            if team[-4:] == " St.":
                adjusted_team = team[:-4] + " State"
            fixed_team = translate_team_name(adjusted_team)
        else:
            fixed_team = translate_team_name(team)
        if fixed_team not in full_results:
            full_results[fixed_team] = dict()
        full_results[fixed_team][book_abbreviation] = book_results[team]

def combine_results(fd, dk, cs, bm, bt):
    results = {'conference': dict(), 'final_four': dict(), 'championship': dict(), 'tournament': {'Y': dict(), 'N': dict()}}
    conference_lookup = {
        "ACC Conference": "ACC",
        "Big 10 Conference": "Big Ten",
        "Big 10": "Big Ten",
        "Big 12 Conference": "Big 12",
        "Big 12 conference": "Big 12",
        "BIG 12": "Big 12",
        "Big East Conference": "Big East",
        "SEC Conference": "SEC",
        "American Athletic Conference": "American",
        "AAC": "American",
        "American Conference": "American",
        "American Athletic": "American",
        "America East Conference": "America East",
        "Atlantic Sun": "ASUN",
        " Atlantic Sun Conference": "ASUN",
        "ASUN Conference": "ASUN",
        "Atlantic 10 Conference": "Atlantic 10",
        "A10": "Atlantic 10",
        "Big Sky Conference": "Big Sky",
        "Big South Conference": "Big South",
        "Big West Conference": "Big West",
        "CAA Conference": "Coastal Athletic",
        "CAA": "Coastal Athletic",
        "Conference USA": "Conference USA",
        "Horizon": "Horizon League",
        "Ivy League Conference": "Ivy League",
        "MAC": "Mid-American",
        "Mid American": "Mid-American",
        "MAAC": "Metro",
        "Mid Eastern Athletic": "MEAC",
        "MVC": "Missouri Valley",
        "Missouri Valley Conference": "Missouri Valley",
        "Mountain West Conference": "Mountain West",
        "Northeast": "NEC",
        "Pac 12": "Pac-12",
        "Pac-12 Conference": "Pac-12",
        "Southern Conference": "Southern",
        "Southland Conference": "Southland",
        "Southwestern Athletic": "SWAC",
        "Summit Conference": "The Summit League",
        "Summit League": "The Summit League",
        "Sun Belt Conference": "Sun Belt",
        "UAC": "United Athletic",
        "West Coast Conference": "West Coast",
        "WCC": "West Coast"
    }
    for pair in [(fd, "FD"), (dk, "DK"), (cs, "CS"), (bm, "BM"), (bt, "BT")]:
        book, abbrev = pair[0], pair[1]
        if 'conference' not in book:
            continue
        for conference in book['conference']:
            conf_name = conference
            if conference in conference_lookup:
                conf_name = conference_lookup[conference]
            if conf_name not in results['conference']:
                results['conference'][conf_name] = dict()
            run_combine(book['conference'][conference], abbrev, results['conference'][conf_name])

    for pair in [(fd, "FD"), (dk, "DK"), (cs, "CS"), (bm, "BM"), (bt, "BT")]:
        book, abbrev = pair[0], pair[1]
        if 'tournament' not in book:
            continue
        for team in book['tournament']:
            if abbrev == "CS":
                stripped_team = team[:team.rfind(' ')]
                fixed_team = translate_team_name(stripped_team)
            else:
                fixed_team = translate_team_name(team)
            if "Y" in book['tournament'][team]:
                if fixed_team in results['tournament']['Y']:
                    results['tournament']['Y'][fixed_team][abbrev] = book['tournament'][team]['Y']
                else:
                    results['tournament']['Y'][fixed_team] = {abbrev: book['tournament'][team]['Y']}
            if "N" in book['tournament'][team]:
                if fixed_team in results['tournament']['N']:
                    results['tournament']['N'][fixed_team][abbrev] = book['tournament'][team]['N']
                else:
                    results['tournament']['N'][fixed_team] = {abbrev: book['tournament'][team]['N']}

    for pair in [(fd, "FD"), (dk, "DK"), (cs, "CS"), (bm, "BM"), (bt, "BT")]:
        book, abbrev = pair[0], pair[1]
        if 'final_four' not in book:
            continue
        run_combine(book['final_four'], abbrev, results['final_four'])
    
    for pair in [(fd, "FD"), (dk, "DK"), (cs, "CS"), (bm, "BM"), (bt, "BT")]:
        book, abbrev = pair[0], pair[1]
        if 'championship' not in book:
            continue
        run_combine(book['championship'], abbrev, results['championship'])
    
    return results

def get_best_odds(all_odds):
    max_odds = float('-inf')
    for odds in all_odds:
        if odds == '':
            continue
        if float(odds) > max_odds:
            max_odds = float(odds)
    return str(max_odds)

def write_book_odds(f, team, results, books):
    all_odds = list()
    f.write(team + ",")
    for book in books:
        try:
            odds = get_string_odds(results[book])
            plus_odds = get_plus_odds(odds)
        except KeyError:
            odds = ""
            plus_odds = ""
        f.write(odds + "," + plus_odds + ",")
        all_odds.append(plus_odds)
    best_odds = get_best_odds(all_odds)
    f.write(best_odds + "\n")

def main():
    output = "./currentodds.csv"
    f = open(output, "w")
    fd_results = scrape_fanduel()
    dk_results = scrape_draftkings()
    cs_results = scrape_caesars()
    bm_results = scrape_betmgm()
    bt_results = scrape_bet365()
    results = combine_results(fd_results, dk_results, cs_results, bm_results, bt_results)
    for conference in results['conference']:
        f.write(conference + "\n")
        f.write("Team,FanDuel,FD+,DraftKings,DK+,Caesars,CS+,BetMGM,BM+,Bet365,BT+,best odds\n")
        for team in sorted(results['conference'][conference]):
            write_book_odds(f, team, results['conference'][conference][team], ["FD", "DK", "CS", "BM", "BT"])
        f.write("\n")

    f.write("TOURNAMENT - YES\n")
    f.write("Team,FanDuel,FD+,DraftKings,DK+,Caesars,CS+,BetMGM,BM+,Bet365,BT+,best odds\n")
    for team in sorted(results['tournament']['Y']):
        write_book_odds(f, team, results['tournament']['Y'][team], ["FD", "DK", "CS", "BM", "BT"])
    f.write("\n")
    f.write("TOURNAMENT - NO\n")
    f.write("Team,FanDuel,FD+,DraftKings,DK+,Caesars,CS+,BetMGM,BM+,Bet365,BT+,best odds\n")
    for team in sorted(results['tournament']['N']):
        write_book_odds(f, team, results['tournament']['N'][team], ["FD", "DK", "CS", "BM", "BT"])
    f.write("\n")

    f.write("FINAL FOUR\n")
    f.write("Team,FanDuel,FD+,DraftKings,DK+,Caesars,CS+,BetMGM,BM+,Bet365,BT+,best odds\n")
    for team in sorted(results['final_four']):
        write_book_odds(f, team, results['final_four'][team], ["FD", "DK", "CS", "BM", "BT"])
    f.write("\n")

    f.write('CHAMPIONSHIP\n')
    f.write("Team,FanDuel,FD+,DraftKings,DK+,Caesars,CS+,BetMGM,BM+,Bet365,BT+,best odds\n")
    for team in sorted(results['championship']):
        write_book_odds(f, team, results['championship'][team], ["FD", "DK", "CS", "BM", "BT"])
    f.write("\n")
    print()
    print("Successfully wrote odds!")
    print()

if __name__ == "__main__":
    main()
