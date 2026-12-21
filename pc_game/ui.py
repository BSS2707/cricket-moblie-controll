"""Responsive on-screen game menus and scoreboard."""
from direct.gui.DirectGui import DirectFrame, DirectButton, DirectLabel
from panda3d.core import TextNode

BG=(.035,.065,.115,.96)
CARD=(.055,.11,.18,.94)
GREEN=(.10,.62,.36,1)
MUTED=(.66,.75,.82,1)
WHITE=(.95,.98,1,1)
GOLD=(1,.75,.32,1)


class Interface:
    def __init__(self, game):
        self.game=game
        self.root=None
        self.width=1.7778

    def clear(self):
        self.connection_status=None
        if self.root:
            self.root.destroy()
        self.width=self.game.getAspectRatio()
        self.root=DirectFrame(parent=self.game.aspect2d,frameColor=(0,0,0,0),
                              frameSize=(-self.width,self.width,-1,1))

    def panel(self,x,z,w,h,color=CARD):
        return DirectFrame(parent=self.root,pos=(x,0,z),frameSize=(0,w,-h,0),frameColor=color)

    def label(self,x,z,text,size=.045,color=WHITE,align=TextNode.ALeft):
        return DirectLabel(parent=self.root,pos=(x,0,z),text=text,text_scale=size,text_font=self.game.font,
            text_fg=color,text_align=align,frameColor=(0,0,0,0),pad=(0,0))

    def button(self,x,z,w,text,action):
        return DirectButton(parent=self.root,pos=(x+w/2,0,z),text=text,text_scale=.044,text_font=self.game.font,
            text_fg=WHITE,frameColor=(.07,.35,.23,1),rolloverSound=None,clickSound=None,
            frameSize=(-w/2,w/2,-.065,.065),command=lambda:(self.game.play_sound("menu"),action()),
            relief=1,pressEffect=True)

    def menu(self):
        self.clear()
        l=-self.width+.07
        self.panel(l,.92,min(2.38,2*self.width-.14),1.84,BG)
        self.label(l+.09,.76,"REAL CRICKET  /  3D",.049,GREEN)
        self.label(l+.09,.59,"Match Centre",.105)
        self.label(l+.09,.46,"Motion cricket championship",.042,MUTED)
        c=self.game.career_ui
        options=[("Start Game",self.game.toss),("Career Mode",lambda:c.slots()),
                 ("Continue Career",lambda:c.slots("continue")),("Quick Match",self.game.toss),
                 ("Practice Mode",lambda:self.game.start("practice")),
                 ("Tournament Mode",lambda:c.slots("tournament")),
                 ("Player Customization",lambda:c.slots("player")),
                 ("Team Management",lambda:c.slots("team")),
                 ("Statistics & Records",lambda:c.slots("records")),("Settings",self.settings),
                 ("Challenge Mode",lambda:self.game.start("challenge")),
                 ("Target Mode",lambda:self.game.start("target")),
                 ("Training Mode",lambda:self.game.start("training")),
                 ("Mobile Controller",self.connection),("Exit",self.game.userExit)]
        for i,(name,fn) in enumerate(options):
            col=i//8; row=i%8
            self.button(l+.09+col*1.10,.31-row*.15,1.02,name,fn)

    def dialog(self,title,subtitle,actions):
        self.clear()
        self.panel(-.78,.73,1.56,1.46,BG)
        self.label(-.68,.53,title,.077)
        self.label(-.68,.39,subtitle,.039,MUTED)
        for i,(label,fn) in enumerate(actions):
            self.button(-.63,.23-i*.145,1.26,label,fn)

    def connection(self):
        from .network import local_address
        self.game.overlay="connection"
        self.clear()
        self.panel(-.85,.87,1.70,1.74,BG)
        self.label(-.75,.68,"Mobile Controller",.077)
        self.label(-.75,.53,"Connect your phone to the same Wi-Fi.",.041,MUTED)
        server=self.game.server
        address=f"ws://{self.game.ip_override or local_address()}:{server.port}"
        self.label(-.75,-.48,address,.045,GOLD)
        self.connection_status=self.label(-.75,-.61,"Connected" if server.snapshot()[0] else "Waiting for controller",.043,GREEN)
        if server.error:
            self.label(-.75,.32,"Server unavailable: "+server.error[:38],.036,GOLD)
        else:
            try:
                texture=self.game.qr_texture(address)
                DirectFrame(parent=self.root,pos=(0,0,.32),frameSize=(-.40,.40,-.72,0),
                            frameColor=(1,1,1,1),image=texture,image_scale=(.39,1,.35),
                            image_pos=(0,0,-.36))
            except Exception:
                self.label(-.75,.25,"QR unavailable. Enter the address below on your phone.",.034,GOLD)
        self.button(-.55,-.76,1.1,"Back",self.menu)

    def update_connection(self):
        if self.connection_status and not self.connection_status.isEmpty():
            connected=self.game.server.snapshot()[0]
            self.connection_status["text"]="Connected" if connected else "Waiting for controller"

    def settings(self):
        self.game.overlay="settings"
        self.dialog("Settings",f"Pace {self.game.pace*3.6:.0f} km/h  |  {self.game.length}  |  {self.game.delivery_type}",[
            ("Daylight",lambda:self.game.set_night(False)),
            ("Floodlights",lambda:self.game.set_night(True)),
            ("Change bowling speed",self.game.cycle_pace),
            ("Beginner protection: "+("On" if self.game.beginner_assist else "Off"),self.game.toggle_beginner_assist),
            ("Change length",self.game.cycle_length),
            ("Change delivery",self.game.cycle_delivery),
            ("Celebration settings",lambda:self.game.career_ui.slots("preferences")),
            ("Back",self.game.menu)])

    def hud(self):
        self.clear()
        l=-self.width+.035
        r=self.width-.035
        self.panel(l,.96,1.32,.30,BG)
        self.label(l+.055,.855,"SCOREBOARD",.030,GREEN)
        self.score=self.label(l+.055,.755,"",.059)
        self.batter=self.label(l+.055,.68,"",.032,MUTED)
        self.panel(r-1.12,.96,1.12,.235,BG)
        self.status=self.label(r-1.065,.855,"",.033,GREEN)
        self.speed=self.label(r-1.065,.755,"",.045)
        self.button(-.17,.88,.34,"Pause",self.game.escape)
        self.panel(l,-.75,2*self.width-.07,.21,BG)
        self.message=self.label(l+.05,-.83,"",.044)
        self.shot=self.label(r-.05,-.83,"",.036,GOLD,TextNode.ARight)
        self.label(l+.05,-.92,"SPACE swing / bowl   |   1-6 shots / length   |   C camera   |   R replay   |   V commentary   |   ESC pause",.028,MUTED)

    def update_hud(self,score,status,speed,message,shot):
        if not hasattr(self,"score") or self.score.isEmpty():
            return
        self.score["text"]=score
        self.status["text"]=status
        self.speed["text"]=speed
        self.message["text"]=message[:75]
        self.shot["text"]=shot
        inn=self.game.innings[self.game.innings_index]
        c=self.game.career_ui.career if self.game.mode=="career" else None
        name=c.squad_name(inn.striker) if c and self.game.user_batting else f"Batsman {inn.striker+1}"
        self.batter["text"]=name

