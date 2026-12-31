#!/usr/bin/env python3

from itertools import combinations, permutations, product
from datetime import date
import math

AUTO_MAXES = {"2020": 32, "2021": 31, "2022": 32, "2023": 32, "2024": 32, "2025": 31, "2026": 31, "2027": 32}
NUMBER_TEAMS = {"2020": 68, "2021": 68, "2022": 68, "2023": 68, "2024": 68, "2025": 68, "2026": 68, "2027": 76}
TEAM_COORDINATES_FILE = "lib/team_locations.txt"
MAX_REGION_GAP = 6      #largest allowed difference between regions' top four overall seeds, added up

#running counts and waiting lists used while build_bracket places teams
class BuildState:
    def __init__(self, auto_max, at_large_max):
        self.auto_max = auto_max
        self.at_large_max = at_large_max
        self.auto_count = 0
        self.at_large_count = 0
        self.auto_play_in_teams = list()
        self.auto_play_in_seeds = list()
        self.at_large_play_in_teams = list()
        self.at_large_play_in_seeds = list()
        #[team, seed line it failed on] for teams that have to move down
        self.saved_teams = list()

    #number of teams waiting to be placed in a play-in game on this seed line
    def play_ins_held(self, seed_num):
        return self.auto_play_in_seeds.count(seed_num) + self.at_large_play_in_seeds.count(seed_num)

