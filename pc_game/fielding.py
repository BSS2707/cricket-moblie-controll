"""Fielders react to struck balls and can intercept them within reach."""
from math import sqrt, isfinite
from .physics import sub, dot

PRESETS={
    "Balanced":[(-8,4),(8,4),(-12,13),(12,13),(-20,23),(20,23),(0,25),(-29,8),(29,8)],
    "Attacking":[(-4,1),(4,1),(-6,6),(6,6),(-12,12),(12,12),(0,21),(-19,8),(19,8)],
    "Defensive":[(-15,7),(15,7),(-22,18),(22,18),(-29,22),(29,22),(0,33),(-32,0),(32,0)]}


class Field:
    def __init__(self):
        self.preset="Balanced"
        self.layout=None
        self.user_skill=60
        self.last_index=-1
        self.positions=[]
        self.reset()

    def reset(self):
        self.positions=[list(p) for p in (self.layout or PRESETS[self.preset])]
        self.age=0.
        self.last_position=(0,0)

    def set_preset(self,name):
        if name not in PRESETS: raise ValueError("Unknown field")
        self.preset=name; self.layout=None; self.reset()

    def set_positions(self,positions):
        if len(positions)!=8 or any(not isfinite(x) or not isfinite(y) or x*x+(y-9)**2>36**2 for x,y in positions):
            raise ValueError("Place all eight fielders inside the boundary.")
        if any((x-a)**2+(y-b)**2<1 for i,(x,y) in enumerate(positions) for a,b in positions[:i]):
            raise ValueError("Fielders must be at least one metre apart.")
        self.preset="Custom"; self.layout=[list(p) for p in positions]; self.reset()

    def step(self,ball,dt):
        self.age+=dt
        if self.age<.25: return None
        x,y,z=ball.pos
        for index,p in enumerate(self.positions):
            dx,dy=x-p[0],y-p[1]
            d=sqrt(dx*dx+dy*dy)
            if d>0:
                speed=4.5+self.user_skill/50 if index==0 else 5.6
                step=min(d,speed*dt)
                p[0]+=dx/d*step; p[1]+=dy/d*step
            d=sqrt((x-p[0])**2+(y-p[1])**2)
            reach=.65+self.user_skill/400 if index==0 else .82
            if d<reach and .05<z<2.25:
                self.last_position=tuple(p)
                self.last_index=index
                boundary=x*x+(y-9)**2>33**2
                if not ball.bounced and z>.35:
                    return ("caught","Boundary catch" if boundary else "Diving catch" if z<.85 else "Catch",0)
                # A second run is attempted on a deep shot. Compare the throw with the runner.
                distance=sqrt(x*x+y*y)
                completed=max(0,int((self.age-.15)/3.))
                wanted=3 if distance>26 else 2 if distance>15 else 1
                throw=sqrt(x*x+y*y)/23+.35
                if distance>20 and self.age>1.4 and completed<wanted and self.age+throw<(completed+1)*3.:
                    return ("runout","Direct hit" if distance>20 else "Run out",completed)
                runs=min(wanted,max(0,int((self.age+throw)/3.)))
                return ("fielded","Boundary save" if boundary else "Fielded",runs)
        return None
