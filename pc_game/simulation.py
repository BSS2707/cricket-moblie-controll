"""Deterministic fixed-step batting simulation."""
from dataclasses import dataclass
from .physics import delivery, swept_hit, rebound, stump_hit


@dataclass(frozen=True)
class Swing:
    speed: float
    direction: float
    loft: float
    shot: str
    assisted: bool = False


class Simulation:
    DT = 1/240

    def __init__(self, blade_at, event, field=None):
        self.field = field
        self.attempted = False
        self.blade_at = blade_at
        self.event = event
        self.ball = None
        self.phase = "idle"
        self.swing = None
        self.progress = 0.
        self.direction = 0.
        self.age = 0.
        self.struck = False
        self.protect_batter = False
        self.pending_mobile = None

    def deliver(self, speed=24., line=0., bounce=4.5, spin=0.):
        self.ball = delivery(speed,line,bounce,spin)
        self.phase = "approach"
        self.age = 0.
        self.struck = False
        self.attempted = False
        self.pending_mobile = None
        if self.field: self.field.reset()
        self.event("delivery", {"speed":speed*3.6})

    def start_swing(self, swing):
        if self.swing is not None or self.phase not in ("approach","struck","idle","dead"):
            return False
        self.swing = swing
        self.attempted = True
        self.progress = 0.
        self.direction = 0. if swing.assisted else swing.direction
        return True

    def queue_mobile_swing(self, swing):
        if self.phase != "approach" or self.swing or self.pending_mobile:
            return False
        from .mobile_timing import mobile_swing_delay
        delay=mobile_swing_delay(self.ball,self.blade_at,swing.speed,self.DT)
        if delay is None:
            return False
        self.pending_mobile=(round(delay/self.DT),swing)
        return True

    def step(self, dt=DT):
        if self.pending_mobile:
            remaining,motion=self.pending_mobile
            if remaining <= 0:
                self.pending_mobile=None
                self.start_swing(motion)
            else:
                self.pending_mobile=(remaining-1,motion)
        old_blade = self.blade_at(self.progress if self.swing else 0.,self.direction)
        if self.swing:
            self.progress += dt / max(.20,.37 - .07*self.swing.speed)
        new_blade = self.blade_at(min(1.,self.progress) if self.swing else 0.,self.direction)
        if self.phase in ("approach","struck"):
            old = self.ball.pos
            bounced = self.ball.bounced
            self.ball.step(dt)
            if self.ball.bounced and not bounced:
                self.event("bounce",{})
            if self.phase == "approach":
                # An idle bat remains physically present at the crease.
                radius=.15 if self.swing and self.swing.assisted else .105
                contact = swept_hit(old,self.ball.pos,old_blade,new_blade,radius)
                if contact:
                    _,fraction,_ = contact
                    motion = self.swing or Swing(.12,0,.06,"Defensive Shot")
                    sweet,power = rebound(self.ball,fraction,motion.speed,motion.direction,motion.loft)
                    grade = "edge" if sweet < .55 else "perfect" if sweet > .92 and motion.speed > .9 else "power" if motion.speed > 1.1 else "normal"
                    self.phase = "struck"
                    self.struck = True
                    self.age = 0.
                    self.event("hit",{"grade":grade,"power":power,"shot":motion.shot,"fraction":fraction})
                elif stump_hit(old,self.ball.pos):
                    self.finish("protected" if self.protect_batter else "wicket")
                elif self.ball.pos[1] < -1.6:
                    if (not self.protect_batter and self.attempted and abs(self.ball.spin)>5 and abs(self.ball.pos[0])<.7
                            and self.ball.pos[2]<1.5):
                        self.event("fielding",{"label":"Stumping"})
                        self.finish("stumped")
                    else:
                        self.finish("dot")
            else:
                x,y,z = self.ball.pos
                fielded=self.field.step(self.ball,dt) if self.field else None
                if fielded:
                    result,label,runs=fielded
                    if self.protect_batter and result in ("caught","runout"):
                        self.finish("protected")
                    else:
                        self.event("fielding",{"label":label})
                        self.finish(result,runs)
                elif x*x+(y-9)**2 >= 37**2:
                    self.finish("six" if not self.ball.bounced else "four")
                elif (self.ball.bounced and self.ball.vel[0]**2+self.ball.vel[1]**2 < 1) or self.age > 7:
                    self.finish("runs")
            self.age += dt
        if self.swing and self.progress >= 1:
            self.swing = None
            self.progress = 0.
            self.direction = 0.

    def finish(self, result, completed=0):
        self.pending_mobile=None
        self.phase = "dead"
        self.event("finish",{"result":result,"completed":completed,"position":self.ball.pos if self.ball else (0,0,0)})
