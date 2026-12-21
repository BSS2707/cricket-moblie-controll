"""Post-delivery celebrations, camera subjects and stadium effects."""
import math
import random
from direct.gui.DirectGui import DirectFrame, DirectLabel
from panda3d.core import TextNode, Vec3
from .stadium import Player, NAVY, GOLD
from .career import COLORS, default_profile


class CelebrationView:
    def __init__(self,game):
        self.game=game
        self.remaining=0.
        self.total=0.
        self.root=game.render.attachNewNode("celebration")
        self.root.hide()
        self.actor=Player(game.stadium.s,self.root,(0,0,0),COLORS[0],True)
        self.fielder=Player(game.stadium.s,self.root,(0,0,0),COLORS[0])
        self.fielder.root.hide()
        self.teammates=[Player(game.stadium.s,self.root,(0,0,0),COLORS[0]) for _ in range(3)]
        self.trophy=self.root.attachNewNode("trophy")
        s=game.stadium.s
        s.box(self.trophy,(0,0,0),(.34,.25,.09),NAVY)
        s.box(self.trophy,(0,0,.15),(.07,.07,.28),GOLD)
        s.sphere(self.trophy,(0,0,.37),(.22,.17,.19),GOLD)
        self.trophy.hide()
        self.particles=[]
        self.sparks=[]
        self.hidden_subject=None
        self.overlay=None
        self.kind=""
        self.origin=Vec3(0)
        self.rng=random.Random(11)

    def show(self,kind,label,name="",duration=4,fireworks=True):
        self.clear()
        self.kind=kind
        self.total=self.remaining=max(1.5,min(10,duration))
        subject=self.game.batter if kind not in ("wicket","fielding") else self.game.bowler
        self.origin=subject.root.getPos(self.game.render)
        if kind=="fielding":
            x,y=self.game.field.last_position
            from panda3d.core import Point3
            self.origin=Point3(*self.game.canonical((x,y,.07)))
        self.actor.root.show() if kind not in ("wicket","fielding") else self.actor.root.hide()
        self.fielder.root.show() if kind in ("wicket","fielding") else self.fielder.root.hide()
        self.root.setPos(self.origin)
        self.root.setH(subject.root.getH(self.game.render))
        if kind!="fielding":
            self.hidden_subject=subject.root
            self.hidden_subject.hide()
        self.root.show()
        c=getattr(getattr(self.game,"career_ui",None),"career",None)
        if c and (c.profile["name"] in name or kind in ("trophy","victory")):
            self.actor.customize(c.profile,COLORS[c.team["primary"]],COLORS[c.team["secondary"]])
        for i,p in enumerate(self.teammates):
            p.root.setPos((-1.2,1.2,.1)[i],(1.1,1.1,2.2)[i],0)
            p.pose(0,0)
        if kind=="trophy": self.trophy.show()
        else: self.trophy.hide()
        if fireworks and kind in ("trophy","victory","milestone"):
            for i in range(75):
                node=self.game.stadium.s.box(self.root,(0,0,0),(.035,.035,.07),
                    (GOLD,COLORS[0],COLORS[1],(1,1,1))[i%4])
                velocity=Vec3(self.rng.uniform(-2,2),self.rng.uniform(-2,2),self.rng.uniform(3,7))
                self.particles.append((node,velocity))
        if fireworks and kind in ("trophy","victory","milestone"):
            for i in range(90):
                node=self.game.stadium.s.sphere(self.root,(0,0,0),(.025,.025,.025),(GOLD,COLORS[1],(1,.3,.15))[i%3])
                angle=self.rng.uniform(0,2*math.pi)
                speed=self.rng.uniform(1.5,3.5)
                velocity=Vec3(math.cos(angle)*speed,math.sin(angle)*speed,self.rng.uniform(-1.5,2.5))
                self.sparks.append((node,velocity))
        if hasattr(self.game,"sound") and "crowd" in self.game.sound:
            c=self.game.career_ui.career if self.game.mode=="career" else None
            if not c or c.settings.get("crowd",True): self.game.sound["crowd"].setVolume(.75)
        self.overlay=DirectFrame(parent=self.game.aspect2d,frameColor=(.035,.065,.115,.97),
                                 frameSize=(-.70,.70,-.17,.17),pos=(0,0,.54))
        self.overlay.setBin("fixed",80)
        DirectLabel(parent=self.overlay,text=label,text_font=self.game.font,text_scale=.083,
                    text_fg=(1,.77,.34,1),frameColor=(0,0,0,0),pos=(0,0,.01))
        DirectLabel(parent=self.overlay,text=name,text_font=self.game.font,text_scale=.041,
                    text_fg=(.94,.98,1,1),frameColor=(0,0,0,0),pos=(0,0,-.10))

    def update(self,dt):
        if self.remaining<=0: return
        self.remaining-=dt
        t=self.total-self.remaining
        self.actor.celebrate(min(1.,t*2))
        self.fielder.celebrate(min(1.,t*2))
        if self.kind=="fielding" and t<.8:
            self.fielder.root.setR(65*math.sin(t*math.pi/.8))
        else: self.fielder.root.setR(0)
        for i,p in enumerate(self.teammates):
            p.arm.setP(110*max(0,math.sin(t*5+i)))
        if self.kind=="trophy": self.trophy.setPos(0,.15,1.9+min(.4,t*.4))
        for node,v in self.sparks:
            u=t-.7
            if u<0 or u>1.5: node.hide()
            else:
                node.show(); node.setPos(v.x*u,v.y*u+1,3+v.z*u-2*u*u)
        for node,v in self.particles:
            node.setPos(v.x*t,v.y*t,1.5+v.z*t-2.1*t*t)
            node.setHpr(t*180,t*230,t*90)
            if node.getZ()<0: node.hide()
        if self.remaining<=0: self.clear()

    def clear(self):
        self.remaining=0
        self.root.hide()
        for node,_ in self.particles: node.removeNode()
        self.particles=[]
        for node,_ in self.sparks: node.removeNode()
        self.sparks=[]
        if self.hidden_subject:
            self.hidden_subject.show(); self.hidden_subject=None
        if hasattr(self.game,"sound") and hasattr(self.game,"career_ui"):
            self.game.update_crowd()
        if self.overlay: self.overlay.destroy(); self.overlay=None

    def camera(self):
        if self.kind=="boundary" and self.game.sim.ball:
            from panda3d.core import Point3
            p=Point3(*self.game.canonical(self.game.sim.ball.pos))
            return p+Vec3(4,-5,2.8),p
        return self.origin+Vec3(3,-4,2.15),self.origin+Vec3(0,0,1.1)
