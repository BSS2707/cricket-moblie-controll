"""Generate original short sound effects and a quiet crowd bed."""
import math
import random
import struct
import wave
from pathlib import Path


def generate(directory):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    rng=random.Random(17)
    specs={"hit":(.15,270),"bounce":(.10,125),"boundary":(.55,620),
           "six":(.80,780),"wicket":(.40,150),"start":(.42,440),
           "menu":(.08,520),"crowd":(4,0)}
    rate=22050
    for name,(duration,freq) in specs.items():
        out=bytearray()
        low=0.
        for i in range(int(duration*rate)):
            t=i/rate
            noise=rng.uniform(-1,1)
            low=.93*low+.07*noise
            if name=="crowd":
                v=low*.28
            else:
                env=math.exp(-5*t/duration)
                tone=math.sin(2*math.pi*(freq*t+freq*.35*t*t))
                v=env*(.28*tone+(.42 if name in ("hit","bounce","wicket") else .05)*noise)
            out.extend(struct.pack("<h",int(max(-1,min(1,v))*28000)))
        with wave.open(str(directory/(name+".wav")),"wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(out)