#class to build a bracket from resume ratings of college basketball teams
class Builder:

    def __init__(self, m, year, teams, verbose, of, fws, fwr, rr, et, iss, it, cw, rtd, fu, mc):
        self.mens = m
        self.year = year
        self.teams = teams
        self.verbose = verbose
        self.outputfile = of
        self.first_weekend_sites = fws
        self.first_weekend_rankings = fwr
        self.region_rankings = rr
        self.eliminated_teams = et
        self.ineligible_sites = iss
        self.ineligible_teams = it
        self.conference_winners = cw
        self.reverse_team_dict = rtd
        self.first_weekend_coords = dict()
        self.site_coords = None
        #starting in 2027, the women place their top 16 teams in a strict S-curve
        self.s_curve = not self.mens and int(self.year) >= 2027
        self.future = fu
        self.monte_carlo = mc
        return

    #seed and print the field, including a bubble section
    def select_seed_and_print_field(self):
        curr_seed = 1
        num_curr_seed = 1
        curr_seed_max = 4
        at_large_bids = 0
        auto_bids = 0
        bubble_count = 0
        bubble_string = "BUBBLE: \n"
        AUTO_MAX = AUTO_MAXES[self.year]
        AT_LARGE_MAX = NUMBER_TEAMS[self.year] - AUTO_MAX
        
        for team in sorted(self.teams, key=lambda x: self.teams[x].score, reverse=True):
            at_large_bid = False
            if team in self.ineligible_teams:
                continue
            if team in self.eliminated_teams or (self.conference_winners[self.teams[team].conference] and \
                    self.conference_winners[self.teams[team].conference] != team):
                if at_large_bids < AT_LARGE_MAX:
                    at_large_bids += 1
                    at_large_bid = True
                    self.teams[team].at_large_bid = True
                elif bubble_count < 4:
                    bubble_string += (self.teams[team].team_out + " - First Four Out\n")
                    bubble_count += 1
                    self.teams[team].seed = "FFO"
                    continue
                elif bubble_count < 8:
                    bubble_string += (self.teams[team].team_out + " - Next Four Out\n")
                    bubble_count += 1
                    self.teams[team].seed = "NFO"
                    continue
                else:
                    continue
            else:
                if self.teams[team].conference != "Independent" and \
                        ((self.teams[team].conference in self.conference_winners and \
                        self.conference_winners[self.teams[team].conference] == team) or \
                        (self.conference_winners[self.teams[team].conference] == "" and \
                        team not in self.eliminated_teams and auto_bids < AUTO_MAX)):
                    auto_bids += 1
                    self.conference_winners[self.teams[team].conference] = team
                    self.teams[team].auto_bid = True
                else:
                    continue
            if not self.monte_carlo:
                print("(" + str(curr_seed) + ") " + self.teams[team].team_out, end="")
            if at_large_bid:
                if at_large_bids >= AT_LARGE_MAX - 11:
                    if (AT_LARGE_MAX - at_large_bids) % 2 == 1:
                        curr_seed_max += 1
                    bubble_string += (self.teams[team].team_out + " - Play-In Game\n")
                    if not self.monte_carlo:
                        print(" - Play-In Game")
                else:
                    if not self.monte_carlo:
                        print()
            else:
                if auto_bids >= AUTO_MAX - 12:
                    if (AUTO_MAX - auto_bids) % 2 == 1:
                        curr_seed_max += 1
                if not self.monte_carlo:
                    print("*")
            if num_curr_seed == curr_seed_max and curr_seed < 16:
                curr_seed += 1
                num_curr_seed = 1
                curr_seed_max = 4
            else:
                num_curr_seed += 1
        if not self.monte_carlo:
            print()
            print(bubble_string)

    #get the maximum length of a line when printing the bracket (two team names + their seeds + some buffer)
    def get_max_len(self):
        l = []
        for coords in [[0, 1], [3, 2]]:
            for seed in range(1, 17):
                l.append(len(self.regions[coords[0]][seed]) + len(self.regions[coords[1]][seed]))
        return 30 + max(l)

    #return a nicer-looking representation of a team's name, if one is present
    #param team: string containing a team's name
    def get_team_out(self, team):
        if "/" in team:
            return self.teams[team.split("/")[0]].team_out + "/" + self.teams[team.split("/")[1]].team_out
        return self.teams[team].team_out
    
    #construct a line of the bracket
    #param max_len: maximum length of a line containing two teams
    #param region_1: 0 or 3, corresponding to one of the regions on the left side of the bracket
    #param region_2: 1 or 2, corresponding to one of the regions on the right side of the bracket
    #param seed: seed of the teams to print
    def construct_line(self, max_len, region_1, region_2, seed):
        line = ""
        team_1 = self.get_team_out(self.regions[region_1][seed])
        team_2 = self.get_team_out(self.regions[region_2][seed])
        if (seed == 16) or ("/" not in team_1 and self.teams[self.regions[region_1][seed]].auto_bid):
            team_1 += "*"
        if (seed == 16) or ("/" not in team_2 and self.teams[self.regions[region_2][seed]].auto_bid):
            team_2 += "*"
        max_site_len = max([len(x) for x in self.first_weekend_name_to_num])
        line += " "*max_site_len + "(" + str(seed) + ") " + team_1 + \
                " "*(max_len - (len(team_1) + len(team_2)) - (len(str(seed)) + 3)*2) + \
                " (" + str(seed) + ") " + team_2 + "\n"
        if seed == 13:
            region_1_name = self.region_num_to_name[region_1]
            region_2_name = self.region_num_to_name[region_2]
            line += " "*(20 + max_site_len) + region_1_name + " "*max([max_len - (len(region_1_name) + len(region_2_name) + 40), 5]) + region_2_name
        elif seed == 16:
            site_1 = self.first_weekend_num_to_name[region_1][1]
            site_2 = self.first_weekend_num_to_name[region_2][1]
            line += site_1 + " "*(max_site_len - len(site_1) + 1) + " "*max_len + site_2
        elif seed == 12: 
            site_1 = self.first_weekend_num_to_name[region_1][4]
            site_2 = self.first_weekend_num_to_name[region_2][4]
            line += site_1 + " "*(max_site_len - len(site_1) + 1) + " "*max_len + site_2
        elif seed == 11: 
            site_1 = self.first_weekend_num_to_name[region_1][3]
            site_2 = self.first_weekend_num_to_name[region_2][3]
            line += site_1 + " "*(max_site_len - len(site_1) + 1) + " "*max_len + site_2
        elif seed == 10:
            site_1 = self.first_weekend_num_to_name[region_1][2]
            site_2 = self.first_weekend_num_to_name[region_2][2]
            line += site_1 + " "*(max_site_len - len(site_1) + 1) + " "*max_len + site_2
        return line

    #check if placing a team in a particular bracket location will follow all the rules
    #param team: name of team to attempt to place
    #param region_num: region number (0-3) to try to place the team in
    #param seed_num: seed number (1-16) to try to place the team in
    def check_rules(self, team, region_num, seed_num):
        if team == "":
            return True
        if "/" in team:
            return (self.check_rules(team.split("/")[0], region_num, seed_num) and \
                    self.check_rules(team.split("/")[1], region_num, seed_num))
        
        team_conference = self.teams[team].conference
        if self.mens and seed_num > 4:   #men's teams can't play at their home court
            first_weekend_site = self.first_weekend_num_to_name[region_num][self.get_host_seed(seed_num)]
            region_site = self.region_num_to_name[region_num]
            for site in [first_weekend_site, region_site]:
                #TODO I don't think women can play at their regional site either...
                if team in self.ineligible_sites[site]:
                    self.broken_rule = team + " can't play in " + site
                    if self.verbose:
                        print(team, "can't play in", site, "you silly goose")
                    return False

        #the top four teams from a conference must be in different regions if they are on the top four seed lines
        #the women dropped this rule starting in 2027
        separate_top_four = self.mens or int(self.year) < 2027
        if separate_top_four and self.conferences[team_conference].index(team) < 4 and seed_num <= 4:
            for test_team in self.conferences[team_conference][:3]:
                if test_team == team:
                    continue
                try:
                    if self.teams[test_team].region == region_num and self.teams[test_team].seed <= 4:
                        self.broken_rule = team + " and " + test_team + " are top-four teams from one conference"
                        if self.verbose:
                            print("multiple top four teams can't all go here", region_num, self.conferences[team_conference])
                        return False
                except AttributeError:      #there are two teams from this conference in the play-ins
                    continue

        #two teams from the same conference cannot meet before the...
            #...regional final (Elite 8) if they've played 3 times
            #...regional semifinal (Sweet 16) if they've played 2 times
            #...second round if they've played 1 time
        for test_team in self.conferences[team_conference]:
            if test_team == team:
                continue
            try:
                if self.teams[test_team].region != region_num or self.teams[test_team].region == -1:
                    continue
            except AttributeError:      #there are two teams from this conference in the play-ins
                continue
            if (team, test_team) in self.head_to_head:
                game_count = self.head_to_head[(team, test_team)]
            elif (test_team, team) in self.head_to_head:
                game_count = self.head_to_head[(test_team, team)]
            else:
                game_count = 0
                for game in self.teams[test_team].games:
                    if game.opponent == team:
                        game_count += 1
                if self.future:
                    for game in self.teams[test_team].future_games:
                        if game['opponent'] == team:
                            game_count += 1

            #the S-curve places the top 16 without regard to conference, so these rules can't apply between them
            if self.s_curve and seed_num <= 4 and self.teams[test_team].seed <= 4:
                continue

            if self.teams[test_team].seed + seed_num == 17: #first round matchup
                self.broken_rule = team + " and " + test_team + " meet in the first round (same conference)"
                if self.verbose:
                    print("teams are meeting too early in this region", region_num, team, test_team)
                return False
            #the NCAA may relax its principles for a conference with multiple teams among the last 12
            #at-large teams in the Opening Round. we only relax the two rules below
            if team_conference in self.relaxed_conferences:
                continue
            if game_count >= 2:     #sweet 16 matchup
                for seed_set in [[1, 16, 8, 9], [5, 12, 4, 13], [6, 11, 3, 14], [7, 10, 2, 15]]:
                    if self.teams[test_team].seed in seed_set and seed_num in seed_set \
                            and self.teams[test_team].seed != seed_num:
                        self.broken_rule = team + " and " + test_team + " can meet before the Sweet 16"
                        if self.verbose:
                            print("teams are meeting tooo early in this region", region_num, team, test_team)
                        return False
            if game_count >= 3:     #elite 8 matchup
                for seed_set in [[1, 16, 8, 9, 5, 12, 4, 13], [6, 11, 3, 14, 7, 10, 2, 15]]:
                    if self.teams[test_team].seed in seed_set and seed_num in seed_set \
                            and self.teams[test_team].seed != seed_num:
                        self.broken_rule = team + " and " + test_team + " can meet before the Elite 8"
                        if self.verbose:
                            print("teams are meeting toooo early in this region", region_num, team, test_team)
                        return False

        #Want to avoid regular season rematches in the first round
        if 17 - seed_num in self.regions[region_num]:
            for game in self.teams[team].games:
                if game.opponent == self.regions[region_num][17 - seed_num]:
                    self.broken_rule = team + " has a first-round rematch"
                    if self.verbose:
                        print("regular season rematch in the first round")
                    return False
        if self.future and 17 - seed_num in self.regions[region_num]:
            for game in self.teams[team].future_games:
                if game['opponent'] == self.regions[region_num][17 - seed_num]:
                    self.broken_rule = team + " has a first-round rematch"
                    if self.verbose:
                        print("regular season rematch in the first round")
                    return False

        return True

    #remove all teams from their seed lines in order to attempt to reorganize them
    #param seed_num: seed number to delete
    #returns: list of teams being deleted, list of [team, region_num, site_name] for each
    #TODO BUG: if a team gets bumped down past one play-in game, but not both, this breaks. the play-in matchup doesn't get deleted and saved
    def delete_and_save_seed(self, seed_num):
        teams_to_fix = list()
        sites = list()
        for region_num, region in enumerate(self.regions):
            if seed_num in region:
                save_team = region[seed_num]
                teams_to_fix.append(save_team)
                if "/" in save_team:
                    self.teams[save_team.split("/")[0]].region = -1
                    self.teams[save_team.split("/")[1]].region = -1
                    self.teams[save_team.split("/")[0]].seed = -1
                    self.teams[save_team.split("/")[1]].seed = -1
                else:
                    self.teams[save_team].region = -1
                    self.teams[save_team].seed = -1
                del region[seed_num]
                if seed_num < 5:
                    if seed_num in self.first_weekend_num_to_name[region_num]:
                        sites.append([save_team, region_num, self.first_weekend_num_to_name[region_num][seed_num]])
                        del self.first_weekend_num_to_name[region_num][seed_num]
        #if the seed wasn't fully filled out, put placeholders in
        while len(teams_to_fix) < 4:
            teams_to_fix.append("")
        if seed_num < 5:
            if self.verbose:
                print(seed_num, "Deleted", teams_to_fix, sites)
        return teams_to_fix, sites

    #check a permutation of four teams to see if the bracket can accept it
    #param perm: permutation of four teams on the same seed line
    #param seed_num: seed of teams
    def check_perm(self, perm, seed_num):
        for counter, perm_team in enumerate(perm):
            if not self.check_rules(perm_team, counter, seed_num):
                return False
        return True

    #insert a permutation of four teams into the bracket
    #param seed_num: seed of teams
    #param perm: permutation of four teams on the same seed line
    #param sites: saved locations of sites, if the seed is 1-4
    def save_and_print_perm(self, seed_num, perm, sites):
        for region_num in range(0, 4):
            team = perm[region_num]
            if not team:
                if seed_num in self.first_weekend_num_to_name[region_num]:
                    del self.first_weekend_num_to_name[region_num][seed_num]
                if seed_num in self.regions[region_num]:
                    del self.regions[region_num][seed_num]
                continue
            self.regions[region_num][seed_num] = team
            if "/" in team:
                self.teams[team.split("/")[0]].region = region_num
                self.teams[team.split("/")[1]].region = region_num
                self.teams[team.split("/")[0]].seed = seed_num
                self.teams[team.split("/")[1]].seed = seed_num
            else:
                self.teams[team].region = region_num
                self.teams[team].seed = seed_num
            if seed_num < 5:
                for team_site in sites:
                    if team_site[0] == team:
                        self.first_weekend_num_to_name[region_num][seed_num] = team_site[2]
                        self.first_weekend_name_to_num[team_site[2]][self.first_weekend_name_to_num[team_site[2]].index([team_site[1], seed_num])] = [region_num, seed_num]
                        team_site[1] = region_num
            if self.verbose:
                print("Placed (" + str(seed_num) + ") " + team + ": region (" + str(region_num) + ")")

    def get_host_seed(self, seed_num):
        if seed_num in [1, 16, 8, 9]:
            host_seed = 1
        elif seed_num in [4, 5, 12, 13]:
            host_seed = 4
        elif seed_num in [3, 6, 11, 14]:
            host_seed = 3
        elif seed_num in [2, 7, 10, 15]:
            host_seed = 2
        return host_seed

    #return a list of a team's regional preferences
    #param team: string of team to get preferences for
    #param seed_num: seed of team. if higher (i.e. lower number) than 5, use regional sites; otherwise, use first-weekend sites
    def get_region_order(self, team, seed_num):
        order = list()
        if seed_num < 5:
            for site in self.region_rankings[team]:
                order.append(self.region_name_to_num[site])
        else:
            #construct list of possible sites
            host_seed = self.get_host_seed(seed_num)
            possible_sites = list()
            for index, region in enumerate(self.first_weekend_num_to_name):
                try:
                    possible_sites.append(region[host_seed])
                except KeyError:
                    print(team, seed_num)
                    print(self.regions)
                    print(self.first_weekend_num_to_name)
                    raise KeyError
            if self.mens:
                for site in self.first_weekend_rankings[team]:
                    while site in possible_sites:
                        order.append(possible_sites.index(site))
                        possible_sites[possible_sites.index(site)] = ""
            else:   #womens
                site_distances = dict()
                for site in self.first_weekend_coords:
                    distance = math.sqrt((self.teams[team].latitude - self.first_weekend_coords[site][0])**2 + \
                            (self.teams[team].longitude - self.first_weekend_coords[site][1])**2)
                    site_distances[site] = distance
                site_order = list()
                for site in sorted(site_distances, key=lambda x: site_distances[x]):
                    site_order.append(site)
                for site in site_order:
                    while site in possible_sites:
                        order.append(possible_sites.index(site))
                        possible_sites[possible_sites.index(site)] = ""
        return order

    #trade two teams on the same seed line, along with their first weekend sites if they're top-four seeds
    #param seed_num: seed line of both teams
    #param region_1, region_2: region numbers to trade between
    def swap_regions(self, seed_num, region_1, region_2):
        self.regions[region_1][seed_num], self.regions[region_2][seed_num] = \
                self.regions[region_2][seed_num], self.regions[region_1][seed_num]
        for region_num in [region_1, region_2]:
            for team in self.regions[region_num][seed_num].split("/"):
                self.teams[team].region = region_num
        if seed_num < 5:
            site_1 = self.first_weekend_num_to_name[region_1][seed_num]
            site_2 = self.first_weekend_num_to_name[region_2][seed_num]
            index_1 = self.first_weekend_name_to_num[site_1].index([region_1, seed_num])
            index_2 = self.first_weekend_name_to_num[site_2].index([region_2, seed_num])
            self.first_weekend_name_to_num[site_1][index_1] = [region_2, seed_num]
            self.first_weekend_name_to_num[site_2][index_2] = [region_1, seed_num]
            self.first_weekend_num_to_name[region_1][seed_num] = site_2
            self.first_weekend_num_to_name[region_2][seed_num] = site_1

    #list the rules broken in one region
    def region_failures(self, region_num):
        failures = list()
        for seed_num, team in self.regions[region_num].items():
            if not self.check_rules(team, region_num, seed_num):
                failures.append((region_num, seed_num, self.broken_rule))
        return failures

    #the region a top-16 team belongs in: seed lines 1 and 3 run through the regions in order, 2 and 4 backward
    #param overall_seed: place on the seed list, 1 through 16
    def s_curve_region(self, overall_seed):
        line, place = divmod(overall_seed - 1, 4)
        return place if line % 2 == 0 else 3 - place

    #find one or two same-line swaps that leave fewer broken rules than we have now, and make them
    #param failures: list of broken rules for each region
    #param depth: how many swaps we're allowed to use
    #param target: number of broken rules we have to get below
    def improve_bracket(self, failures, depth, target):
        #lowest seeds move first. 1 seeds never move, so they keep their regional sites
        #on the S-curve, the top 16 never move
        for seed_num in range(16, 4 if self.s_curve else 1, -1):
            for region_1, region_2 in combinations(range(4), 2):
                if not (failures[region_1] or failures[region_2]):
                    continue
                if seed_num not in self.regions[region_1] or seed_num not in self.regions[region_2]:
                    continue
                self.swap_regions(seed_num, region_1, region_2)
                new_failures = list(failures)
                new_failures[region_1] = self.region_failures(region_1)
                new_failures[region_2] = self.region_failures(region_2)
                if sum(map(len, new_failures)) < target:
                    return new_failures
                if depth > 1:
                    result = self.improve_bracket(new_failures, depth - 1, target)
                    if result:
                        return result
                self.swap_regions(seed_num, region_1, region_2)
        return None

    #the placement code only checks the seed lines it's working on, so a reshuffle can break a rule for
    #a team placed earlier. recheck the whole bracket and swap teams on the same seed line until it passes
    def repair_bracket(self):
        failures = [self.region_failures(region_num) for region_num in range(4)]
        while any(failures):
            target = sum(map(len, failures))
            better = self.improve_bracket(failures, 1, target) or self.improve_bracket(failures, 2, target)
            if not better:
                break
            failures = better
        if not self.monte_carlo:
            for region_num, seed_num, rule in [failure for region in failures for failure in region]:
                print("WARNING: bracket rule broken (" + str(seed_num) + " seed, " + \
                        self.region_num_to_name[region_num] + " region): " + rule)

    #great-circle distance in miles from a team's campus to a site
    def miles_to_site(self, team, site):
        if self.site_coords is None:
            self.site_coords = dict()
            with open("lib/men/" + self.year + "/site_locations.txt") as f:
                for line in f:
                    latitude = float(line[line.find("[")+1:line.find(" N, ")-1])
                    longitude = float(line[line.find(" N, ")+4:line.find(" W]")-1])
                    self.site_coords[line[:line.find("[")]] = (math.radians(latitude), math.radians(longitude))
        latitude = math.radians(self.teams[team].latitude)
        longitude = math.radians(self.teams[team].longitude)
        site_latitude, site_longitude = self.site_coords[site]
        haversine = math.sin((site_latitude - latitude)/2)**2 + \
                math.cos(latitude)*math.cos(site_latitude)*math.sin((site_longitude - longitude)/2)**2
        return 2*3959*math.asin(math.sqrt(haversine))

    #extra miles traveled if the top-four seed on seed_num in from_region moves to region
    def added_travel(self, seed_num, from_region, region):
        if from_region == region:
            return 0
        #the team keeps its first weekend site, so only its regional changes
        team = self.regions[from_region][seed_num]
        miles = self.miles_to_site(team, self.region_num_to_name[region]) - \
                self.miles_to_site(team, self.region_num_to_name[from_region])
        #the lower seeds in its pod stay in their region, so their first weekend site changes
        old_site = self.first_weekend_num_to_name[region][seed_num]
        new_site = self.first_weekend_num_to_name[from_region][seed_num]
        for pod_seed, matchup in self.regions[region].items():
            if pod_seed > 4 and self.get_host_seed(pod_seed) == seed_num:
                pod_teams = matchup.split("/")    #only one opening round team gets there, so average them
                miles += sum(self.miles_to_site(x, new_site) - self.miles_to_site(x, old_site) \
                        for x in pod_teams) / len(pod_teams)
        return miles

    #rearrange one seed line
    #param seed_num: seed line to rearrange
    #param line: the four teams of that line, in the region order we want
    def arrange_line(self, seed_num, line):
        for region_num in range(4):
            if self.regions[region_num][seed_num] != line[region_num]:
                other = next(r for r in range(4) if self.regions[r][seed_num] == line[region_num])
                self.swap_regions(seed_num, region_num, other)

    #the overall seeds of each region's top four teams should add up to nearly the same number. if they don't,
    #rearrange seed lines 2-4 in the way that adds the least travel and breaks no new rules
    def balance_regions(self):
        field = sorted([team for team in self.teams if self.teams[team].auto_bid or self.teams[team].at_large_bid], \
                key=lambda x: self.teams[x].score, reverse=True)
        rank = {team: index + 1 for index, team in enumerate(field)}
        lines = {seed_num: [self.regions[r][seed_num] for r in range(4)] for seed_num in range(1, 5)}
        totals = [sum(rank[lines[seed_num][r]] for seed_num in lines) for r in range(4)]
        gap = max(totals) - min(totals)
        if gap <= MAX_REGION_GAP:
            return

        #every order of each line. order[r] is the region whose team moves to region r
        options = dict()
        for seed_num in [2, 3, 4]:
            options[seed_num] = list()
            for order in permutations(range(4)):
                #never move a team into a regional it's barred from
                if any(order[r] != r and lines[seed_num][order[r]] in self.ineligible_sites[self.region_num_to_name[r]] \
                        for r in range(4)):
                    continue
                travel = sum(self.added_travel(seed_num, order[r], r) for r in range(4))
                moved = sum(order[r] != r for r in range(4))
                options[seed_num].append((travel, moved, [rank[lines[seed_num][r]] for r in order], order))

        balanced = list()
        ones = [rank[team] for team in lines[1]]
        for two, three, four in product(options[2], options[3], options[4]):
            totals = [ones[r] + two[2][r] + three[2][r] + four[2][r] for r in range(4)]
            if max(totals) - min(totals) <= MAX_REGION_GAP:
                balanced.append((two[0] + three[0] + four[0], two[1] + three[1] + four[1], \
                        two[3], three[3], four[3]))

        #whether a region passes depends only on which teams it holds, so only check each combination once
        cache = dict()
        def broken_rules(orders, region_num):
            key = (region_num,) + tuple(order[region_num] for order in orders)
            if key not in cache:
                for seed_num, order in zip([2, 3, 4], orders):
                    self.arrange_line(seed_num, [lines[seed_num][r] for r in order])
                cache[key] = len(self.region_failures(region_num))
            return cache[key]

        unchanged = [(0, 1, 2, 3)]*3
        broken = sum(broken_rules(unchanged, r) for r in range(4))
        best = unchanged
        for travel, moved, *orders in sorted(balanced):
            if sum(broken_rules(orders, r) for r in range(4)) <= broken:
                best = orders
                break
        for seed_num, order in zip([2, 3, 4], best):
            self.arrange_line(seed_num, [lines[seed_num][r] for r in order])
        if best != unchanged:
            return

        if not self.monte_carlo:
            print("WARNING: couldn't balance the regions; the gap between strongest and weakest is " + str(gap))

    def teams_played(self, team_1, team_2):
        for game in self.teams[team_1].games:
            if game.opponent == team_2:
                return True
        if self.future:
            for game in self.teams[team_1].future_games:
                if game['opponent'] == team_2:
                    return True
        return False

    #create matchups for the play-in games. avoid regular season rematches and, if possible,
    #matching up two teams from a conference
    #param teams: a list of twelve team names in the play-in, in seed order
    def get_play_in_matchups(self, teams):
        def conflict(team_1, team_2):
            return self.teams[team_1].conference == self.teams[team_2].conference or \
                self.teams_played(team_1, team_2)

        for index in range(0, len(teams), 2):
            #if no swap avoids both problems, settle for just avoiding a rematch
            for rule in (conflict, self.teams_played):
                if not rule(teams[index], teams[index+1]):
                    break
                #try the closest teams below first, then the ones above
                others = list(range(index + 2, len(teams))) + list(range(index - 1, -1, -1))
                for other in others:
                    partner = other ^ 1 #the team currently matched up with other
                    if not rule(teams[index], teams[other]) and not conflict(teams[index+1], teams[partner]):
                        if self.verbose:
                            print("switching", teams[index+1], teams[other])
                        teams[index+1], teams[other] = teams[other], teams[index+1]
                        break
                else:
                    continue
                break
        return [teams[i:i+2] for i in range(0, len(teams), 2)]
    
    #find play-in teams a spot in the bracket and place them there
    #param teams: a list of four team names in the play-in
    #param seeds: the four seeds these teams will receive
    def place_play_in(self, teams, seeds):
        matchups = self.get_play_in_matchups(teams)
        save_teams = list()

        for index, matchup in enumerate(matchups):
            matchup_teams = '/'.join(matchup)
            region_order = self.get_region_order(matchup[0], seeds[index*2])
            save_team, region_num = self.find_team_spot(matchup_teams, \
                self.get_region_num(seeds[index*2], region_order[0], region_order), seeds[index*2],\
                region_order)
            if region_num != -1:
                self.place_team(region_num, seeds[index*2], matchup_teams)
                if self.verbose:
                    print("Placed (" + str(seeds[index*2]) + ") " + matchup_teams + \
                        ": region (" + str(region_num) + ") " + self.region_num_to_name[region_num])
            else:
                save_teams.append(save_team)

        return save_teams

    def replace_from_sites(self, seed_num, sites):
        for team in sites:
            team_name = team[0]
            region_num = team[1]
            site_name = team[2]
            self.regions[region_num][seed_num] = team_name
            self.first_weekend_name_to_num[site_name].append([region_num, seed_num])
            self.first_weekend_num_to_name[region_num][seed_num] = site_name
            self.teams[team_name].region = region_num
            self.teams[team_name].seed = seed_num
 
    #find a place in the bracket where a team can fit
    #param team: string of team to place
    #param region_num: region number (0-3) to try to place the team in
    #param seed_num: seed number (1-16) to try to place the team in
    #param region_order: ordered list of a team's region preferences
    #returns: the team if we weren't able to place it, the region_num if we were
    def find_team_spot(self, team, region_num, seed_num, region_order):
        save_team = ()
        bad_regions = set()
        check_switch = False
        orig_region_num = region_num
        
        while not self.check_rules(team, region_num, seed_num):
            if len(save_team):
                return save_team, -1
            if self.verbose:
                print('rules failed for', str(region_num))
            bad_regions.add(region_num)
            region_num = region_order[(region_order.index(region_num)+1) % 4]
            if self.verbose:
                print('edited region to', region_num)

            #find a region that doesn't have this seed in it (or, if switching is on, try to switch that team for current team)
            while seed_num in self.regions[region_num]:
                if self.verbose:
                    print('already this seed in', str(region_num))
                new_team = self.regions[region_num][seed_num]
                if check_switch and self.check_rules(team, region_num, seed_num) and \
                        self.check_rules(new_team, orig_region_num, seed_num):
                    self.regions[orig_region_num][seed_num] = new_team
                    if "/" in new_team:
                        self.teams[new_team.split('/')[0]].region = orig_region_num
                        self.teams[new_team.split('/')[1]].region = orig_region_num
                    else:
                        self.teams[new_team].region = orig_region_num
                    if seed_num < 5:
                        site = self.first_weekend_num_to_name[region_num][seed_num]
                        self.first_weekend_num_to_name[orig_region_num][seed_num] = site
                        del self.first_weekend_num_to_name[region_num][seed_num]
                        self.first_weekend_name_to_num[site][self.first_weekend_name_to_num[site].index([region_num, seed_num])] = [orig_region_num, seed_num]
                    if self.verbose:
                        print("Switched (" + str(seed_num) + ") " + new_team + " to: region (" + str(orig_region_num) + ") " + self.region_num_to_name[orig_region_num])
                    bad_regions = set()
                    break
                bad_regions.add(region_num)

                #if we've tried every region, try something else
                if len(bad_regions) == 4:
                    break

                #otherwise, try another region for this team
                region_num = region_order[(region_order.index(region_num)+1) % 4]
                if self.verbose:
                    print('changed region to', region_num)

            #if we haven't tried to switch teams with each other yet, try that
            if len(bad_regions) == 4 and check_switch == False:
                check_switch = True
                if self.verbose:
                    print('turned switch on')
                bad_regions = set()
                region_num = orig_region_num
                continue

            #if we have tried to switch teams, try every permutation for the current seed
            if len(bad_regions) == 4 and check_switch == True:
                if self.verbose:
                    print("can't make just one switch to fix this. Let's try to brute force it.")
                reorg_seed = seed_num
                teams_to_fix, sites = self.delete_and_save_seed(seed_num)
                if team not in teams_to_fix:
                    teams_to_fix[-1] = team
                if "/" in team:
                    for play_in_team in team.split("/"):
                        self.teams[play_in_team].region = -1
                        self.teams[play_in_team].seed = -1
                else:
                    self.teams[team].region = -1
                    self.teams[team].seed = -1
                found_perm = False
                for perm in permutations(teams_to_fix):
                    if self.check_perm(perm, seed_num):
                        self.save_and_print_perm(seed_num, perm, sites)
                        region_num = perm.index(team)
                        found_perm = True
                        break

                #if no permutation works, work backward through the seed list trying every permutation of those seeds as well as ours
                if not found_perm:
                    found_perm, save_team, region_num = self.try_reorganize(team, seed_num, reorg_seed, teams_to_fix, \
                            sites)
                    if save_team:
                        break
        return save_team, region_num

    #recurse up the seed list, trying to brute-force a fix to fit all of the teams in the bracket
    def try_reorganize(self, team, seed_num, reorg_seed, teams_to_fix, sites):
        tries = 0
        curr_reorg_max = 3  #lowest-numbered seed to try reorganizing
        while True:
            reorg_seed -= 1
            if reorg_seed < curr_reorg_max:
                #run through it 100 times
                tries += 1
                if tries <= 100:
                    #don't want to mess up region positioning if possible
                    if self.verbose:
                        print("Retrying from beginning")
                    reorg_seed = seed_num
                else:
                    tries = 0
                    curr_reorg_max -= 1     #can start trying to reorganize with lower seeds as we go
                    if curr_reorg_max < 3:
                        save_team = [team, seed_num]
                        if self.verbose:
                            print("moving", team, "down from", seed_num)
                        for fixing_count, fixing_team in enumerate(teams_to_fix):
                            if fixing_team and fixing_team != team:
                                self.regions[fixing_count][seed_num] = fixing_team
                        return False, save_team, -1
            if reorg_seed == curr_reorg_max:    #we've gone as far as we can go
                if self.verbose:
                    print("Moving", team, "down from", seed_num)
                if seed_num < 5:
                    self.replace_from_sites(seed_num, sites)
                else:
                    index = 3
                    while index > 0:
                        if teams_to_fix[index]:
                            teams_to_fix[index] = ""
                            break
                        index -= 1
                    for perm in permutations(teams_to_fix):
                        if self.verbose:
                            print(perm)
                        if self.check_perm(perm, seed_num):
                            self.save_and_print_perm(seed_num, perm, [])
                            return False, [team, seed_num], -1
                    
                    #oops, we messed up the bracket such that we can't fit the original teams back in. hopefully we can fix it.
                    found_perm, _, region_num = self.try_reorganize(teams_to_fix[0], seed_num, reorg_seed, teams_to_fix, \
                            sites)
                    if found_perm:
                        return False, [team, seed_num], -1
                    raise IndexError
                return False, [team, seed_num], -1
            if self.verbose:
                print('trying the next seed up', reorg_seed)
            original_line = [region.get(reorg_seed, "") for region in self.regions]
            other_teams_to_fix, other_sites = self.delete_and_save_seed(reorg_seed)
            perm_to_save = list()
            for other_perm in permutations(other_teams_to_fix):
                if self.check_perm(other_perm, reorg_seed):
                    self.save_and_print_perm(reorg_seed, other_perm, other_sites)
                    perm_to_save = other_perm
                    for perm in permutations(teams_to_fix):
                        if self.check_perm(perm, seed_num):
                            self.save_and_print_perm(seed_num, perm, sites)
                            region_num = perm.index(team)
                            return True, [], region_num
            #if nothing worked, save the most recent successful try for this seed and recurse up the seed list
            #this also allows us to loop back through the seeds and have different results
            if perm_to_save:
                self.save_and_print_perm(reorg_seed, perm_to_save, other_sites)
            else:
                #no order of this line passes right now. put it back; repair_bracket checks it at the end
                self.save_and_print_perm(reorg_seed, original_line, other_sites)
        return True, [], region_num

    #actually place a team in the bracket after finding a spot for it
    #param region_num: region in which to place the team
    #param seed_num: seed at which to place the team
    #param team: string of team name
    def place_team(self, region_num, seed_num, team):
        self.regions[region_num][seed_num] = team
        if "/" in team:
            self.teams[team.split('/')[0]].region = region_num
            self.teams[team.split('/')[0]].seed = seed_num
            self.teams[team.split('/')[1]].region = region_num
            self.teams[team.split('/')[1]].seed = seed_num
        else:
            self.teams[team].region = region_num
            self.teams[team].seed = seed_num

    #find the first region (according to a team's preferences) that has an empty spot
    #param seed_num: seed at which to place the team
    #param region_num: region in which to attempt to place the team
    #param region_order: order of a team's preferences
    def get_region_num(self, seed_num, region_num, region_order):
        while seed_num in self.regions[region_num]:
            if seed_num > 1:
                try:
                    region_num = region_order[region_order.index(region_num)+1]
                except IndexError:
                    print(seed_num, region_order, region_num)
                    print(self.regions)
                    raise IndexError
            else:
                region_num = (region_num + 1) % 4
        return region_num

    def save_play_in_team(self, team_list, seed_list, team, seed_num):
        team_list.append(team)
        seed_list.append(seed_num)
        self.teams[team].play_in = True

    #choose a regional site that a #1 seed will play at
    def choose_regional(self, team, region_num):
        for site_name in self.region_rankings[team]:
            if site_name not in self.region_name_to_num and \
                    (not self.first_weekend_sites or team not in self.ineligible_sites[site_name]):
                self.region_name_to_num[site_name] = region_num
                self.region_num_to_name[region_num] = site_name
                if self.verbose:
                    print(site_name, "chosen for", region_num)
                return

        #only regional left is ineligible
        for site_name in self.region_rankings[team]:
            if site_name not in self.region_name_to_num:
                open_site = site_name
                break
        for switch_index in range(2, -1, -1):
            switch_site = self.region_num_to_name[switch_index]
            if team not in self.ineligible_sites[switch_site]:
                self.region_name_to_num[switch_site] = 3
                self.region_name_to_num[open_site] = switch_index
                self.region_num_to_name[3] = switch_site
                self.region_num_to_name[switch_index] = open_site
                if self.verbose:
                    print(site_name, "chosen for", region_num)
                return
    
    #choose a first weekend site that a #1-#4 seed will be the highest-seeded team at
    def choose_first_weekend(self, team, region_num, seed_num, team_index):
        if self.mens:
            for site_name in self.first_weekend_rankings[team]:
                if site_name in self.first_weekend_sites and team not in self.ineligible_sites[site_name]:
                    if self.verbose:
                        print("Choosing", site_name)
                    self.first_weekend_sites.remove(site_name)
                    if site_name in self.first_weekend_name_to_num:
                        self.first_weekend_name_to_num[site_name].append([region_num, seed_num])
                    else:
                        self.first_weekend_name_to_num[site_name] = [[region_num, seed_num]]
                    self.first_weekend_num_to_name[region_num][seed_num] = site_name
                    break
            if seed_num not in self.first_weekend_num_to_name[region_num]:
                if self.verbose:
                    print("no remaining sites work for", team)
                #couldn't choose a site bc the only site left is one where a team is ineligible to play at
                sorted_teams = sorted(self.teams, key=lambda x: self.teams[x].score, reverse=True)
                check_team_index = team_index
                #grab previously-placed team. thanks for making this difficult, BYU
                while True:
                    check_team_index -= 1
                    team_to_switch = self.teams[sorted_teams[check_team_index]]
                    if self.verbose:
                        print("try to switch with", team_to_switch.team_out)
                    if self.teams[sorted_teams[check_team_index]].seed < 1: #team hasn't been placed
                        continue
                    team_switch_site = self.first_weekend_num_to_name[team_to_switch.region][team_to_switch.seed]
                    if team_switch_site in self.first_weekend_sites: #we already know the team can't go there
                        continue
                    if team in self.ineligible_sites[team_switch_site]: #BYU, you can't go here either
                        continue
                    self.do_site_switch(team_to_switch, team_switch_site, self.first_weekend_sites[0], region_num, seed_num)
                    break

        else:   #womens
            site_name = self.get_team_out(team)
            self.first_weekend_name_to_num[site_name] = [[region_num, seed_num]]
            self.first_weekend_num_to_name[region_num][seed_num] = site_name
            f = open(TEAM_COORDINATES_FILE)
            for line in f:
                site_team = line[:line.find("[")]
                if site_team == team:
                    latitude = float(line[line.find("[")+1:line.find(" N, ")-1])
                    longitude = float(line[line.find(" N, ")+4:line.find(" W]")-1])
                    break
            self.first_weekend_coords[site_name] = [latitude, longitude]
               
    def do_site_switch(self, team_to_switch, team_switch_site, remaining_site, region_num, seed_num):
        self.first_weekend_num_to_name[region_num][seed_num] = team_switch_site
        coord_index = 0
        switch_site_list = self.first_weekend_name_to_num[team_switch_site]
        while coord_index < len(switch_site_list):
            if switch_site_list[coord_index][0] == team_to_switch.region and switch_site_list[coord_index][1] == team_to_switch.seed:
                del self.first_weekend_name_to_num[team_switch_site][coord_index]
                break
            coord_index += 1
        self.first_weekend_name_to_num[team_switch_site].append([region_num, seed_num])
                
        self.first_weekend_num_to_name[team_to_switch.region][team_to_switch.seed] = remaining_site
        if remaining_site not in self.first_weekend_name_to_num:
            self.first_weekend_name_to_num[remaining_site] = [[team_to_switch.region, team_to_switch.seed]]
        else:
            self.first_weekend_name_to_num[remaining_site].append([team_to_switch.region, team_to_switch.seed])

    #create a bracket based on the ordered team scores
    #clear out any previous bracket and return every team, ordered by score
    def reset_bracket(self):
        self.regions = [dict(), dict(), dict(), dict()]
        self.region_num_to_name = dict()
        self.region_name_to_num = dict()
        self.first_weekend_num_to_name = [dict(), dict(), dict(), dict()]
        self.first_weekend_name_to_num = dict()
        self.conferences = dict()
        self.seed_list = list()
        self.head_to_head = dict()

        sorted_teams = sorted(self.teams, key=lambda x: self.teams[x].score, reverse=True)

        #conferences with two or more of the last 12 at-large teams
        last_at_large = [self.teams[team].conference for team in sorted_teams if self.teams[team].at_large_bid][-12:]
        self.relaxed_conferences = {conf for conf in last_at_large if last_at_large.count(conf) >= 2}
        return sorted_teams

    #number of regions that already have a team on this seed line
    def regions_filled(self, seed_num):
        return sum(seed_num in region for region in self.regions)

    #the highest seed line that is still open for this team
    def next_seed_line(self, team, state):
        #a new play-in team can join a half-filled play-in game. a team we moved down can't
        moved = state.saved_teams and state.saved_teams[0][0] == team
        seed_num = 0
        filled = 4
        while filled == 4 and seed_num < 16:
            seed_num += 1
            held = state.play_ins_held(seed_num)
            can_join = not moved and (self.teams[team].at_large_bid or \
                    (self.teams[team].auto_bid and seed_num > 14))
            play_in_games = held//2 if can_join else (held + 1)//2
            filled = self.regions_filled(seed_num) + play_in_games
        return seed_num

    #the seed line passed in was worked out for the next team, which might join a half-filled
    #play-in game. a team we moved down can't, so find the first line with room for it
    def first_line_with_room(self, seed_num, state):
        while seed_num < 16 and self.regions_filled(seed_num) + (state.play_ins_held(seed_num) + 1)//2 >= 4:
            seed_num += 1
        return seed_num

    #a team's region preferences and the first region to try
    def preferred_region(self, team, seed_num, team_index):
        if seed_num == 1:
            return list(), team_index
        region_order = self.get_region_order(team, seed_num)
        try:
            return region_order, region_order[0]
        except IndexError:
            print(team, seed_num)
            print(self.regions)
            print(self.first_weekend_num_to_name)
            raise IndexError

    #count a team against its bid type
    def count_bid(self, team, state):
        if self.teams[team].auto_bid:
            state.auto_count += 1
        if self.teams[team].at_large_bid:
            state.at_large_count += 1

    #pick the sites that come with a spot on the top four seed lines
    def choose_sites(self, team, region_num, seed_num, team_index):
        #if we're placing the top seed, pick a regional site for it
        if seed_num == 1:
            self.choose_regional(team, region_num)

        #if we're placing a top-4 seed, pick a first weekend site for it
        if seed_num < 5:
            self.choose_first_weekend(team, region_num, seed_num, team_index)

    #on the S-curve, a top-16 team's spot depends only on where it is on the seed list
    def place_on_s_curve(self, team, seed_num, team_index):
        region_num = self.s_curve_region(len(self.seed_list))
        self.place_team(region_num, seed_num, team)
        self.choose_sites(team, region_num, seed_num, team_index)

    #we had to move a play-in matchup down a seed
    def place_moved_play_in(self, matchup, seed_num, state):
        region_order = self.get_region_order(matchup.split("/")[0], seed_num)
        save_team, region_num = self.find_team_spot(matchup, \
                self.get_region_num(seed_num, region_order[0], region_order), seed_num, region_order)
        if len(save_team):
            state.saved_teams.append(save_team)
        else:
            self.place_team(region_num, seed_num, matchup)

    #the last 12 at-large and last 12 automatic teams are saved up and placed all together,
    #once we have all of them. returns False if this team isn't one of those
    def hold_for_play_in(self, team, seed_num, state, placing_saved_team):
        if self.teams[team].at_large_bid and state.at_large_count >= state.at_large_max - 12 \
                and not placing_saved_team:
            self.save_play_in_team(state.at_large_play_in_teams, state.at_large_play_in_seeds, team, seed_num)
            if state.at_large_count == state.at_large_max - 1:
                save_teams = self.place_play_in(state.at_large_play_in_teams, state.at_large_play_in_seeds)
                if len(save_teams):
                    if self.verbose:
                        print("problems with", save_teams, self.regions)
                    state.saved_teams.extend(save_teams)
                state.at_large_play_in_teams = list()
                state.at_large_play_in_seeds = list()
            state.at_large_count += 1
            return True

        if self.teams[team].auto_bid and state.auto_count >= state.auto_max - 12:
            self.save_play_in_team(state.auto_play_in_teams, state.auto_play_in_seeds, team, seed_num)
            if state.auto_count == state.auto_max - 1:
                self.place_play_in(state.auto_play_in_teams, state.auto_play_in_seeds)
            state.auto_count += 1
            return True

        return False

    #follow the rules to place a team on its seed line. returns None if it was placed,
    #or the team and seed to try again later if it wasn't
    def place_in_region(self, team, seed_num, team_index):
        region_order, region_num = self.preferred_region(team, seed_num, team_index)

        #get a region that is empty for the current seed
        region_num = self.get_region_num(seed_num, region_num, region_order)
        save_team, region_num = self.find_team_spot(team, region_num, seed_num, region_order)

        if len(save_team) and save_team[0] == team:
            for region in self.regions:
                if seed_num in region and region[seed_num] == team:
                    del region[seed_num]
            return save_team

        self.place_team(region_num, seed_num, team)
        self.choose_sites(team, region_num, seed_num, team_index)
        if self.verbose:
            print("Placed (" + str(seed_num) + ") " + team + \
                    ": region (" + str(region_num) + ") " + self.region_num_to_name[region_num])
            print()
        return None

    #enforce the whole-bracket rules once every team is in, then print
    def finish_bracket(self):
        #reshuffling the lower seeds can reorder seed lines 3 and 4, so put the S-curve back
        if self.s_curve:
            for seed_num in [2, 3, 4]:
                line = [""]*4
                for overall_seed in range(4*seed_num - 3, 4*seed_num + 1):
                    line[self.s_curve_region(overall_seed)] = self.seed_list[overall_seed - 1][0]
                self.arrange_line(seed_num, line)

        self.repair_bracket()
        if self.mens:
            self.balance_regions()

        #this raises KeyError if the bracket is incomplete, even when we aren't printing it
        try:
            max_len = self.get_max_len()
        except KeyError:
            print(self.regions)
            raise KeyError
        if not self.monte_carlo:
            self.print_bracket_lines(max_len)

    def print_bracket_lines(self, max_len):
        print()
        for region_nums in [[0, 1], [3, 2]]:
            for seed_num in [1, 16, 8, 9, 5, 12, 4, 13, 6, 11, 3, 14, 7, 10, 2, 15]:
                print(self.construct_line(max_len, region_nums[0], region_nums[1], seed_num))

    def build_bracket(self):
        #traverse seed list, placing teams in bracket as you go
        sorted_teams = self.reset_bracket()
        state = BuildState(AUTO_MAXES[self.year], NUMBER_TEAMS[self.year] - AUTO_MAXES[self.year])
        team_index = 0
        while team_index < len(sorted_teams):
            team = sorted_teams[team_index]
            if not (self.teams[team].auto_bid or self.teams[team].at_large_bid):
                team_index += 1
                continue

            seed_num = self.next_seed_line(team, state)
            moved_seed = self.first_line_with_room(seed_num, state)

            #if we moved a team down a seed line and are now past that line, try to place it
            placing_saved_team = bool(state.saved_teams) and \
                    state.saved_teams[0][1] not in (seed_num, moved_seed)
            if placing_saved_team:
                seed_num = moved_seed
                if self.verbose:
                    print("now that we're at", seed_num, "trying", state.saved_teams[0])
                team = state.saved_teams.pop(0)[0]
                #we still have to come back to the team we were about to place
                if "/" not in team:
                    team_index -= 1
            else:
                self.conferences.setdefault(self.teams[team].conference, list()).append(team)
                self.seed_list.append((team, self.teams[team].team_out))

            if self.verbose:
                print("placing", team, seed_num)

            #only a play-in matchup we moved down has a "/" here
            if "/" in team:
                self.place_moved_play_in(team, seed_num, state)
                continue

            if self.s_curve and len(self.seed_list) <= 16 and not placing_saved_team:
                self.place_on_s_curve(team, seed_num, team_index)
                self.count_bid(team, state)
            elif not self.hold_for_play_in(team, seed_num, state, placing_saved_team):
                save_team = self.place_in_region(team, seed_num, team_index)
                if not placing_saved_team:
                    self.count_bid(team, state)
                #if the team can't be placed at the current seed, save it
                if save_team:
                    state.saved_teams.append(save_team)
            team_index += 1

        self.finish_bracket()

    def projection_type(self):
        if self.future:
            return "Projected Selection Sunday Bracket"
        return "Projected Bracket (if the season ended today)"

    def output_meta(self, f, title, styling_path=""):
        f.write('<!DOCTYPE html>\n\n')
        f.write('<html>\n')
        f.write('<head>\n')
        f.write('  <title>' + title + '</title>\n')
        f.write('  <link rel="icon" type="image/x-icon" href="' + styling_path + 'assets/chergieball.ico">\n')
        f.write('  <link rel="stylesheet" href="' + styling_path + 'styling.css">\n')
        f.write('</head>\n\n')
 
    def output_link_row(self, f, styling_path=""):
        f.write('<div class="link_row">\n')
        f.write('  <nav>\n')
        f.write('    <ul class="link_list">\n')
        f.write('      <li>\n')
        f.write('        <img src=' + styling_path + 'assets/chergieball.ico height="50px" style="padding-top: 5px;"></img>\n')
        f.write('      </li>\n')
        f.write('      <li class="non_image_element">\n')
        f.write('        <b style="font-size: 20px;">Charlie Hergenrother\'s Bracketology</b>\n')
        f.write('      </li>\n')
        f.write('      <li class="non_image_element dropdown_element">\n')
        f.write('        <button class="dropdown_button">Men\'s Bracketology</button>\n')
        f.write('        <div class="dropdown_content">\n')
        f.write('          <a href="' + styling_path + 'men.html">Men\'s Bracket</a>\n')
        f.write('          <a href="' + styling_path + 'menfuture.html">Men\'s Future Bracket</a>\n')
        f.write('          <a href="' + styling_path + 'menresumes.html">Men\'s Resumes</a>\n')
        f.write('          <a href="' + styling_path + 'menschedule.html">Men\'s Schedule</a>\n')
        f.write('          <a href="' + styling_path + 'menprojections.html">Men\'s Projections</a>\n')
        f.write('          <a href="' + styling_path + 'menteams.html">Men\'s Teams</a>\n')
        f.write('          <a href="' + styling_path + 'bestbets.html">Men\'s Best Bets</a>\n')
        f.write('        </div>\n')
        f.write('      </li>\n')
        f.write('      <li class="non_image_element dropdown_element">\n')
        f.write('        <button class="dropdown_button">Women\'s Bracketology</button>\n')
        f.write('        <div class="dropdown_content">\n')
        f.write('          <a href="' + styling_path + 'women.html">Women\'s Bracket</a>\n')
        f.write('          <a href="' + styling_path + 'womenfuture.html">Women\'s Future Bracket</a>\n')
        f.write('          <a href="' + styling_path + 'womenresumes.html">Women\'s Resumes</a>\n')
        f.write('          <a href="' + styling_path + 'womenschedule.html">Women\'s Schedule</a>\n')
        f.write('          <a href="' + styling_path + 'womenprojections.html">Women\'s Projections</a>\n')
        f.write('          <a href="' + styling_path + 'womenteams.html">Women\'s Teams</a>\n')
        f.write('        </div>\n')
        f.write('      </li>\n')
        f.write('      <li class="non_image_element link_element">\n')
        f.write('        <a href="' + styling_path + 'about.html">About</a>\n')
        f.write('      </li>\n')
        f.write('    </ul>\n')
        f.write('  </nav>\n')
        f.write('</div>\n')
 
    def output_bracket(self):
        site_seed_lines = {8: 1, 4: 4, 3: 3, 2: 2}
        f = open(self.webfile, "w")
        if self.mens:
            team_pages_path = "team_pages"
        else:
            team_pages_path = "team_pagesw"
        title = "Men's " if self.mens else "Women's "
        title += "Future Bracket" if self.future else "Bracket"
        self.output_meta(f, title)
        self.output_link_row(f)
        f.write('<body>\n\n')
        f.write('<div class="title_row">\n')
        f.write('  <h3> ' + self.projection_type() + '</h3>\n')
        f.write('</div>\n')
        f.write('<div class="date_row">\n')
        f.write('  <h4>Updated: ' + date.today().strftime("%m/%d/%y") + '</h4>\n')
        f.write('</div>\n')
        f.write('<div class="bracket_container">\n')
        f.write('  <div class="region_column column1">\n')
        for region_num in [0, 3, 1, 2]:
            if region_num == 1:
                f.write('  </div>\n')
                f.write('  <div class="region_column column2">\n')
            f.write('    <div class="table_container" id="region' + str(region_num) + '">\n')
            f.write('      <h2 class="region_header">' + self.region_num_to_name[region_num] + '</h2>\n')
            f.write('      <table class="region_table">\n')
            if region_num in [0, 3]:
                f.write('        <colgroup><col class="siteleftcol"><col class="seedcol"><col class="logocol"><col></colgroup>\n')
            else:
                f.write('        <colgroup><col class="seedcol"><col class="logocol"><col><col class="siterightcol"></colgroup>\n')
            f.write('        <tbody>\n')
            for seed_num in [1, 16, 8, 9, 5, 12, 4, 13, 6, 11, 3, 14, 7, 10, 2, 15]:
                if seed_num in [1, 16, 8, 9, 6, 11, 3, 14]:
                    f.write('          <tr class="bracket_row gray_row">')
                else:
                    f.write('          <tr class="bracket_row">')
                if region_num in [0, 3]:
                    f.write('<td>')
                    if seed_num in [8, 4, 3, 2]:
                        f.write(self.first_weekend_num_to_name[region_num][site_seed_lines[seed_num]])
                    f.write('</td>')
                team = self.regions[region_num][seed_num]
                f.write('<td>(' + str(seed_num) + ')</td>')
                
                if "/" not in team:
                    f.write('<td><img class="team_logo" src=assets/' + team + '.webp></img></td><td><a href="' + \
                            team_pages_path + '/' + team + '.html">' + self.get_team_out(team) + '</a>')
                    if self.teams[team].auto_bid:
                        f.write("*")
                    f.write(" (" + self.teams[team].record + ")</td>")
                else:
                    team1 = team.split("/")[0]
                    team2 = team.split("/")[1]
                    f.write('<td><img class="tiny_logo" src=assets/' + team1 + '.webp></img>' + \
                            '<img class="tiny_logo" src=assets/' + team2 + '.webp></img></td><td><a href="' + \
                            team_pages_path + '/' + team1 + '.html">' + self.get_team_out(team1) + '</a>')
                    if self.teams[team1].auto_bid:
                        f.write("*")
                    f.write(" (" + self.teams[team1].record + ')/<a href="' + team_pages_path + '/' + \
                            team2 + '.html">' + self.get_team_out(team2) + '</a>')
                    if self.teams[team2].auto_bid:
                        f.write("*")
                    f.write(" (" + self.teams[team2].record + ")</td>")
                if region_num in [1, 2]:
                    f.write('<td>')
                    if seed_num in [8, 4, 3, 2]:
                        f.write(self.first_weekend_num_to_name[region_num][site_seed_lines[seed_num]])
                    f.write('</td>')
                f.write('</tr>\n')

            f.write('        </tbody>\n')
            f.write('      </table>\n')
            f.write('    </div>\n')
        f.write('  </div>\n')
        f.write('</div>\n\n')
        f.write('<div class="bubble_container table_container">\n')
        f.write('  <table class="bubble_table">\n')
        f.write('    <tbody>\n')
        f.write('      <tr class="gray_row bubble_row"><td><h4>Play-In Games</h4></td>')
        at_large_counter = 0
        bubble_counter = 0
        AT_LARGE_MAX = NUMBER_TEAMS[self.year] - AUTO_MAXES[self.year]
        for team in sorted(self.teams, key=lambda x: self.teams[x].score, reverse=True):
            if self.teams[team].at_large_bid:
                at_large_counter += 1
                if at_large_counter > AT_LARGE_MAX - 12:
                    f.write('<td><img class="team_logo" src=assets/' + team + '.webp></img></td><td><a href="' + \
                            team_pages_path + '/' + team + '.html">' + self.get_team_out(team) + '</a> (' + self.teams[team].record + ')</td>')
                    if at_large_counter == AT_LARGE_MAX - 8:
                        f.write('</tr>\n')
                        f.write('      <tr class="bubble_row"><td><h4>Play-In Games</h4></td>')
                    if at_large_counter == AT_LARGE_MAX - 4:
                        f.write('</tr>\n')
                        f.write('      <tr class="gray_row bubble_row"><td><h4>Play-In Games</h4></td>')
                    elif at_large_counter == AT_LARGE_MAX:
                        f.write('</tr>\n')
                        f.write('      <tr class="bubble_row"><td><h4>First Four Out</h4></td>')
            elif not self.teams[team].auto_bid and team not in self.ineligible_teams:
                bubble_counter += 1
                f.write('<td><img class="team_logo" src=assets/' + team + '.webp></img></td><td><a href="' + \
                        team_pages_path + '/' + team + '.html">' + self.get_team_out(team) + '</a> (' + self.teams[team].record + ')</td>')
                if bubble_counter == 4:
                    f.write('</tr>\n')
                    f.write('      <tr class="gray_row bubble_row"><td><h4>Next Four Out</h4></td>')
                elif bubble_counter == 8:
                    f.write('</tr>\n')
                    break
        f.write('    </tbody>\n')
        f.write('  </table>\n')
        f.write('</div>\n')
        f.write('<div class="conference_container table_container">\n')
        f.write('  <table>\n')
        f.write('    <tr class="header_row gray_row">')
        rows = list()
        columns = len([x for x in self.conferences if len(self.conferences[x]) > 1])
        for confindex, conference in enumerate(sorted(self.conferences, key=lambda x: len(self.conferences[x]), reverse=True)):
            if len(self.conferences[conference]) > 1:
                f.write('<td>' + conference + ' - ' + str(len(self.conferences[conference])) + '</td>')
                for teamindex, team in enumerate(self.conferences[conference]):
                    if len(rows) == teamindex:
                        rows.append(['']*columns)
                    rows[teamindex][confindex] = (team, self.teams[team].seed)
        f.write('</tr>\n')
        for index, row in enumerate(rows):
            if index % 2:
                f.write('    <tr class="gray_row">')
            else:
                f.write('    <tr>')
            for team in row:
                if type(team) == tuple:
                    f.write('<td><a href="' + team_pages_path + '/' + team[0] + '.html">' + \
                            self.teams[team[0]].team_out + '</a> (' + str(team[1]) + ')</td>')
            f.write('</tr>\n')
        f.write('  </table>\n')
        f.write('</div>\n')
        f.write('<div class="seed_list_container">\n')
        f.write('  <ol>\n')
        for team in self.seed_list:
            f.write('    <li><a href="' + team_pages_path + '/' + team[0] + '.html">' + team[1] + '</a></li>\n')
        f.write('  </ol>\n')
        f.write('</div>\n')
        f.write('</body>\n')
        f.write('</html>\n')








