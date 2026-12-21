"""Original stadium architecture and articulated cricket players."""
from math import sin, cos, pi
from panda3d.core import Vec4, AmbientLight, DirectionalLight, TextNode
from .geometry import Shapes, mesh, ring
from .surfaces import surface

GREEN=(.10,.40,.18)
NAVY=(.045,.09,.16)
WHITE=(.92,.95,.91)
GOLD=(.98,.70,.24)
SKIN=(.63,.36,.22)


class Player:
    def __init__(self, shapes, parent, position, kit, batting=False):
        self.root=parent.attachNewNode("batsman" if batting else "bowler")
        self.root.setPos(*position)
        s=shapes
        self.kit_parts=[]; self.skin_parts=[]; self.helmet_parts=[]
        self.pad_parts=[]; self.shoe_parts=[]; self.glove_parts=[]; self.bat_parts=[]
        s.sphere(self.root,(0,-.03,.018),(.49,.39,.018),(.04,.13,.065))
        for x in (-.16,.16):
            s.sphere(self.root,(x,0,.65),(.115,.13,.31),WHITE)
            s.box(self.root,(x,0,.36),(.17,.18,.58),WHITE)
            self.pad_parts.append(s.box(self.root,(x,.08,.45),(.205,.14,.58),(.73,.78,.72)))
            for z in (.25,.40,.55,.70):
                s.box(self.root,(x,.16,z),(.19,.035,.025),(.52,.60,.55))
            self.shoe_parts.append(s.sphere(self.root,(x,.06,.095),(.115,.24,.10),NAVY))
            s.box(self.root,(x,.06,.035),(.20,.38,.04),WHITE)
        self.torso=s.sphere(self.root,(0,0,1.08),(.31,.20,.40),kit)
        self.kit_parts.append(self.torso)
        s.box(self.root,(0,0,.83),(.48,.30,.065),NAVY)
        self.skin_parts.append(s.sphere(self.root,(0,0,1.48),(.13,.13,.14),SKIN))
        self.face=s.sphere(self.root,(0,0,1.66),(.18,.175,.225),SKIN)
        self.skin_parts.append(self.face)
        self.skin_parts.append(s.sphere(self.root,(0,.17,1.66),(.055,.07,.06),SKIN))
        self.hair=s.sphere(self.root,(0,-.10,1.69),(.17,.10,.17),(.10,.065,.04))
        self.stripe=s.box(self.root,(0,.18,1.22),(.38,.035,.055),NAVY)
        self.helmet_parts.append(s.sphere(self.root,(0,0,1.78),(.205,.205,.125),NAVY if batting else kit))
        if batting:
            s.box(self.root,(0,.18,1.73),(.32,.20,.035),NAVY)
            for z in (1.59,1.65):
                s.box(self.root,(0,.19,z),(.30,.025,.018),(.54,.59,.61))
            for x in (-.15,.15):
                s.box(self.root,(x,.14,1.64),(.018,.12,.14),(.54,.59,.61))
        number=TextNode("jersey number")
        self.number=number
        number.setText("18" if batting else "07")
        number.setAlign(TextNode.ACenter)
        number.setTextColor(*WHITE,1)
        label=self.root.attachNewNode(number)
        label.setPos(0,-.202,1.10); label.setScale(.18)
        self.arm=self.root.attachNewNode("swing shoulder")
        self.arm.setPos(.27,0,1.39)
        self.kit_parts.append(s.sphere(self.arm,(0,0,-.17),(.11,.11,.23),kit))
        s.sphere(self.arm,(0,0,-.32),(.078,.078,.085),SKIN)
        s.sphere(self.arm,(0,0,-.39),(.075,.075,.13),SKIN)
        self.glove_parts.append(s.sphere(self.arm,(0,0,-.45),(.09,.09,.10),WHITE if batting else SKIN))
        self.other=self.root.attachNewNode("other shoulder")
        self.other.setPos(-.27,0,1.39)
        self.kit_parts.append(s.sphere(self.other,(0,0,-.18),(.105,.105,.23),kit))
        s.sphere(self.other,(0,0,-.39),(.075,.075,.13),SKIN)
        self.glove_parts.append(s.sphere(self.other,(0,0,-.46),(.09,.09,.10),WHITE if batting else SKIN))
        self.bat=None
        if batting:
            self.bat=self.arm.attachNewNode("bat")
            self.bat.setPos(0,0,-.43)
            s.box(self.bat,(0,0,-.12),(.055,.055,.28),NAVY)
            self.bat_parts.append(s.box(self.bat,(0,0,-.52),(.15,.055,.58),(.79,.56,.30)))
            s.box(self.bat,(0,-.032,-.49),(.075,.012,.29),GOLD)
            self.pose(0,0)

    def customize(self,profile,primary,secondary):
        self.number.setText(str(profile["number"]))
        skin=((.63,.36,.22),(.78,.51,.34),(.43,.24,.14),(.90,.66,.48),(.30,.17,.10))[profile["skin"]]
        for part in self.skin_parts: part.setColor(*skin,1)
        for part in self.kit_parts: part.setColor(*primary,1)
        for part in self.helmet_parts: part.setColor(*((NAVY,primary,secondary)[profile["helmet"]]),1)
        for parts,key,colors in (
            (self.pad_parts,"pads",(WHITE,primary,secondary)),
            (self.glove_parts,"gloves",(WHITE,primary,secondary)),
            (self.shoe_parts,"shoes",(NAVY,primary,secondary)),
            (self.bat_parts,"bat",((.79,.56,.30),(.88,.69,.42),(.67,.43,.22)))):
            for part in parts: part.setColor(*colors[profile[key]],1)
        self.face.setScale(*((.18,.175,.225),(.20,.18,.21),(.16,.17,.24))[profile["face"]])
        self.hair.setScale(*((.17,.10,.13),(.19,.13,.20),(.15,.09,.09),(.19,.16,.24))[profile["hair"]])
        self.stripe.setColor(*secondary,1)
        width=(.92,1.,1.10)[profile["body"]]
        self.torso.setScale(.31*width,.20*width,.40)
        self.torso.setColorScale(*((1.,1.,1.,1.) if profile["jersey"]==0 else (*secondary,1)))
    
    def celebrate(self,amount):
        self.arm.setX(.27)
        self.arm.setHpr(0,20+amount*150,-12)
        self.other.setHpr(0,12,12)

    def pose(self,swing,direction):
        if self.bat:
            swing = swing if swing < .65 else .65*(1-swing)/.35
            self.arm.setX(.27-.28*max(0.,1-swing*5))
            self.arm.setHpr(direction*42,20+swing*112,-12)
            self.bat.setHpr(0,-35,0)
            self.other.setHpr(-direction*20,12+swing*72,12)
        else:
            self.arm.setP(160*sin(swing*pi))
            self.other.setP(-35*sin(swing*pi))

    def blade(self,relative_to):
        return (tuple(relative_to.getRelativePoint(self.bat,(0,0,-.25))),
                tuple(relative_to.getRelativePoint(self.bat,(0,0,-.81))))


