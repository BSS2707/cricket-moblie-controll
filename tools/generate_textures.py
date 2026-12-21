"""Generate tileable original grass and pitch textures."""
from pathlib import Path
import random
from PIL import Image, ImageDraw, ImageFilter


def generate():
    root=Path("assets/textures")
    root.mkdir(parents=True,exist_ok=True)
    rng=random.Random(34)
    size=512
    grass=Image.new("L",(size,size))
    grass.putdata([rng.randrange(145,215) for _ in range(size*size)])
    draw=ImageDraw.Draw(grass)
    for _ in range(42000):
        x,y=rng.randrange(size),rng.randrange(size)
        length=rng.randrange(2,8)
        shade=rng.randrange(105,240)
        for dx in (-size,0,size) if x<5 or x>size-5 else (0,):
            for dy in (-size,0,size) if y<8 or y>size-8 else (0,):
                draw.line((x+dx,y+dy,x+dx+1,y+dy-length),fill=shade,width=1)
    grass.save(root/"grass.png")
    dirt=Image.new("L",(size,size))
    dirt.putdata([rng.randrange(150,225) for _ in range(size*size)])
    draw=ImageDraw.Draw(dirt)
    for _ in range(14000):
        x,y=rng.randrange(size),rng.randrange(size)
        c=rng.randrange(105,215)
        draw.ellipse((x,y,x+rng.randrange(1,4),y+rng.randrange(1,3)),fill=c)
    dirt.save(root/"pitch.png")


if __name__=="__main__": generate()
