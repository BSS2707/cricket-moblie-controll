"""Persistent career, selection, training, contracts and tournament records."""
from dataclasses import asdict, dataclass, field
from pathlib import Path
import json
import os
import random
import tempfile

LEVELS=("Local Club Cricket","District Cricket","State Cricket","Domestic Cricket",
        "India National Team","International Captain","IPL Player","IPL Captain","Cricket Legend")
MILESTONES=(10,25,50,75,100,125,150,175,200,250,300,400,500)
RATINGS=("Batting","Bowling","Power","Timing","Fielding","Stamina","Leadership","Shot accuracy")
TRAINING={"Batting practice":("Batting","Timing"),"Bowling practice":("Bowling","Shot accuracy"),
          "Fielding":("Fielding",),"Fitness":("Stamina",),"Reaction training":("Timing",),
          "Shot timing":("Timing","Shot accuracy"),"Power hitting":("Power",),
          "Leadership training":("Leadership",)}
FORMATS={"T20":20,"ODI":50,"Test":450,"Trial":5}
ROLES=("Right-handed batsman","Left-handed batsman","Fast bowler","Spin bowler","All-rounder","Wicketkeeper-batsman")
COLORS=((.08,.43,.24),(.12,.27,.67),(.72,.15,.12),(.42,.18,.62),(.95,.62,.16))


def achievements(previous,current,thresholds=MILESTONES):
    return [n for n in thresholds if previous<n<=current]


def bowling_milestones(wickets,streak):
    result=[]
    if wickets in (1,3,5,7,10): result.append(f"{wickets} wicket" + ("s" if wickets!=1 else ""))
    if streak==3: result.append("Hat-trick")
    return result


def default_profile():
    return {"name":"Alex Patel","nickname":"Alex","age":21,"country":"India","city":"Mumbai",
            "number":18,"avatar":"","face":0,"hair":0,"skin":0,"height":100,"body":0,
            "helmet":0,"bat":0,"gloves":0,"pads":0,"shoes":0,"jersey":0,
            "role":ROLES[0],"ratings":{k:60 for k in RATINGS}}


def default_team():
    names=["Alex Patel","Arjun Rao","Dev Mehta","Ishaan Shah","Kabir Singh","Neel Joshi",
           "Rohan Desai","Samir Khan","Vikram Rao","Yash Naik","Aditya Das","Aman Verma",
           "Dhruv Nair","Harsh Jain","Kiran Roy","Manav Sethi"]
    return {"name":"Harbour Strikers","abbr":"HBS","logo":0,"primary":0,"secondary":1,
            "stadium":"Harbour Ground","captain":1,"vice":2,"xi":list(range(11)),
            "squad":names}


