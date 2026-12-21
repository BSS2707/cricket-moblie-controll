"""Choose a contact time for a phone swing using the current ball flight."""
from copy import copy
from .physics import lerp, swept_hit


def mobile_swing_delay(ball, blade_at, speed, dt=1/240):
    if ball.pos[1] <= 0 or ball.vel[1] >= 0:
        return None
    duration=max(.20,.37-.07*speed)
    flight=copy(ball)
    path=[flight.pos]
    for _ in range(600):
        flight.step(dt)
        path.append(flight.pos)
        if flight.pos[1]<-.6:
            break
    else:
        return None
    crease_time=next((i*dt for i,p in enumerate(path) if p[1]<=0),None)
    if crease_time is None:
        return None
    # Sample the neutral bat path once. Shot direction still controls the rebound.
    poses=[blade_at(i/48,0.) for i in range(49)]
    def pose(progress):
        p=max(0.,min(48.,progress*48))
        i=min(47,int(p))
        return (lerp(poses[i][0],poses[i+1][0],p-i),
                lerp(poses[i][1],poses[i+1][1],p-i))
    best=None
    first=max(0,int((crease_time-.28)/dt))
    last=min(len(path)-2,int(crease_time/dt))
    for start in range(first,last+1,2):
        begin=max(start, next((i for i in range(start,len(path)) if path[i][1]<1.1),len(path)))
        end=min(len(path)-1,start+int(duration/dt)+1)
        for i in range(begin,end):
            a=pose((i-start)*dt/duration)
            b=pose((i+1-start)*dt/duration)
            hit=swept_hit(path[i],path[i+1],a,b,radius=.15)
            if hit:
                score=abs(hit[1]-.65)+.03*max(0.,crease_time-start*dt)
                if best is None or score<best[0]:
                    best=(score,start*dt)
                break
    return best[1] if best else None
