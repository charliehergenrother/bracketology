#!/usr/bin/env python3

#class that represents one college basketball game from one team's perspective
class Game:

    #fixed set of attributes: makes games smaller and quicker to create and read
    __slots__ = ("opponent", "location", "team_score", "opp_score", "date", "conference_game", "simulated")

    def __init__(self, opp, loc, scr, oscr, dt, cg, simulated=False):
        self.opponent = opp
        self.location = loc
        self.team_score = scr
        self.opp_score = oscr
        self.date = dt
        self.conference_game = cg
        self.simulated = simulated   #True for a result made up by a simulation

    def get_margin(self):
        return self.team_score - self.opp_score
    
    def get_win(self):
        if self.team_score - self.opp_score > 0:
            return True
        return False

    def reprJSON(self):
        return dict(opponent=self.opponent, location=self.location, team_score=self.team_score, opp_score=self.opp_score, date=self.date, conference_game=self.conference_game)

    margin = property(get_margin)
    win = property(get_win)
