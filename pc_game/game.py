"""Playable cricket session and presentation."""
import io
import math
import random
from pathlib import Path
from panda3d.core import PNMImage, StringStream, Texture, Vec3, Filename
from .scene import Scene
from .simulation import Simulation, Swing
from .transports import Transports
from .feedback import Feedback
from .match import Innings
from .ui import Interface
from .geometry import ring
from .career_session import CareerSession
from .career_ui import CareerUI
from .celebrations import Celebrations
from .celebration_view import CelebrationView
from .fielding import Field
from .field_view import FieldView
from .career_events import delivery_events
from .pitch_marker import PitchMarker


SHOTS=[
    Swing(.35,0,.06,"Defensive Shot"),
    Swing(.85,0,.10,"Straight Drive"),
    Swing(.90,-.55,.12,"Cover Drive"),
    Swing(.95,.75,.12,"Cut Shot"),
    Swing(1.3,-.8,.24,"Pull Shot"),
    Swing(1.2,.1,.48,"Lofted Shot"),
]


class CricketGame(CareerSession, Scene):
    def __init__(self, ip_override=None, window_type=None, bluetooth_com=None, controller_port=8765):
        super().__init__(window_type=window_type)
        self.rng=random.Random()
        self.ip_override=ip_override
        self.server=Transports(bluetooth_com,controller_port)
        self.server.start()
        self.feedback=Feedback(self.server,self.on_game_event)
        self.field=Field()
        self.sim=Simulation(self.blade_at,self.sim_event,self.field)
        import os
        font_path=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/"segoeui.ttf"
        self.font=self.loader.loadFont(str(Filename.fromOsSpecific(str(font_path)))) if font_path.exists() else None
        if self.font: self.font.setPixelsPerUnit(48)
        self.targets=self.render.attachNewNode("challenge targets")
        for x in (-12,12):
            for inner,outer in ((2.6,2.9),(1.5,1.7),(.4,.6)):
                marker=ring(self.targets,inner,outer,.032,(.98,.68,.20))
                marker.setPos(x,22,0)
        self.targets.hide()
        self.target_hit=False
        self.ui=Interface(self)
        self.career_ui=CareerUI(self)
        self.celebrations=Celebrations()
        self.batter_celebrations={}
        self.celebration_view=CelebrationView(self)
        self.field_view=FieldView(self)
        self.pitch_marker=PitchMarker(self)
        self.pending_replay=False
        self.mode="menu"
        self.user_batting=True
        self.paused=False
        self.overlay="menu"
        self.selected=1
        self.pace=14.
        self.beginner_assist=True
        self.length="Good"
        self.delivery_type="Seam"
        self.night=False
        self.camera_mode=0
        self.accumulator=0.
        self.wait=0.
        self.last_swing=-1
        self.message="Choose a game mode"
        self.shot=""
        self.bowl_speed=0.
        self.innings=[Innings(),Innings()]
        self.innings_index=0
        self.user_first=True
        self.target=24
        self.challenge_hits=0
        self.delivery_line=0.
        self.replay=[]
        self.replay_index=0
        self.replaying=False
        self.commentary_log=[]
        self.sound={}
        self.load_audio()
        self.accept("space",self.action)
        for i in range(1,7):
            self.accept(str(i),self.choose,[i-1])
        self.accept("escape",self.escape)
        self.accept("c",self.camera_cycle)
        self.accept("r",self.replay_start)
        self.accept("v",self.show_commentary)
        self.accept("n",self.toggle_night)
        self.accept("l",self.cycle_length)
        self.accept("t",self.cycle_delivery)
        self.accept("equal",self.adjust_pace)
        self.accept("minus",self.adjust_pace,[-2])
        self.accept("window-event",self.window_changed)
        self.ui.menu()
        self.camera.setPos(3.5,-4.8,2.5)
        self.camera.lookAt(-3.6,0,1.2)
        self.taskMgr.add(self.frame,"cricket-frame")

    def load_audio(self):
        base=Path(__file__).resolve().parent.parent/"assets"/"sounds"
        for name in ("hit","bounce","boundary","six","wicket","start","menu","crowd"):
            path=base/(name+".wav")
            if path.exists():
                self.sound[name]=self.loader.loadSfx(Filename.fromOsSpecific(str(path)))
        if "crowd" in self.sound:
            self.sound["crowd"].setLoop(True)
            self.sound["crowd"].setVolume(.28)
            self.sound["crowd"].play()

    def play_sound(self,name):
        if name in self.sound:
            self.sound[name].play()

    def qr_texture(self,address):
        import qrcode
        data=io.BytesIO()
        qrcode.make(address).save(data,format="PNG")
        image=PNMImage()
        image.read(StringStream(data.getvalue()),"qr.png")
        tex=Texture("controller QR")
        tex.load(image)
        return tex

    def set_night(self,value):
        self.night=value
        self.stadium.set_night(value)
        self.setBackgroundColor(*((.035,.06,.13,1) if value else (.46,.70,.82,1)))
        if self.overlay=="settings":
            self.ui.settings()

    def toggle_night(self):
        self.set_night(not self.night)

    def adjust_pace(self,step=2):
        self.pace=max(10.,min(32.,self.pace+step))
        if self.overlay=="settings": self.ui.settings()
        else: self.message=f"Bowling pace {self.pace:.0f} m/s"

    def cycle_pace(self):
        self.pace=10. if self.pace>=30 else min(30.,self.pace+4)
        self.ui.settings()

    def toggle_beginner_assist(self):
        self.beginner_assist=not self.beginner_assist
        self.ui.settings()

    def cycle_length(self):
        lengths=("Full","Good","Short")
        self.length=lengths[(lengths.index(self.length)+1)%3]
        if self.overlay=="settings": self.ui.settings()
        else: self.message=self.length+" length"

    def cycle_delivery(self):
        kinds=("Seam","Spin","Straight")
        self.delivery_type=kinds[(kinds.index(self.delivery_type)+1)%3]
        if self.overlay=="settings": self.ui.settings()
        else: self.message=self.delivery_type+" delivery"

    def toss(self):
        self.overlay="toss"
        self.ui.dialog("Coin Toss","Call the coin to decide the first innings.",[
            ("Heads",lambda:self.call_toss("Heads")),("Tails",lambda:self.call_toss("Tails")),
            ("Back",self.menu)])

    def call_toss(self,call):
        coin=self.rng.choice(("Heads","Tails"))
        if coin==call:
            self.ui.dialog("Toss won",coin+"  ·  Choose your innings",[
                ("Bat first",lambda:self.start("match",True)),
                ("Bowl first",lambda:self.start("match",False))])
        else:
            first=self.rng.choice((True,False))
            self.ui.dialog("Toss lost",coin+"  ·  Opponent chose "+("bowl" if first else "bat"),[
                ("Start match",lambda:self.start("match",first)),("Back",self.menu)])

    def menu(self):
        self.mode="menu"
        self.celebration_view.clear()
        self.pitch_marker.hide()
        self.targets.hide()
        self.overlay="menu"
        self.paused=False
        self.replaying=False
        self.sim.phase="idle"
        self.ball.hide()
        self.ui.menu()

    def start(self,mode,user_first=True):
        self.mode=mode
        if mode=="challenge": self.targets.show()
        else: self.targets.hide()
        self.user_first=user_first
        self.user_batting=user_first if mode in ("match","career") else True
        self.celebrations=Celebrations()
        self.batter_celebrations={}
        self.celebration_view.clear()
        self.pending_replay=False
        self.pending_field=None
        self.field.set_preset("Balanced")
        self.innings=[Innings(),Innings()]
        self.innings_index=0
        self.challenge_hits=0
        self.commentary_log=[]
        self.paused=False
        self.replaying=False
        self.overlay=""
        self.sim.phase="idle"
        self.sim.swing=None
        self.wait=2.5
        self.accumulator=0
        self.camera_mode=0
        self.message="Get ready · Space to swing" if self.user_batting else "Choose a delivery · Space to bowl"
        self.shot=""
        self.replay=[]
        self.ball.hide()
        self.arrange_players()
        self.ui.hud()
        self.play_sound("start")

    def arrange_players(self):
        self.batter.root.setPos(*((-.45,0,.07) if self.user_batting else (.45,18,.07)))
        self.batter.root.setH(0 if self.user_batting else 180)
        self.bowler.root.setPos(*((0,18,.07) if self.user_batting else (0,0,.07)))
        self.bowler.root.setH(180 if self.user_batting else 0)
        self.apply_customization()

    def canonical(self,p):
        return tuple(p) if self.user_batting else (-p[0],18-p[1],p[2])

    def blade_at(self,progress,direction):
        self.batter.pose(progress,direction)
        a,b=self.batter.blade(self.render)
        return self.canonical(a),self.canonical(b)

    def choose(self,index):
        if self.overlay or self.mode=="menu":
            return
        if not self.user_batting:
            self.length=("Full","Good","Short")[index%3]
            self.delivery_line=(-.20,0,.20)[index//2] if index<3 else (-1.5,1.5,0)[index-3]
            self.message=f"{self.length} length · line {self.delivery_line:+.1f} · Space to bowl"
        else:
            self.selected=index
            self.shot=SHOTS[index].shot
            self.swing(SHOTS[index])

    def action(self):
        if self.overlay or self.mode=="menu" or self.celebration_view.remaining>0:
            return
        if self.user_batting:
            self.swing(SHOTS[self.selected])
        elif self.sim.phase in ("idle","dead") and self.player_bowling():
            pace=self.pace
            spin=0
            if self.mode=="career":
                c=self.career_ui.career
                pace*=.85+c.profile["ratings"]["Bowling"]/400
                if c.profile["role"]=="Spin bowler" or self.delivery_type=="Spin": spin=8
            self.bowl(pace,self.delivery_line,{"Full":6.5,"Good":4.5,"Short":2.8}[self.length],spin)

    def swing(self,motion):
        if self.celebration_view.remaining>0: return
        if self.mode=="career" and self.user_batting:
            c=self.career_ui.career
            r=c.profile["ratings"]
            fatigue=min(.08,self.innings[self.innings_index].balls/1200)*(100-r["Stamina"])/100
            speed=motion.speed*(.72+r["Power"]/260+r["Timing"]/1000-fatigue)
            direction=motion.direction*(.85+r["Shot accuracy"]/670)
            motion=Swing(speed,direction,motion.loft,motion.shot)
        if self.sim.start_swing(motion):
            self.shot=motion.shot
            self.message=motion.shot

    def bowl(self,speed,line,bounce,spin):
        if getattr(self,"pending_field",None):
            if isinstance(self.pending_field,list): self.field.set_positions(self.pending_field)
            else: self.field.set_preset(self.pending_field)
            self.pending_field=None
        if self.mode=="career" and not self.user_batting:
            self.delivery_bowler=self.current_bowler()
            self.career_bowling["over_bowler"]=self.delivery_bowler
        self.field.user_skill=60
        if self.mode=="career" and not self.user_batting and self.delivery_bowler!=0:
            self.field.user_skill=self.career_ui.career.profile["ratings"]["Fielding"]
        self.delivery_line=line
        self.target_hit=False
        self.bowl_speed=speed*3.6
        self.sim.protect_batter=self.user_batting and self.beginner_assist
        self.sim.deliver(speed,line,bounce,spin)
        self.pitch_marker.show_delivery(self.sim.ball,self.canonical)
        self.ball.show()
        self.replay=[]
        self.ai_triggered=False
        self.bowler.pose(0,0)

    def sim_event(self,name,data):
        if name=="hit" and self.user_batting:
            self.feedback.event(name,data)
        else:
            self.on_game_event(name,data)

    def on_game_event(self,name,data):
        if name=="delivery":
            self.message="Delivery in play"
        elif name=="bounce":
            self.pitch_marker.hide()
            self.play_sound("bounce")
        elif name=="fielding":
            self.field_label=data["label"]
            self.message=data["label"]
            if (self.mode=="career" and not self.user_batting and self.delivery_bowler!=0
                    and self.field.last_index==0 and data["label"]!="Stumping"):
                stats=self.career_bowling.setdefault("fielding",{"catches":0,"runouts":0,"saves":0})
                key="catches" if "catch" in data["label"].lower() else "runouts" if "hit" in data["label"].lower() or "run out" in data["label"].lower() else "saves"
                stats[key]+=1
        elif name=="hit":
            self.pitch_marker.hide()
            self.shot=data["shot"]
            self.message="Middle of the bat!" if data["grade"]=="perfect" else "Contact · "+data["shot"]
            self.play_sound("hit")
        elif name=="finish":
            self.play_sound({"four":"boundary","six":"six","wicket":"wicket"}.get(data["result"],""))
            inn=self.innings[self.innings_index]
            before_runs,before_balls,before_wickets=inn.runs,inn.balls,inn.wickets
            striker=inn.striker
            previous=inn.lines.get(str(striker),{}).get("runs",0)
            was_bowling=self.player_bowling()
            self.message=inn.balls_result(data["result"],data["position"],abs(self.delivery_line)>1.2,data.get("completed",0))
            if data["result"]=="protected": self.message="Beginner protection · Dot ball"
            self.commentary_log.append(f"{inn.overs}  |  {self.message}")
            self.commentary_log=self.commentary_log[-20:]
            if self.mode=="training" and data["result"] in ("dot","wicket"):
                self.message+=" · Try swinging as the ball reaches the crease"
            if self.mode=="challenge" and data["result"] in ("runs","four","six"):
                if self.target_hit:
                    self.challenge_hits+=1
                    self.message+=f" · Target {self.challenge_hits}/3"
            self.wait=3
            self.ball.hide()
            self.celebrate_delivery(striker,previous,data["result"])
            if self.mode=="career":
                self.career_delivery(before_runs,before_balls,before_wickets,was_bowling,data["result"])
                return
            if self.mode=="match":
                if self.innings_index==1 and inn.runs>self.innings[0].runs:
                    self.finish_game("Chase completed")
                elif inn.complete():
                    if self.innings_index==0:
                        self.innings_index=1
                        self.user_batting=not self.user_first
                        self.sim.phase="idle"
                        self.sim.swing=None
                        self.arrange_players()
                        self.wait=4
                        self.message="Innings break · Target "+str(self.innings[0].runs+1)
                    else:
                        a,b=self.innings[0].runs,self.innings[1].runs
                        self.finish_game("Match tied" if a==b else "Second innings won" if b>a else "First innings won")
            elif self.mode=="target" and inn.runs>=self.target:
                self.finish_game("Target reached")
            elif self.mode=="target" and inn.complete():
                self.finish_game("Target missed")
            elif self.mode=="challenge" and inn.balls>=6:
                self.finish_game("Challenge complete" if self.challenge_hits>=3 else "Challenge ended")

    def finish_game(self,title):
        self.overlay="result"
        self.paused=True
        self.ui.dialog(title,"Score "+str(self.innings[self.innings_index].runs),[
            ("Play again",lambda:self.start(self.mode,self.user_first)),
            ("Main menu",self.menu)])

    def frame(self,task):
        dt=min(.05,self.taskMgr.globalClock.getDt())
        celebrating=self.celebration_view.remaining>0
        if celebrating and self.overlay!="pause":
            self.celebration_view.update(dt)
            if self.celebration_view.remaining<=0:
                self.wait=max(self.wait,1.2)
                if self.pending_replay and not self.overlay:
                    self.pending_replay=False; self.replay_start()
        if self.mode!="menu" and not self.paused and not self.replaying and not celebrating:
            connected,motion=self.server.snapshot()
            if connected and self.user_batting and motion.active and motion.swing!=self.last_swing:
                self.last_swing=motion.swing
                shot=Swing(max(.65,motion.speed),motion.direction,motion.loft,motion.shot,True)
                if self.sim.queue_mobile_swing(shot):
                    self.shot=motion.shot
                    self.message="Phone swing detected"
                elif self.sim.phase=="approach":
                    self.message="Swing as the ball approaches the pitch mark"
            if self.sim.phase in ("idle","dead"):
                self.wait-=dt
                if self.wait<=0 and self.user_batting:
                    speed=self.pace+self.rng.uniform(-2,2)
                    line=self.rng.uniform(-.09,.09)
                    self.bowl(speed,line,{"Full":6.5,"Good":4.5,"Short":2.8}[self.length],
                              self.rng.choice((-1,1))*8 if self.delivery_type=="Spin" else self.rng.uniform(-2,2) if self.delivery_type=="Seam" else 0.)
                elif self.wait<=0 and not self.user_batting:
                    if self.mode=="career" and not self.player_bowling():
                        self.bowl(self.pace,0,4.5,0)
                    else:
                        self.message="Choose 1–6 for line and length · Space to bowl"
            self.accumulator+=dt
            while self.accumulator>=Simulation.DT and not self.paused:
                if not self.user_batting and self.sim.phase=="approach" and not self.ai_triggered and self.sim.ball.pos[1]<1.9:
                    self.ai_triggered=True
                    if self.rng.random()>.22:
                        self.sim.start_swing(self.rng.choice(SHOTS[1:]))
                self.sim.step()
                if self.mode=="challenge" and self.sim.phase=="struck":
                    x,y,z=self.sim.ball.pos
                    if z<3 and any((x-tx)**2+(y-22)**2 < 2.9**2 for tx in (-12,12)):
                        self.target_hit=True
                if self.sim.ball and self.sim.phase in ("approach","struck"):
                    self.replay.append((self.sim.ball.pos,self.sim.progress if self.sim.swing else 0.,self.sim.direction))
                    if len(self.replay)>1800: self.replay.pop(0)
                self.accumulator-=Simulation.DT
            if self.sim.ball and self.sim.phase in ("approach","struck"):
                self.ball.setPos(*self.canonical(self.sim.ball.pos))
                self.ball.show()
            else:
                self.ball.hide()
            if self.sim.phase=="approach":
                self.bowler.pose(min(1.,self.sim.age*5),0)
        if self.replaying and self.replay:
            self.replay_index+=dt*120
            index=min(int(self.replay_index),len(self.replay)-1)
            pos,progress,direction=self.replay[index]
            self.ball.setPos(*self.canonical(pos)); self.ball.show()
            self.batter.pose(progress,direction)
            if index==len(self.replay)-1:
                self.replaying=False
                self.ball.hide()
        self.pitch_marker.update(self.sim.phase,self.sim.ball)
        self.ui.update_connection()
        self.field_view.update()
        self.update_camera(dt)
        if self.mode!="menu" and not self.overlay:
            inn=self.innings[self.innings_index]
            target=("  ·  Target "+str(self.innings[0].runs+1)) if self.mode=="match" and self.innings_index==1 else ""
            if self.mode=="target": target="  ·  Target 24"
            if self.mode=="challenge": target=f"  ·  Targets {self.challenge_hits}/3"
            self.ui.update_hud(f"{inn.runs}/{inn.wickets}  ·  {inn.overs} ov"+target,
                "Controller connected" if self.server.snapshot()[0] else "Keyboard controls",
                f"{self.bowl_speed:.0f} km/h  ·  {self.length} {self.delivery_type}",self.message,self.shot)
        return task.cont

    def show_commentary(self):
        if self.mode=="menu" or self.overlay: return
        self.paused=True; self.overlay="pause"
        self.ui.clear()
        self.ui.panel(-.85,.84,1.7,1.68,(.035,.065,.115,.98))
        self.ui.label(-.75,.66,"Ball-by-ball commentary",.065)
        for i,line in enumerate(reversed(self.commentary_log[-6:])):
            self.ui.label(-.75,.47-i*.16,line,.038)
        self.ui.button(-.55,-.72,1.1,"Resume",self.escape)

    def camera_cycle(self):
        self.camera_mode=(self.camera_mode+1)%4

    def update_camera(self,dt):
        if self.celebration_view.remaining>0:
            pos,target=self.celebration_view.camera()
        elif self.mode=="menu":
            pos=Vec3(3.5+.7*math.sin(self.taskMgr.globalClock.getFrameTime()*.09),-4.8,2.5)
            target=Vec3(-3.6,0,1.2)
        else:
            pos,target=Vec3(2.5,-7.5,3.2),Vec3(0,8,1.0)
            if self.camera_mode==1:
                pos,target=Vec3(5,21,3),Vec3(0,8,1)
            elif self.camera_mode==2 and self.sim.ball:
                p=self.canonical(self.sim.ball.pos)
                target=Vec3(*p)
                pos=target+Vec3(5,-6,3)
            elif self.camera_mode==3:
                pos,target=Vec3(27,9,9),Vec3(0,9,1)
            if not self.user_batting and self.camera_mode==0:
                pos,target=Vec3(-4,26,3.5),Vec3(0,10,1)
        blend=min(1,dt*4)
        self.camera.setPos(self.camera.getPos()*(1-blend)+pos*blend)
        self.camera.lookAt(target)

    def replay_start(self):
        if self.replay and self.mode!="menu" and not self.overlay:
            self.replaying=True
            self.replay_index=0

    def escape(self):
        if self.mode=="career" and not self.overlay:
            self.paused=True; self.overlay="pause"
            self.ui.dialog("Paused","Career progress is saved after every delivery.",[
                ("Resume",self.escape),("Replay",self.resume_replay),("Captain tactics",self.career_tactics),
                ("Main menu",self.menu)])
        elif self.mode=="menu":
            self.menu()
        elif self.overlay=="pause":
            self.overlay=""; self.paused=False; self.ui.hud()
        elif not self.overlay:
            self.paused=True; self.overlay="pause"
            self.ui.dialog("Paused","Match paused",[
                ("Resume",self.escape),("Replay",self.resume_replay),("Main menu",self.menu)])
        else:
            self.menu()

    def resume_replay(self):
        self.overlay=""; self.paused=False
        self.ui.hud()
        self.replay_start()

    def window_changed(self,window):
        if not window: return
        if self.overlay=="menu" and hasattr(self,"ui"):
            self.ui.menu()
        elif self.overlay=="connection" and hasattr(self,"ui"):
            self.ui.connection()
        elif not self.overlay and hasattr(self,"ui"):
            self.ui.hud()

    def userExit(self):
        self.server.stop()
        super().userExit()
