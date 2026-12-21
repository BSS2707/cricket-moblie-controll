"""Career screens use the same DirectGUI styling as the match interface."""
from pathlib import Path
from direct.gui.DirectGui import DirectEntry, DirectFrame
from panda3d.core import TextNode, Filename, TexturePool
from .career import Career, CareerStore, LEVELS, RATINGS, ROLES, TRAINING, FORMATS, COLORS
from .ui import BG, CARD, GREEN, WHITE, MUTED, GOLD


class CareerUI:
    def __init__(self,game):
        self.game=game
        self.ui=game.ui
        self.store=CareerStore()
        self.slot=None
        self.career=None
        self.entries={}
        self.page=0
        self.return_to=None

    def save(self):
        if self.career and self.slot:
            self.store.save(self.slot,self.career)
            self.game.apply_customization()

    def screen(self,title,subtitle):
        self.game.overlay="career"
        self.ui.clear()
        self.ui.panel(-1.42,.93,2.84,1.86,BG)
        self.ui.label(-1.31,.76,"REAL CRICKET  /  CAREER",.036,GREEN)
        self.ui.label(-1.31,.61,title,.085)
        self.ui.label(-1.31,.49,subtitle[:105],.039,MUTED)

    def actions(self,actions,back=None,top=.32):
        for i,(name,fn) in enumerate(actions):
            col=i//6; row=i%6
            self.ui.button(-1.29+col*1.30,top-row*.16,1.19,name,fn)
        self.ui.button(-1.29,-.81,1.15,"Back",back or self.game.menu)

    def slots(self,destination="dashboard"):
        self.screen("Career saves","Choose a save slot. Progress is saved after each delivery.")
        actions=[]
        for n in (1,2,3):
            try:
                c=self.store.load(n)
                label=f"{n}  |  {c.profile['nickname']}  ·  {LEVELS[c.level]}"
            except ValueError:
                label=f"{n}  |  Empty slot"
            if destination!="continue" or self.store.exists(n):
                actions.append((label,lambda n=n:self.open(n,destination)))
        if not actions: actions.append(("Create a career",lambda:self.slots()))
        self.actions(actions)

    def open(self,slot,destination):
        self.slot=slot
        if self.store.exists(slot):
            self.career=self.store.load(slot)
        else:
            self.career=Career()
            self.save()
        if destination=="player": self.profile()
        elif destination=="team": self.team()
        elif destination=="records": self.records()
        elif destination=="tournament": self.tournaments()
        elif destination=="preferences": self.preferences()
        elif self.career.active: self.resume_prompt()
        else: self.dashboard()

    def resume_prompt(self):
        self.screen("Unfinished match","Your last completed delivery has been saved.")
        self.actions([("Resume match",self.resume),("Career dashboard",self.dashboard)],
                     lambda:self.slots())

    def dashboard(self):
        c=self.career
        self.screen(c.profile["name"],f"{LEVELS[c.level]}  |  {c.current_team}  |  Season {c.season}")
        self.ui.label(-1.29,.40,f"OVR {c.overall}    Matches {c.played}    Runs {c.runs}    Wickets {c.wickets}    Reputation {c.reputation}",.043,GOLD)
        avg=f"{c.average:.1f}" if c.average is not None else "—"
        self.ui.label(-1.29,.33,f"Average {avg}  |  SR {c.strike_rate:.1f}  |  Fifties {c.fifties}  |  Centuries {c.centuries}  |  5W {c.five_wickets}",.038,MUTED)
        self.actions([("Play career match",self.formats),("Training",self.training),
            ("Player profile",self.profile),("Team management",self.team),
            ("Statistics & records",self.records),("Tournament mode",self.tournaments),
            ("Career timeline",self.timeline),("Captaincy",self.captaincy),
            ("Celebration settings",self.preferences),("Contracts & trophies",self.honours),
            ("Manual save",self.manual_save),("New career",self.new_prompt)],lambda:self.slots(),top=.23)

    def honours(self):
        c=self.career
        self.screen("Contracts & trophies","Career honours and captaincy history")
        lines=[f"{x['team']}  |  Season {x['season']}  |  {x['value']} credits" for x in c.contracts[-4:]]
        lines+=c.captaincy
        lines += [a for a in c.achievements if a.endswith("trophy")][-4:]
        for i,line in enumerate(lines[:10]):
            self.ui.label(-1.28+(i//5)*1.30,.30-(i%5)*.15,line,.038,WHITE)
        self.ui.button(-1.29,-.81,1.15,"Back",self.dashboard)

    def manual_save(self):
        self.save()
        self.screen("Career saved",f"Slot {self.slot} · {self.store.path(self.slot).name}")
        self.actions([("Dashboard",self.dashboard)])

    def new_prompt(self):
        self.screen("Start a new career?","This replaces the current slot. Other slots are preserved.")
        self.actions([("Replace this slot",self.new_career),("Choose another slot",self.slots)],self.dashboard)

    def new_career(self):
        self.career=Career()
        self.save()
        self.profile()

    def form(self,title,subtitle,fields,on_save,back):
        self.screen(title,subtitle)
        self.entries={}
        for i,(key,label,value) in enumerate(fields):
            col=i//5; row=i%5
            x=-1.28+col*1.30; z=.32-row*.20
            self.ui.label(x,z,label,.038,MUTED)
            e=DirectEntry(parent=self.ui.root,pos=(x,0,z-.085),scale=.045,
                width=24,numLines=1,focus=0,initialText=str(value),text_font=self.game.font,
                text_fg=WHITE,frameColor=(.09,.16,.23,1),text_scale=1)
            self.entries[key]=e
        self.submit=lambda:on_save({k:e.get() for k,e in self.entries.items()})
        self.ui.button(.12,-.81,1.19,"Save changes",self.submit)
        self.ui.button(-1.29,-.81,1.15,"Back",back)

    def error(self,message,back):
        self.screen("Check your entries",message)
        self.actions([("Return",back)],back)

    def profile(self):
        p=self.career.profile
        self.screen("Player customization",f"{p['name']}  ·  {p['role']}  ·  Overall {self.career.overall}")
        if p["avatar"] and Path(p["avatar"]).is_file():
            tex=TexturePool.loadTexture(Filename.fromOsSpecific(p["avatar"]))
            if tex: DirectFrame(parent=self.ui.root,image=tex,pos=(1.08,0,.60),
                frameSize=(-.18,.18,-.18,.18),image_scale=(.17,1,.17))
        else:
            self.ui.label(1.03,.61,p["nickname"][:2].upper(),.095,GOLD)
        self.actions([("Personal details",self.personal),("Appearance",self.appearance),
            ("Cricket role",self.roles),("Player ratings",self.ratings),
            ("Dashboard",self.dashboard)],self.dashboard)

    def personal(self):
        p=self.career.profile
        keys=("name","nickname","age","country","city","number","avatar")
        def save(values):
            try:
                age=int(values["age"]); number=int(values["number"])
                if not 12<=age<=60 or not 0<=number<=999 or not values["name"].strip(): raise ValueError()
                if values["avatar"] and not Path(values["avatar"]).is_file():
                    raise ValueError("Avatar file does not exist")
                if values["avatar"]:
                    from PIL import Image
                    self.store.root.mkdir(parents=True,exist_ok=True)
                    target=self.store.root/f"avatar-{self.slot}.png"
                    with Image.open(values["avatar"]) as image:
                        image=image.convert("RGB"); image.thumbnail((256,256))
                    image.save(target)
                    values["avatar"]=str(target)
                p.update(values); p["age"]=age; p["number"]=number
                self.career.team["squad"][0]=p["name"]
                self.save(); self.profile()
            except (ValueError,OSError) as e: self.error(str(e) or "Enter a valid age, number and name.",self.personal)
        self.form("Personal details","Avatar accepts a local image file path.",
                  [(k,k.title(),p[k]) for k in keys],save,self.profile)

    def appearance(self):
        p=self.career.profile
        self.screen("Appearance",f"Height {p['height']}%  |  Body {p['body']}  |  Skin {p['skin']}  |  Hair {p['hair']}")
        choices=[("Face",3),("hair",4),("skin",5),("body",3),("helmet",3),("bat",3),
                 ("gloves",3),("pads",3),("shoes",3),("jersey",3)]
        for i,(key,count) in enumerate(choices):
            col=i//5; row=i%5
            actual=key.lower()
            self.ui.button(-1.29+col*1.3,.32-row*.15,1.19,
                f"{key.title()}  {p[actual]+1}/{count}",
                lambda k=actual,n=count:self.cycle(k,n))
        self.ui.button(-1.29,-.47,1.19,"Height +",self.height)
        self.ui.button(-1.29,-.81,1.19,"Back",self.profile)

    def cycle(self,key,count):
        self.career.profile[key]=(self.career.profile[key]+1)%count
        self.save(); self.appearance()

    def height(self):
        p=self.career.profile
        p["height"]=90 if p["height"]>=110 else p["height"]+5
        self.save(); self.appearance()

    def roles(self):
        self.screen("Cricket role","Select the player's primary role.")
        self.actions([(r,lambda r=r:self.set_role(r)) for r in ROLES],self.profile)

    def set_role(self,role):
        self.career.profile["role"]=role
        self.save(); self.profile()

    def ratings(self):
        r=self.career.profile["ratings"]
        def save(values):
            try:
                nums={k:int(v) for k,v in values.items()}
                if any(not 1<=n<=100 for n in nums.values()): raise ValueError()
                r.update(nums); self.save(); self.profile()
            except ValueError: self.error("Ratings must be between 1 and 100.",self.ratings)
        self.form("Player ratings","Ratings influence selection and training.",
                  [(k,k,r[k]) for k in RATINGS],save,self.profile)

    def team(self):
        t=self.career.team
        self.screen("Team management",f"{t['name']}  ({t['abbr']})  ·  {t['stadium']}")
        self.crest(t)
        self.actions([("Team details",self.team_details),("Team colours / logo",self.team_colours),
                      ("Playing XI",lambda:self.lineup(0)),("Squad names",self.squad),
                      ("Captain / vice-captain",self.captaincy)],self.dashboard)

    def crest(self,t):
        from panda3d.core import LineSegs
        shapes=[
            [(-.16,.13),(.16,.13),(.14,-.06),(0,-.19),(-.14,-.06),(-.16,.13)],
            [(-.18,0),(0,.18),(.18,0),(0,-.18),(-.18,0)],
            [(-.17,-.14),(-.17,.14),(.17,.14),(.17,-.14),(-.17,-.14)],
            [(-.18,.12),(-.06,.12),(0,.19),(.06,.12),(.18,.12),(0,-.18),(-.18,.12)],
            [(-.16,.16),(.16,.16),(.18,-.02),(0,-.19),(-.18,-.02),(-.16,.16)]]
        lines=LineSegs("team crest")
        lines.setThickness(3); lines.setColor(*COLORS[t["primary"]],1)
        for i,(x,z) in enumerate(shapes[t["logo"]]):
            if i==0: lines.moveTo(1.04+x,0,.60+z)
            else: lines.drawTo(1.04+x,0,.60+z)
        self.ui.root.attachNewNode(lines.create())
        self.ui.label(1.04,.57,t["abbr"][:4],.063,GOLD,TextNode.ACenter)

    def team_details(self):
        t=self.career.team
        def save(v):
            if not v["name"].strip() or not 1<=len(v["abbr"])<=4:
                self.error("Enter a name and a 1–4 letter abbreviation.",self.team_details); return
            t.update(v); self.save(); self.team()
        self.form("Team details","Name your club and home ground.",
                  [(k,k.title(),t[k]) for k in ("name","abbr","stadium")],save,self.team)

    def team_colours(self):
        t=self.career.team
        self.screen("Team colours and logo","Cycle through the available designs.")
        self.actions([(f"{k.title()} {t[k]+1}",lambda k=k:self.team_colour(k))
                      for k in ("primary","secondary","logo")],self.team)

    def team_colour(self,key):
        t=self.career.team; t[key]=(t[key]+1)%len(COLORS)
        self.save(); self.team_colours()

    def lineup(self,page):
        t=self.career.team
        self.screen("Playing XI",f"Select a player to swap between XI and substitutes. Page {page+1}/2")
        indices=t["xi"]+[i for i in range(len(t["squad"])) if i not in t["xi"]]
        subset=indices[page*8:(page+1)*8]
        for i,n in enumerate(subset):
            col=i//4; row=i%4
            flag="XI" if n in t["xi"] else "SUB"
            self.ui.button(-1.29+col*1.30,.32-row*.17,1.19,f"{flag}  {t['squad'][n]}",lambda n=n:self.swap_picker(n,page))
        self.ui.button(.12,-.81,1.19,"Next page",lambda:self.lineup(1-page))
        self.ui.button(-1.29,-.81,1.15,"Back",self.team)

    def swap_picker(self,n,page):
        t=self.career.team
        candidates=[i for i in range(len(t["squad"])) if (i in t["xi"])!=(n in t["xi"])]
        self.screen("Swap "+t["squad"][n],"Choose a replacement.")
        self.actions([(t["squad"][i],lambda i=i:self.swap(n,i,page)) for i in candidates],
                     lambda:self.lineup(page))

    def swap(self,a,b,page):
        t=self.career.team
        t["xi"][t["xi"].index(a if a in t["xi"] else b)]=b if a in t["xi"] else a
        if t["captain"] not in t["xi"]: t["captain"]=t["xi"][0]
        if t["vice"] not in t["xi"] or t["vice"]==t["captain"]:
            t["vice"]=next(x for x in t["xi"] if x!=t["captain"])
        self.save(); self.lineup(page)

    def squad(self):
        self.screen("Squad names","Edit the first or second group of players.")
        self.actions([("Players 1–8",lambda:self.squad_form(0)),("Players 9–16",lambda:self.squad_form(8))],self.team)

    def squad_form(self,start):
        t=self.career.team
        def save(v):
            for k,name in v.items():
                if name.strip(): t["squad"][int(k)]=name
            self.career.profile["name"]=t["squad"][0]
            self.save(); self.squad()
        self.form("Squad names","Player 1 is your career character.",
            [(str(i),f"Player {i+1}",t["squad"][i]) for i in range(start,start+8)],save,self.squad)

    def captaincy(self):
        c=self.career; t=c.team
        self.screen("Captaincy",f"Captain {t['squad'][t['captain']]}  |  Vice {t['squad'][t['vice']]}")
        actions=[("Choose captain",lambda:self.pick_leader("captain")),
                 ("Choose vice-captain",lambda:self.pick_leader("vice")),
                 ("Batting order",self.batting_order)]
        if c.level>=6 and c.level<8: actions.append(("IPL auction",self.auction))
        self.actions(actions,self.dashboard)

    def pick_leader(self,key):
        t=self.career.team
        self.screen("Choose "+key,"Your player needs earned captaincy to captain the national or IPL side.")
        ids=t["xi"][:10]
        self.actions([(t["squad"][i],lambda i=i:self.set_leader(key,i)) for i in ids
                      if i!=0 or self.career.is_captain],self.captaincy)

    def set_leader(self,key,i):
        t=self.career.team; other="vice" if key=="captain" else "captain"
        if t[other]==i: t[other]=t[key]
        t[key]=i; self.save(); self.captaincy()

    def batting_order(self,back=None,selected=None):
        back=back or self.captaincy
        t=self.career.team
        self.screen("Batting order","Select two players to exchange their positions.")
        for pos,n in enumerate(t["xi"]):
            col=pos//6; row=pos%6
            prefix="✓ " if selected==pos else ""
            self.ui.button(-1.29+col*1.30,.32-row*.15,1.19,
                f"{prefix}{pos+1}. {t['squad'][n]}",lambda pos=pos:self.order_pick(pos,selected,back))
        self.ui.button(-1.29,-.81,1.15,"Back",back)

    def order_pick(self,pos,selected,back):
        if selected is None:
            self.batting_order(back,pos); return
        xi=self.career.team["xi"]
        xi[pos],xi[selected]=xi[selected],xi[pos]
        self.save()
        self.game.apply_batting_order()
        self.batting_order(back)

    def auction(self):
        bids=self.career.auction()
        self.save()
        self.screen("IPL auction",f"Contract awarded to {bids[0][0]} · {bids[0][1]} credits")
        self.actions([(f"{team}  |  {bid}",self.captaincy) for team,bid in bids],self.captaincy)

    def training(self):
        c=self.career
        self.screen("Training centre","Each session improves its listed attributes. Three sessions per match.")
        self.actions([(name,lambda name=name:self.train(name)) for name in TRAINING],self.dashboard)

    def train(self,name):
        c=self.career
        used=c.settings.get("training_used",0)
        if used<3:
            c.train(name); c.settings["training_used"]=used+1; self.save()
            self.training()
        else:
            self.error("Play a match to unlock more training sessions.",self.training)

    def formats(self):
        self.screen("Career fixtures",f"Selection rating {self.career.overall+self.career.reputation}  |  {LEVELS[self.career.level]}")
        self.actions([(name,lambda name=name:self.begin(name,"career")) for name in FORMATS],self.dashboard)

    def begin(self,fmt,kind):
        self.game.start_career(self.slot,self.career,fmt,kind)

    def resume(self):
        self.game.resume_career(self.slot,self.career)

    def tournaments(self):
        c=self.career
        self.screen("Tournament centre","League standings lead to semi-finals and a final.")
        actions=[]
        for name in ("Domestic Cup","World Cup","ODI World Cup","IPL"):
            if name in ("World Cup","ODI World Cup") and c.level<4: continue
            if name=="IPL" and c.level<6: continue
            actions.append((name,lambda name=name:self.tournament(name)))
        if c.tournament and not c.tournament.get("complete"):
            t=c.tournament
            actions.insert(0,(f"Continue · {t['name']}",self.continue_tournament))
            actions.append(("Standings",self.standings))
            self.ui.label(-1.29,.40,f"{t['stage']}  |  Next: {c.tournament_opponent()}",.038,GOLD)
        if c.tournament and c.tournament.get("complete"):
            actions.append(("Tournament awards",self.tournament_awards))
        self.actions(actions,self.dashboard)

    def tournament_awards(self):
        t=self.career.tournament
        self.screen(t["name"]+" results",f"Champion · {t.get('champion','Unknown')}")
        for i,(award,name) in enumerate(t.get("awards",{}).items()):
            self.ui.label(-1.28,.30-i*.17,f"{award}  ·  {name}",.046,WHITE)
        self.ui.button(-1.29,-.81,1.15,"Back",self.tournaments)

    def tournament(self,name):
        c=self.career
        if c.tournament and not c.tournament.get("complete"):
            self.screen("Start a new tournament?","This replaces the current tournament standings.")
            self.actions([("Start new",lambda:self.start_tournament(name)),("Continue current",self.continue_tournament)],self.tournaments)
        else: self.start_tournament(name)

    def start_tournament(self,name):
        self.career.tournament_start(name); self.save()
        self.continue_tournament()

    def continue_tournament(self):
        t=self.career.tournament
        self.begin("ODI" if t["name"]=="ODI World Cup" else "T20","tournament")

    def standings(self):
        t=self.career.tournament
        self.screen(t["name"]+" standings",t["stage"])
        ranked=sorted(t["table"],key=lambda n:(t["table"][n]["points"],
                      t["table"][n]["for"]-t["table"][n]["against"]),reverse=True)
        for i,n in enumerate(ranked):
            r=t["table"][n]
            self.ui.label(-1.28+(i//5)*1.3,.30-(i%5)*.14,
                          f"{i+1}. {n}  |  {r['points']} pts",.038,WHITE)
        self.ui.button(-1.29,-.81,1.15,"Back",self.tournaments)

    def preferences(self):
        c=self.career
        self.screen("Celebration settings","Changes apply to this career.")
        keys=("animations","commentary","crowd","replay","fireworks")
        actions=[(f"{k.title()}  {'ON' if c.settings[k] else 'OFF'}",lambda k=k:self.toggle(k)) for k in keys]
        actions.append((f"Duration  {c.settings['duration']} seconds",self.duration))
        self.actions(actions,self.dashboard)

    def toggle(self,key):
        self.career.settings[key]=not self.career.settings[key]
        self.save()
        self.game.update_crowd()
        self.preferences()

    def duration(self):
        c=self.career
        c.settings["duration"]=2 if c.settings["duration"]>=8 else c.settings["duration"]+2
        self.save(); self.preferences()

    def records(self):
        c=self.career
        self.screen("Statistics & records",f"{c.profile['name']}  ·  {LEVELS[c.level]}")
        average=f"{c.average:.1f}" if c.average is not None else "—"
        self.ui.label(-1.28,.34,f"Matches {c.played}  |  Runs {c.runs}  |  Best {c.best}  |  Average {average}",.045,WHITE)
        self.ui.label(-1.28,.22,f"Strike rate {c.strike_rate:.1f}  |  Fifties {c.fifties}  |  Centuries {c.centuries}",.043,WHITE)
        self.ui.label(-1.28,.10,f"Wickets {c.wickets}  |  Five-wicket hauls {c.five_wickets}  |  Contracts {len(c.contracts)}",.043,WHITE)
        self.ui.button(-1.29,-.18,1.19,"Match history",lambda:self.history(0))
        self.ui.button(.01,-.18,1.19,"Achievements",lambda:self.history(-1))
        self.ui.button(-1.29,-.81,1.15,"Back",self.dashboard)

    def history(self,page):
        c=self.career
        self.screen("Achievements" if page<0 else "Match history","Saved career records")
        if page<0:
            for i,s in enumerate(c.achievements[-10:]):
                self.ui.label(-1.28+(i//5)*1.30,.31-(i%5)*.14,s,.038,WHITE)
            self.ui.button(-1.29,-.81,1.15,"Back",self.records); return
        for i,r in enumerate(c.history[page*8:(page+1)*8]):
            self.ui.label(-1.28+(i//4)*1.30,.31-(i%4)*.15,
                f"{r['format']}  |  {r['runs']} runs  |  {r['wickets']} wkts",.038,WHITE)
        self.ui.button(-1.29,-.81,1.15,"Back",self.records)
        if (page+1)*8<len(c.history): self.ui.button(.01,-.81,1.19,"Next",lambda:self.history(page+1))
        if page: self.ui.button(.01,-.60,1.19,"Previous",lambda:self.history(page-1))

    def timeline(self):
        c=self.career
        self.screen("Career timeline",f"Current level  ·  {LEVELS[c.level]}")
        for i,level in enumerate(LEVELS):
            self.ui.label(-1.28+(i//5)*1.30,.32-(i%5)*.15,
                          ("● " if i<=c.level else "○ ")+level,.039,GOLD if i==c.level else MUTED)
        self.ui.button(-1.29,-.81,1.15,"Back",self.dashboard)


