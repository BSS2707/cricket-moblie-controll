"""Visualize the first bounce of a delivery using the same ball simulation."""
from dataclasses import replace
from .geometry import ring


def first_bounce(ball,dt=1/240):
    probe=replace(ball)
    if probe.bounced: return None
    for _ in range(int(3/dt)):
        probe.step(dt)
        if probe.bounced: return probe.pos
    return None


class PitchMarker:
    def __init__(self,game):
        self.root=game.render.attachNewNode("delivery pitch mark")
        ring(self.root,.24,.30,0,(1,.72,.20),64)
        ring(self.root,.06,.09,.002,(1,.86,.45),48)
        s=game.stadium.s
        s.box(self.root,(0,0,.003),(.11,.025,.008),(1,.80,.28))
        s.box(self.root,(0,0,.003),(.025,.11,.008),(1,.80,.28))
        self.root.setLightOff(1)
        self.root.hide()

    def show_delivery(self,ball,canonical):
        point=first_bounce(ball)
        if point is None:
            self.hide(); return
        x,y,_=canonical(point)
        surface=.080 if abs(x)<=1.55 and -3<=y<=21 else .025
        self.root.setPos(x,y,surface)
        self.root.show()

    def update(self,phase,ball):
        if phase!="approach" or ball is None or ball.bounced:
            self.hide()

    def hide(self):
        self.root.hide()