def tier_band(parent,r0,r1,z0,z1,color):
    vertices=[]; faces=[]
    for i in range(129):
        t=2*pi*i/128
        for r,z in ((r0,z0),(r1,z1)):
            vertices.append(((r*cos(t),9+r*sin(t),z),(0,0,1)))
    for i in range(128):
        a=2*i
        faces.extend(((a,a+1,a+2),(a+1,a+3,a+2)))
    node=parent.attachNewNode(mesh("stadium tier",vertices,faces))
    node.setColor(*color,1); node.setTwoSided(True)


class Stadium:
    def __init__(self,render):
        self.root=render.attachNewNode("stadium")
        self.s=s=Shapes()
        r=self.root
        s.box(r,(0,9,-.24),(115,115,.4),GREEN)
        for i in range(-8,9):
            x=i*5
            color=(.13,.48,.22) if i%2 else (.105,.41,.18)
            surface(r,"mown grass",x-2.5,x+2.5,-34,52,.005,color,"grass.png",1.7,28)
        s.box(r,(0,9,.025),(3.1,24,.06),(.60,.46,.25))
        surface(r,"prepared pitch",-1.55,1.55,-3,21,.061,(.83,.64,.36),"pitch.png",1,8)
        boundary=ring(r,37,37.20,.025,WHITE)
        boundary.setY(9)
        for y in (0,18):
            for dy in (-1.22,1.22):
                s.box(r,(0,y+dy,.072),(3,.045,.015),WHITE)
            for x in (-1.28,1.28):
                s.box(r,(x,y,.072),(.04,2.5,.015),WHITE)
            for x in (-.114,0,.114):
                s.box(r,(x,y,.44),(.036,.036,.72),(.78,.60,.32))
            s.box(r,(0,y,.81),(.28,.035,.035),GOLD)
        tier_band(r,39,40,.1,.8,NAVY)
        for tier in range(5):
            rad=41+tier*1.65
            z=.7+tier*.92
            tier_band(r,rad,rad+1.65,z,z+.12,(.14,.25,.31))
            tier_band(r,rad+1.65,rad+1.65,z+.12,z+.92,NAVY)
            for i in range(88):
                t=2*pi*(i+.5*(tier%2))/88
                x,y=(rad+.8)*cos(t),9+(rad+.8)*sin(t)
                kit=((.23,.40,.43),(.50,.29,.18),(.61,.56,.37),(.19,.29,.40),(.55,.30,.26))[(i*13+tier*7)%5]
                s.sphere(r,(x,y,z+.40),(.23,.23,.31),kit)
                s.sphere(r,(x,y,z+.79),(.14,.14,.16),((.57,.37,.25),(.73,.49,.33),(.39,.23,.15))[(i+tier)%3])
        tier_band(r,48.9,54,5.4,5.5,NAVY)
        tier_band(r,47.4,54,7.0,7.8,(.17,.24,.30))
        tier_band(r,47.4,47.4,6.65,7.0,GOLD)
        for i in range(32):
            t=2*pi*i/32
            x,y=48.3*cos(t),9+48.3*sin(t)
            s.box(r,(x,y,4.3),(.20,.20,5.6),(.31,.38,.42))
        for i in range(24):
            t=2*pi*i/24
            board=r.attachNewNode("boundary board")
            board.setPos(39.3*cos(t),9+39.3*sin(t),.55)
            board.setH(t*180/pi-90)
            s.box(board,(0,0,0),(7,.18,.82),(.045,.23,.19))
            text=TextNode("board")
            text.setText(("REAL CRICKET","RC  /  MATCH CENTRE","FIELD SERIES")[i%3])
            text.setAlign(TextNode.ACenter); text.setTextColor(*WHITE,1)
            n=board.attachNewNode(text); n.setPos(0,-.105,-.17); n.setScale(.45)
        for x in (-32,32):
            for y in (-20,38):
                s.box(r,(x,y,8),(.38,.38,16),(.29,.35,.40))
                s.box(r,(x,y,16),(4,.5,1.5),NAVY)
                for dx in (-1.4,-.7,0,.7,1.4):
                    for dz in (-.38,.38):
                        s.box(r,(x+dx,y-.28,16+dz),(.48,.06,.48),WHITE)
        self.ambient=AmbientLight("ambient")
        self.sun=DirectionalLight("sun")
        self.al=render.attachNewNode(self.ambient)
        self.sl=render.attachNewNode(self.sun)
        self.sl.setHpr(-35,-55,0)
        self.sl.setPos(0,9,30)
        self.sun.setShadowCaster(True,2048,2048)
        self.sun.getLens().setFilmSize(90,90)
        self.sun.getLens().setNearFar(1,110)
        render.setLight(self.al); render.setLight(self.sl)
        self.render=render
        self.night=False
        self.set_night(False)
        r.flattenStrong()
        self.venue=render.attachNewNode("venue signage")
        self.venue.setPos(0,50,4.4)
        s.box(self.venue,(0,0,0),(12,.35,1.7),NAVY)
        self.venue_text=TextNode("venue name")
        self.venue_text.setText("REAL CRICKET STADIUM")
        self.venue_text.setAlign(TextNode.ACenter); self.venue_text.setTextColor(*WHITE,1)
        sign=self.venue.attachNewNode(self.venue_text)
        sign.setPos(0,-.19,-.33); sign.setScale(.72)

    def set_night(self,night):
        self.night=night
        self.ambient.setColor(Vec4(*((.36,.42,.60,1) if night else (.55,.60,.64,1))))
        self.sun.setColor(Vec4(*((.65,.71,.85,1) if night else (.78,.73,.62,1))))
        self.render.setShaderAuto()