@dataclass
class Career:
    profile: dict=field(default_factory=default_profile)
    team: dict=field(default_factory=default_team)
    level: int=0
    reputation: int=0
    season: int=1
    played: int=0
    runs: int=0
    balls: int=0
    outs: int=0
    wickets: int=0
    conceded: int=0
    fifties: int=0
    centuries: int=0
    five_wickets: int=0
    best: int=0
    history: list=field(default_factory=list)
    achievements: list=field(default_factory=list)
    contracts: list=field(default_factory=list)
    captaincy: list=field(default_factory=list)
    tournament: dict=field(default_factory=dict)
    active: dict=field(default_factory=dict)
    settings: dict=field(default_factory=lambda:{"animations":True,"commentary":True,"crowd":True,
                                                "replay":True,"fireworks":True,"duration":4})
    last_notice: str=""

    @property
    def current_team(self):
        if self.level in (4,5): return "India"
        if self.level in (6,7,8) and self.contracts:
            return self.contracts[-1]["team"]+" Franchise"
        return self.team["name"]

    @property
    def is_captain(self):
        if self.level in (4,5): return "India captaincy" in self.captaincy
        if self.level>=6: return "IPL captaincy" in self.captaincy
        return self.team["captain"]==0

    def squad_name(self,index):
        if index==0: return self.profile["name"]
        if self.level>=4:
            return ("","Aarav Rao","Vihaan Shah","Kabir Mehta","Ritvik Singh","Ishan Nair",
                    "Arjun Das","Dev Kapoor","Neel Khan","Rohan Jain","Samir Roy",
                    "Aditya Sen","Veer Patel","Rahul Menon","Kiran Bose","Yash Gill")[index]
        return self.team["squad"][index]

    @property
    def overall(self):
        return round(sum(self.profile["ratings"].values())/len(RATINGS))

    @property
    def average(self):
        return self.runs/self.outs if self.outs else None

    @property
    def strike_rate(self):
        return 100*self.runs/max(1,self.balls)

    def award(self,name):
        if name not in self.achievements:
            self.achievements.append(name)
            self.last_notice=name

    def train(self,session):
        for key in TRAINING[session]:
            self.profile["ratings"][key]=min(100,self.profile["ratings"][key]+1)

    def selection(self):
        return self.overall+self.reputation >= (55,64,72,80,90,97,104,112,120)[self.level]

    def can_promote(self):
        return self.level<len(LEVELS)-1 and self.selection() and self.played>=(self.level+1)*2

    def record_match(self,result):
        """Record a completed game once. Input is the actual player's match line."""
        if any(x["id"]==result["id"] for x in self.history): return []
        runs,balls=int(result["runs"]),int(result["balls"])
        wickets=int(result.get("wickets",0))
        self.played+=1; self.runs+=runs; self.balls+=balls
        self.outs+=int(result.get("outs",int(result.get("out",False))))
        self.wickets+=wickets; self.conceded+=int(result.get("conceded",0))
        scores=result.get("innings_scores",[runs])
        self.best=max([self.best]+scores)
        self.fifties+=sum(50<=n<100 for n in scores); self.centuries+=sum(n>=100 for n in scores)
        self.five_wickets+=int(result.get("five_wicket_hauls",int(wickets>=5)))
        self.reputation=min(40,self.reputation+int(result.get("won",False))*2+min(3,runs//30)+min(3,wickets))
        r=self.profile["ratings"]
        gains=[]
        if any(n>=50 for n in scores): gains.append("Batting")
        if any(n>=100 for n in scores): gains.append("Timing")
        if wickets>=3: gains.append("Bowling")
        if sum(result.get("fielding",{}).values())>=2: gains.append("Fielding")
        if result.get("won") and self.is_captain: gains.append("Leadership")
        if self.played%3==0: gains.append("Stamina")
        for key in gains: r[key]=min(100,r[key]+1)
        self.history.append(dict(result))
        notices=list(dict.fromkeys(f"Batting milestone: {n}" for score in scores for n in achievements(0,score)))
        if wickets>=5: notices.append("Five-wicket haul")
        if self.played==1: notices.append("First professional match")
        if self.can_promote():
            self.level+=1
            notices.append("Selected for "+LEVELS[self.level])
            if self.level==4: notices.append("India debut selection")
            if self.level==6:
                self.auction()
                notices.append("First IPL contract")
        if self.level in (5,7) and self.profile["ratings"]["Leadership"]>=65:
            title="India captaincy" if self.level==5 else "IPL captaincy"
            if title not in self.captaincy:
                self.captaincy.append(title); notices.append(title)
                self.team["captain"]=0
                if self.team["vice"]==0: self.team["vice"]=next(i for i in self.team["xi"] if i!=0)
        level=result.get("level",0)
        if any(n>=100 for n in scores) and level in (4,5): notices.append("First international century")
        if any(n>=100 for n in scores) and level in (6,7): notices.append("First IPL century")
        if wickets>=5: notices.append("First five-wicket haul")
        for name in notices: self.award(name)
        self.active={}
        self.season=1+self.played//5
        return notices

    def auction(self,seed=None):
        if self.level<6: raise ValueError("IPL selection is required")
        existing=self.settings.get("auction")
        if existing and existing["season"]==self.season: return existing["bids"]
        rng=random.Random(seed if seed is not None else self.played)
        bids=sorted(((team, max(1,round(self.overall*.12+rng.uniform(-2,3),1)))
                     for team in ("Mumbai","Chennai","Bengaluru","Kolkata")),key=lambda x:-x[1])
        contract={"team":bids[0][0],"value":bids[0][1],"season":self.season}
        self.contracts.append(contract); self.award("First IPL contract")
        self.settings["auction"]={"season":self.season,"bids":bids}
        return bids

    def tournament_start(self,name):
        size=10 if name in ("World Cup","ODI World Cup","IPL") else 8
        teams=["Your team"]+["Australia","England","New Zealand","South Africa","Pakistan",
            "West Indies","Sri Lanka","Bangladesh","Afghanistan"][:size-1]
        if name=="IPL":
            teams=["Your team"]+[f"{city} XI" for city in
                ("Chennai","Delhi","Kolkata","Bengaluru","Jaipur","Hyderabad","Punjab","Lucknow","Ahmedabad")]
        rotation=list(teams); fixtures=[]
        for _ in range(size-1):
            fixtures.append([(rotation[i],rotation[-1-i]) for i in range(size//2)])
            rotation=[rotation[0],rotation[-1]]+rotation[1:-1]
        table={n:{"played":0,"wins":0,"points":0,"for":0,"against":0} for n in teams}
        self.tournament={"name":name,"round":0,"stage":"League","complete":False,
                         "teams":teams,"fixtures":fixtures,"table":table,
                         "seed":self.played+17,"final_opponent":"","players":{}}

    def tournament_opponent(self):
        t=self.tournament
        if t["stage"]=="Final": return t["final_opponent"]
        if t["stage"]=="Semi-final": return t["semi_opponent"]
        for a,b in t["fixtures"][t["round"]]:
            if a=="Your team": return b
            if b=="Your team": return a
        return "Opponent"

    def tournament_result(self,won,for_runs=0,against_runs=0,players=None):
        t=self.tournament
        if not t or t.get("complete"): return None
        rng=random.Random(t["seed"]+t["round"])
        leaderboard=t.setdefault("players",{})
        def add_player(name,runs=0,wickets=0):
            row=leaderboard.setdefault(name,{"runs":0,"wickets":0})
            row["runs"]+=runs; row["wickets"]+=wickets
        def simulated_scorecard(team,score):
            counts=[0]*11
            for n in rng.choices(range(11),weights=(25,22,18,13,9,6,3,2,1,1,1),k=score):
                counts[n]+=1
            for n,runs in enumerate(counts,1):
                add_player(f"{team} · Player {n}",runs,0)
            for _ in range(rng.randint(3,10)):
                add_player(f"{team} · Player {rng.randint(7,11)}",0,1)
        if players:
            for name,stats in players.items():
                add_player(name,stats.get("runs",0),stats.get("wickets",0))
        def update(a,b,x,y):
            for team,scored,allowed in ((a,x,y),(b,y,x)):
                row=t["table"][team]
                row["played"]+=1; row["for"]+=scored; row["against"]+=allowed
                row["wins"]+=int(scored>allowed)
                row["points"]+=2 if scored>allowed else 1 if scored==allowed else 0
        def knockout(a,b):
            x,y=rng.randint(100,210),rng.randint(100,210)
            if x==y: x+=1
            simulated_scorecard(a,x); simulated_scorecard(b,y)
            return a if x>y else b
        def finish(champion):
            t["complete"]=True; t["champion"]=champion
            if leaderboard:
                batting=max(leaderboard,key=lambda n:leaderboard[n]["runs"])
                bowling=max(leaderboard,key=lambda n:leaderboard[n]["wickets"])
                best=max(leaderboard,key=lambda n:leaderboard[n]["runs"]+20*leaderboard[n]["wickets"])
                t["awards"]={"Highest run scorer":batting,"Leading wicket taker":bowling,"Player of the Tournament":best}
                for award,name in t["awards"].items():
                    if name==self.profile["name"]: self.award(award)
            if champion=="Your team":
                title=t["name"]+" trophy"; self.award(title); return title
            return None
        if t["stage"]=="League":
            for a,b in t["fixtures"][t["round"]]:
                if "Your team" in (a,b):
                    other=b if a=="Your team" else a
                    update("Your team",other,for_runs,against_runs)
                else:
                    x,y=rng.randint(90,210),rng.randint(90,210)
                    update(a,b,x,y)
                    simulated_scorecard(a,x); simulated_scorecard(b,y)
            t["round"]+=1
            if t["round"]==len(t["fixtures"]):
                ranking=sorted(t["teams"],key=lambda n:(t["table"][n]["points"],
                    t["table"][n]["for"]-t["table"][n]["against"]),reverse=True)
                t["ranking"]=ranking
                if "Your team" not in ranking[:4]:
                    a=knockout(ranking[0],ranking[3]); b=knockout(ranking[1],ranking[2])
                    return finish(knockout(a,b))
                seed=ranking.index("Your team")
                t["semi_opponent"]=ranking[3-seed]
                others=[n for n in ranking[:4] if n not in ("Your team",t["semi_opponent"])]
                t["final_opponent"]=knockout(*others)
                t["stage"]="Semi-final"
            return None
        t["round"]+=1
        if t["stage"]=="Semi-final":
            if not won: return finish(knockout(t["semi_opponent"],t["final_opponent"]))
            t["stage"]="Final"; return None
        return finish("Your team" if won else t["final_opponent"])


class CareerStore:
    def __init__(self,root=None):
        self.root=Path(root or os.environ.get("REAL_CRICKET_SAVE_DIR") or Path(os.environ.get("LOCALAPPDATA",Path.home()))/"RealCricket"/"careers")

    def path(self,slot):
        if slot not in (1,2,3): raise ValueError("Invalid save slot")
        return self.root/f"career-{slot}.json"

    def save(self,slot,career):
        self.root.mkdir(parents=True,exist_ok=True)
        path=self.path(slot)
        payload=json.dumps({"version":1,"career":asdict(career)},indent=2,ensure_ascii=False)
        fd,tmp=tempfile.mkstemp(dir=self.root,suffix=".tmp")
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                f.write(payload); f.flush(); os.fsync(f.fileno())
            if path.exists():
                # Retain the previous valid save for recovery.
                backup=path.with_suffix(".bak")
                backup.write_bytes(path.read_bytes())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def load(self,slot):
        path=self.path(slot)
        for candidate in (path,path.with_suffix(".bak")):
            try:
                obj=json.loads(candidate.read_text(encoding="utf-8"))
                if obj["version"]!=1: raise ValueError("Unsupported save version")
                return Career(**obj["career"])
            except (OSError,ValueError,KeyError,TypeError):
                continue
        raise ValueError("No readable save in this slot")

    def exists(self,slot):
        try: self.load(slot); return True
        except ValueError: return False


