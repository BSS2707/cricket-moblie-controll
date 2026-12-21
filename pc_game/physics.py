"""Fixed-step ball flight and moving blade collision. Units are metres and seconds."""
from dataclasses import dataclass
from math import sqrt


def add(a, b):
    return tuple(x+y for x,y in zip(a,b))


def sub(a, b):
    return tuple(x-y for x,y in zip(a,b))


def mul(a, k):
    return tuple(x*k for x in a)


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def lerp(a, b, t):
    return add(a,mul(sub(b,a),t))


def closest(p, a, b):
    d = sub(b,a)
    t = max(0., min(1., dot(sub(p,a),d)/max(dot(d,d),1e-12)))
    delta = sub(p,lerp(a,b,t))
    return sqrt(dot(delta,delta)), t


@dataclass
class Ball:
    pos: tuple
    vel: tuple
    spin: float = 0.
    radius: float = .036
    bounced: bool = False

    def step(self, dt):
        x,y,z = self.pos
        vx,vy,vz = self.vel
        if self.bounced and z<.12:
            vx*=max(0.,1-1.2*dt); vy*=max(0.,1-1.2*dt)
        vx += self.spin * .08 * dt
        vz -= 9.81*dt
        x,y,z = x+vx*dt, y+vy*dt, z+vz*dt
        if z < self.radius and vz < 0:
            z = self.radius
            vz = -vz*(.58 if not self.bounced else .42)
            vx *= .88
            vy *= .88
            self.bounced = True
        self.pos, self.vel = (x,y,z),(vx,vy,vz)


def delivery(speed=24., line=0., bounce_y=4.5, spin=0.):
    """Solve the initial vertical velocity for a chosen pitching point."""
    start_z = 2.0
    t = (18.-bounce_y)/speed
    vz = (.036-start_z+4.905*t*t)/t
    return Ball((line,18.,start_z),(0.,-speed,vz),spin)


def swept_hit(p0, p1, blade0, blade1, radius=.105):
    """Sample a swept capsule over a short physics step, returning contact fraction."""
    for i in range(9):
        t = i/8
        p = lerp(p0,p1,t)
        a = lerp(blade0[0],blade1[0],t)
        b = lerp(blade0[1],blade1[1],t)
        distance, fraction = closest(p,a,b)
        if distance <= radius:
            return t, fraction, distance
    return None


def rebound(ball, fraction, speed, direction, loft):
    sweet = max(.25, 1.-abs(fraction-.65)*1.3)
    incoming=sqrt(dot(ball.vel,ball.vel))
    power = max(5., min(42., (9.+speed*16.+incoming*.15)*sweet))
    ball.vel = (direction*power*.65, power*.88, power*loft)
    ball.spin = direction*2
    ball.bounced = False
    return sweet, power


def stump_hit(p0, p1):
    if p0[1] < 0 or p1[1] > 0 or p0[1] == p1[1]:
        return False
    p = lerp(p0,p1,p0[1]/(p0[1]-p1[1]))
    return abs(p[0]) <= .17 and .05 <= p[2] <= .85
