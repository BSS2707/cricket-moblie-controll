"""Scorekeeping, batting lines and strike rotation."""
from dataclasses import dataclass, field


@dataclass
class Innings:
    runs:int=0
    wickets:int=0
    balls:int=0
    striker:int=0
    partner:int=1
    fours:int=0
    sixes:int=0
    history:list=field(default_factory=list)
    lineup:list=field(default_factory=lambda:list(range(11)))
    lines:dict=field(default_factory=dict)
    wicket_streak:int=0

    @property
    def overs(self):
        return f"{self.balls//6}.{self.balls%6}"

    def record(self,runs=0,wicket=False,extra=False):
        if runs<0 or runs>6 or (wicket and extra):
            raise ValueError("Invalid delivery result")
        self.runs+=runs
        self.history.append("Wd" if extra else "W" if wicket else str(runs))
        if not extra:
            key=str(self.striker)
            line=self.lines.setdefault(key,{"runs":0,"balls":0,"out":False})
            line["runs"]+=runs; line["balls"]+=1; line["out"]=wicket
            self.balls+=1
            self.wicket_streak=self.wicket_streak+1 if wicket else 0
        if wicket:
            self.wickets+=1
            if runs%2: self.striker,self.partner=self.partner,self.striker
            if self.wickets<10: self.striker=self.lineup[self.wickets+1]
        else:
            if not extra and runs==4: self.fours+=1
            if not extra and runs==6: self.sixes+=1
            if not extra and runs%2: self.striker,self.partner=self.partner,self.striker
        if not extra and self.balls%6==0:
            self.striker,self.partner=self.partner,self.striker

    def complete(self,overs=2):
        return self.balls>=overs*6 or self.wickets>=10

    def balls_result(self,result,position=(0,0,0),wide=False,completed=0):
        if wide and result in ("dot","wicket"):
            self.record(1,extra=True); return "Wide"
        if result in ("wicket","caught","runout","stumped"):
            self.record(runs=completed,wicket=True)
            return {"wicket":"Bowled!","caught":"Caught!","runout":"Run out!","stumped":"Stumped!"}[result]
        if result in ("six","four"):
            self.record(6 if result=="six" else 4)
            return "Six!" if result=="six" else "Four!"
        if result=="fielded":
            self.record(completed)
            return f"{completed} runs" if completed else "Dot ball"
        if result=="runs":
            distance=(position[0]**2+(position[1]-1)**2)**.5
            runs=3 if distance>26 else 2 if distance>15 else 1
            self.record(runs)
            return f"{runs} run"+("s" if runs!=1 else "")
        self.record()
        return "Dot ball"
