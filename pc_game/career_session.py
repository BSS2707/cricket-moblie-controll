"""Connect persistent career fixtures to the live match simulation."""
from dataclasses import asdict
from .career import FORMATS, COLORS
from .match import Innings
from .career_events import delivery_events


class CareerSession:
    def start_career(self,slot,career,fmt,kind):
        if 0 not in career.team["xi"]:
            self.career_ui.error("Select your player in the Playing XI first.",self.career_ui.team)
            return
        if fmt!="Trial" and not career.selection():
            self.career_ui.error("Improve your ratings or play a trial to qualify.",self.career_ui.formats)
            return
        self.career_setup=(slot,career,fmt,kind)
        if career.is_captain and self.rng.choice((True,False)):
            self.ui.dialog("Captain's toss","Choose the result of a successful toss.",[
                ("Bat first",lambda:self.begin_career(True)),
                ("Bowl first",lambda:self.begin_career(False)),
                ("Back",self.career_ui.dashboard)])
        else:
            self.begin_career(self.rng.choice((True,False)))

    def begin_career(self,first):
        slot,c,fmt,kind=self.career_setup
        self.start("career",first)
        self.user_first=first
        self.user_batting=first
        self.career_format=fmt
        self.career_kind=kind
        self.career_order=[first,not first]*(2 if fmt=="Test" else 1)
        self.regulation_count=len(self.career_order)
        self.super_over=False
        self.innings=[self.make_career_innings(side,c) for side in self.career_order]
        self.career_bowling={"wickets":0,"conceded":0,"streak":0,"balls":{},"choice":None,"innings_wickets":{},"over_bowler":None,"figures":{}}
        self.arrange_players()
        self.save_fixture()
        if kind=="tournament":
            self.message=f"{c.tournament['stage']} · vs {c.tournament_opponent()}"

    @staticmethod
    def make_career_innings(user_side,c):
        xi=list(c.team["xi"]) if user_side else list(range(11))
        return Innings(striker=xi[0],partner=xi[1],lineup=xi)

    def resume_career(self,slot,c):
        a=c.active
        if not a: self.career_ui.dashboard(); return
        self.start("career",a["order"][0])
        self.career_format=a["format"]; self.career_kind=a["kind"]
        self.career_order=a["order"]; self.user_first=self.career_order[0]
        self.regulation_count=a.get("regulation_count",len(self.career_order))
        self.super_over=a.get("super_over",False)
        self.innings=[Innings(**i) for i in a["innings"]]
        self.innings_index=a["index"]; self.user_batting=self.career_order[self.innings_index]
        self.career_bowling=a["bowling"]
        layout=a.get("field","Balanced")
        if isinstance(layout,list): self.field.set_positions(layout)
        else: self.field.set_preset(layout)
        self.pending_field=None
        self.arrange_players()
        self.message="Career match resumed"
        self.career_ui.slot=slot; self.career_ui.career=c

    def save_fixture(self):
        c=self.career_ui.career
        c.active={"format":self.career_format,"kind":self.career_kind,"order":self.career_order,
                  "index":self.innings_index,"regulation_count":self.regulation_count,
                  "super_over":self.super_over,"innings":[asdict(i) for i in self.innings],
                  "bowling":dict(self.career_bowling),"field":getattr(self,"pending_field",None) or self.field.layout or self.field.preset}
        self.career_ui.save()

    def player_bowling(self):
        if self.mode!="career": return not self.user_batting
        inn=self.innings[self.innings_index]
        return not self.user_batting and self.current_bowler()==0

    def career_delivery(self,previous_runs,previous_balls,previous_wickets,was_user_bowling,result):
        inn=self.innings[self.innings_index]
        if inn.wickets>previous_wickets and result in ("wicket","caught","stumped"):
            if self.user_batting:
                bowler=self.opponent_player(7+(previous_balls//6)%5)
            else: bowler=self.career_ui.career.squad_name(self.delivery_bowler)
            figures=self.career_bowling.setdefault("figures",{})
            figures[bowler]=figures.get(bowler,0)+1
        if not self.user_batting and inn.balls>previous_balls:
            key=str(self.delivery_bowler)
            counts=self.career_bowling["balls"]
            counts[key]=counts.get(key,0)+1
        if was_user_bowling:
            b=self.career_bowling
            b["conceded"]+=inn.runs-previous_runs
            wicket=inn.wickets>previous_wickets and result in ("wicket","caught","stumped")
            legal=inn.balls>previous_balls
            if wicket:
                b["wickets"]+=1
                key=str(self.innings_index)
                b["innings_wickets"][key]=b["innings_wickets"].get(key,0)+1
            if legal: b["streak"]=b["streak"]+1 if wicket else 0
            for kind,label in self.celebrations.bowling(b["wickets"],wicket,legal):
                self.present_celebration(kind,label,self.career_ui.career.profile["name"])
        overs=1 if self.super_over else FORMATS[self.career_format]
        side=self.user_batting
        last=self.innings_index==len(self.innings)-1
        chase=last and self.career_total(side)>self.career_total(not side)
        time_up=self.career_format=="Test" and sum(i.balls for i in self.innings)>=2700
        if time_up and not chase:
            self.complete_career(draw=True); return
        if chase or inn.complete(overs):
            innings_win=(self.career_format=="Test" and self.innings_index==2 and
                        self.career_total(side)<self.career_total(not side))
            if not last and not innings_win:
                self.innings_index+=1
                self.user_batting=self.career_order[self.innings_index]
                self.sim.phase="idle"; self.sim.swing=None
                self.arrange_players()
                self.wait=max(self.wait,4)
                self.message="Innings break"
            else:
                if (self.career_kind=="tournament" and self.career_total(True)==self.career_total(False)):
                    self.super_over=True
                    self.career_order.extend([self.user_first,not self.user_first])
                    self.innings.extend([self.make_career_innings(self.user_first,self.career_ui.career),
                                         self.make_career_innings(not self.user_first,self.career_ui.career)])
                    self.innings_index+=1
                    self.user_batting=self.career_order[self.innings_index]
                    self.sim.phase="idle"; self.sim.swing=None; self.arrange_players()
                    self.wait=4; self.message="Super over"; self.save_fixture()
                else: self.complete_career()
                return
        self.save_fixture()

    def current_bowler(self,balls=None):
        if balls is None: balls=self.innings[self.innings_index].balls
        b=self.career_bowling
        if balls%6 and b.get("over_bowler") is not None: return b["over_bowler"]
        choice=b.get("choice")
        limit=540 if self.career_format=="Test" else max(6,FORMATS[self.career_format]*6//5)
        if choice is not None and b["balls"].get(str(choice),0)<limit:
            return choice
        if (balls//6)%5==0 and b["balls"].get("0",0)<limit: return 0
        xi=self.career_ui.career.team["xi"]
        options=[n for n in xi if n!=0 and b["balls"].get(str(n),0)<limit]
        return min(options,key=lambda n:b["balls"].get(str(n),0)) if options else xi[1]

    def career_total(self,user_side):
        return sum(i.runs for i,side in zip(self.innings,self.career_order) if side==user_side)

    def opponent_player(self,index):
        c=self.career_ui.career
        team=c.tournament_opponent() if self.career_kind=="tournament" else "Visitors"
        return f"{team} · Player {index+1}"

    def complete_career(self,draw=False):
        c=self.career_ui.career
        user=self.career_total(True); opponent=self.career_total(False)
        runs=balls=outs=0; scores=[]; players={}
        for i,side in list(zip(self.innings,self.career_order))[:self.regulation_count]:
            for idx,line in i.lines.items():
                name=c.squad_name(int(idx)) if side else self.opponent_player(int(idx))
                row=players.setdefault(name,{"runs":0,"wickets":0})
                row["runs"]+=line["runs"]
            if side:
                line=i.lines.get("0",{})
                runs+=line.get("runs",0); balls+=line.get("balls",0)
                outs+=int(line.get("out",False))
                scores.append(line.get("runs",0))
        for name,wickets in self.career_bowling.get("figures",{}).items():
            players.setdefault(name,{"runs":0,"wickets":0})["wickets"]+=wickets
        best=max(players,key=lambda n:players[n]["runs"]+20*players[n]["wickets"]) if players else ""
        value=lambda n:players[n]["runs"]+20*players[n]["wickets"]
        player_of_match=bool(best==c.profile["name"] and value(best)>0 and
                             sum(value(n)==value(best) for n in players)==1)
        won=not draw and user>opponent
        result={"id":__import__("uuid").uuid4().hex,"format":self.career_format,
                "kind":self.career_kind,"runs":runs,"balls":balls,"out":bool(outs),"outs":outs,
                "innings_scores":scores,"fielding":self.career_bowling.get("fielding",{}),"level":c.level,"five_wicket_hauls":sum(n>=5 for n in self.career_bowling["innings_wickets"].values()),
                "wickets":self.career_bowling["wickets"],"conceded":self.career_bowling["conceded"],
                "won":won,"draw":draw,"team_runs":user,"opponent_runs":opponent,"season":c.season}
        result["player_of_match"]=player_of_match
        notices=c.record_match(result)
        if player_of_match:
            c.award("Player of the Match"); notices.append("Player of the Match")
        c.settings["training_used"]=0
        if self.career_kind=="tournament":
            trophy=c.tournament_result(won,user,opponent,players)
            if trophy: notices.append(trophy)
        c.settings["press_used"]=False
        self.career_ui.save()
        self.paused=True; self.overlay="career_result"
        label="Draw" if draw or user==opponent else "Victory" if won else "Defeat"
        if won and c.settings.get("animations",True):
            self.present_celebration("trophy" if self.career_kind=="tournament" and c.tournament.get("complete") else "victory",label)
        self.career_ui.screen(label,f"{user} – {opponent}  |  {runs} runs  |  {result['wickets']} wickets")
        self.last_notices=notices
        if notices: self.ui.label(-1.28,.39,"  |  ".join(notices)[:90],.036,(1,.75,.32,1))
        self.career_ui.actions([("Career dashboard",self.career_ui.dashboard),
                               ("Achievements",lambda:self.career_ui.history(-1))])

    def celebrate_delivery(self,striker,previous,result):
        inn=self.innings[self.innings_index]
        current=inn.lines.get(str(striker),{}).get("runs",0)
        events=delivery_events(self.batter_celebrations,self.innings_index,striker,previous,current,result)
        c=self.career_ui.career if self.mode=="career" else None
        if c and self.user_batting:
            name=c.squad_name(striker)
        else:
            name=f"Batsman {striker+1}"
        if result in ("caught","runout","stumped"):
            events.append(("fielding",getattr(self,"field_label",result.title())))
        elif result=="wicket":
            events.append(("wicket","Bowled!"))
        if not events: return
        if c and self.user_batting and striker==0:
            for kind,label in events:
                if kind=="milestone": c.award(f"{name}: {label}")
        priority={"boundary":0,"fielding":1,"wicket":1,"replay":2,"milestone":3}
        kind,label=max(events,key=lambda e:priority.get(e[0],0))
        if kind=="milestone":
            self.message=f"{name} · {current} runs · {label}"
        if kind in ("wicket","fielding"):
            name=c.profile["name"] if c and not self.user_batting else "Bowling side"
            self.present_celebration(kind,label,name)
        else: self.present_celebration(kind,label,f"{name}  ·  {current} runs")

    def present_celebration(self,kind,label,name=""):
        c=self.career_ui.career if self.mode=="career" else None
        settings=c.settings if c else {"animations":True,"commentary":True,"crowd":True,
                                      "replay":True,"fireworks":True,"duration":4}
        if settings.get("commentary",True): self.message=label+(" · "+name if name else "")
        if not settings.get("animations",True): return
        duration=1.8 if kind=="boundary" else settings.get("duration",4)
        self.celebration_view.show(kind,label,name,duration,settings.get("fireworks",True))
        self.wait=max(self.wait,duration+1)
        if kind=="milestone" and any(x in label for x in ("CENTURY","HISTORIC")):
            self.pending_replay=settings.get("replay",True)
        if kind=="replay": self.pending_replay=settings.get("replay",True)

    def update_crowd(self):
        c=self.career_ui.career
        if "crowd" in self.sound:
            self.sound["crowd"].setVolume(.28 if not c or c.settings.get("crowd",True) else 0)

    def career_tactics(self):
        self.overlay="pause"; self.paused=True
        c=self.career_ui.career
        if not c.is_captain:
            self.ui.dialog("Captain tactics","Earn captaincy and appoint your player to use tactics.",[
                ("Back",self.escape)])
            return
        self.ui.dialog("Captain tactics","Changes apply to the next delivery or over.",[
            ("Field placement",self.field_tactics),("Bowling change",self.bowling_tactics),
            ("Team strategy",self.strategy),("Batting order",lambda:self.career_ui.batting_order(self.career_tactics)),
            ("Press conference",self.press),
            ("Resume",self.escape)])

    def field_tactics(self):
        self.overlay="pause"; self.paused=True
        from .fielding import PRESETS
        self.ui.dialog("Field placement","Choose a field for the next delivery.",[
            (n,lambda n=n:self.set_field(n)) for n in PRESETS]+[
                ("Edit positions",self.edit_field),("Back",self.career_tactics)])

    def field_layout(self):
        from .fielding import PRESETS
        layout=getattr(self,"pending_field",None) or self.field.layout or self.field.preset
        return [list(p) for p in (PRESETS[layout] if isinstance(layout,str) else layout)]

    def edit_field(self):
        self.career_ui.screen("Field positions","Coordinates are metres from the batting crease.")
        layout=self.field_layout()
        self.career_ui.actions([(f"Fielder {i+1}  ·  {x:g}, {y:g}",
            lambda i=i:self.edit_fielder(i)) for i,(x,y) in enumerate(layout)],self.field_tactics)

    def edit_fielder(self,index):
        layout=self.field_layout()
        def save(v):
            try:
                layout[index]=[float(v["x"]),float(v["y"])]
                test=__import__("pc_game.fielding",fromlist=["Field"]).Field()
                test.set_positions(layout)
                self.pending_field=layout
                self.save_fixture(); self.edit_field()
            except ValueError as exc: self.career_ui.error(str(exc),lambda:self.edit_fielder(index))
        self.career_ui.form(f"Fielder {index+1}","Keep fielders inside the boundary.",
            [("x","Lateral position",layout[index][0]),("y","Depth",layout[index][1])],
            save,self.edit_field)

    def apply_batting_order(self):
        c=self.career_ui.career
        if self.mode=="career" and c.active:
            for i in range(self.innings_index+1,len(self.innings)):
                if self.career_order[i]:
                    self.innings[i]=self.make_career_innings(True,c)
            self.save_fixture()

    def set_field(self,name):
        self.pending_field=name
        self.save_fixture()
        self.career_tactics()

    def bowling_tactics(self):
        t=self.career_ui.career.team
        choices=t["xi"][:]
        self.ui.dialog("Bowling change","Select the next bowler.",[
            ("Your player",lambda:self.set_bowler(0)),
            ("Choose teammate",lambda:self.pick_bowler(choices)),
            ("Automatic rotation",lambda:self.set_bowler(None)),("Back",self.career_tactics)])

    def pick_bowler(self,choices):
        self.career_ui.screen("Choose bowler","Selection applies until the bowler reaches the format limit.")
        t=self.career_ui.career.team
        self.career_ui.actions([(t["squad"][n],lambda n=n:self.set_bowler(n)) for n in choices],
                               self.career_tactics)
        self.overlay="pause"

    def set_bowler(self,n):
        self.career_bowling["choice"]=n
        self.save_fixture(); self.career_tactics()

    def strategy(self):
        self.ui.dialog("Team strategy","Set the bowling pace for upcoming deliveries.",[
            ("Variation",lambda:self.set_strategy(20,"Spin")),
            ("Balanced pace",lambda:self.set_strategy(24,"Seam")),
            ("Aggressive pace",lambda:self.set_strategy(30,"Straight")),("Back",self.career_tactics)])

    def set_strategy(self,pace,kind):
        self.pace=pace; self.delivery_type=kind
        self.save_fixture(); self.career_tactics()

    def press(self):
        self.ui.dialog("Press conference","Choose your response to the press.",[
            ("Praise the team",lambda:self.press_response("Team first")),
            ("Discuss preparation",lambda:self.press_response("Preparation")),
            ("Back",self.career_tactics)])

    def press_response(self,response):
        c=self.career_ui.career
        if not c.settings.get("press_used",False):
            c.profile["ratings"]["Leadership"]=min(100,c.profile["ratings"]["Leadership"]+1)
            c.settings["press_used"]=True
            c.award("Captain's press conference")
            self.save_fixture()
        self.ui.dialog("Press conference",response+" response recorded.",[("Back",self.career_tactics)])

    def apply_customization(self):
        if not hasattr(self,"career_ui") or not self.career_ui.career: return
        c=self.career_ui.career
        from .career import default_profile
        p=c.profile
        self.stadium.venue_text.setText(c.team["stadium"].upper()[:25])
        self.batter.root.setScale(1)
        self.bowler.root.setScale(1)
        primary,secondary=COLORS[c.team["primary"]],COLORS[c.team["secondary"]]
        if c.level in (4,5): primary,secondary=(.10,.25,.70),(.95,.46,.10)
        elif c.level>=6: primary,secondary=COLORS[(c.level+1)%len(COLORS)],COLORS[1]
        if self.mode=="career" and self.user_batting:
            self.batter.customize(p,primary,secondary)
            h=p["height"]/100
            left=p["role"]=="Left-handed batsman"
            self.batter.root.setScale(-h if left else h,h,h)
            self.batter.root.setX(.45 if left else -.45)
            self.bowler.customize(default_profile(),(.68,.19,.13),(.12,.27,.67))
        elif self.mode=="career":
            self.batter.customize(default_profile(),(.68,.19,.13),(.12,.27,.67))
            self.bowler.customize(p,primary,secondary)
            self.bowler.root.setScale(p["height"]/100)
        else:
            self.batter.customize(p,primary,secondary)
