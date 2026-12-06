"""Rebuild original editorial illustrations (optional Pillow)."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
palettes=[('#172d35','#b99a73','#183d40'),('#352d28','#be855f','#382a2d'),('#5b6155','#bdb79a','#334c45'),('#43534f','#b3ad93','#1a3534'),('#8c4938','#d9a674','#733d31'),('#6d7872','#d6c9a2','#425a50'),('#875e42','#d7bc86','#705340'),('#6b615a','#cca681','#504942')]
def rgb(h): return bytes.fromhex(h[1:])
for i,(top,light,shadow) in enumerate(palettes):
    rng=random.Random(909+i); w,h=700,420
    im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im)
    for y in range(h):
        t=y/h;d.line((0,y,w,y),fill=tuple(int(a*(1-t)+b*t) for a,b in zip(rgb(top),rgb(light))))
    if i in (0,2,4):
        for _ in range(300):
            x,y=rng.randrange(w),rng.randrange(240);d.point((x,y),fill='#e0d8be')
        if i==2:d.ellipse((300,55,376,230),fill='#313d3a')
        else:
            d.ellipse((350,25,525,200),fill=light)
            for j in range(9):d.arc((285,75+j*1.6,596,154+j*1.6),0,179,fill=shadow,width=2)
    for layer in range(3):
        ybase=216+layer*53
        pts=[(x,ybase+35*math.sin(x/82+layer+i)+rng.randint(-9,9)) for x in range(-5,w+15,9)]
        color=tuple(int(a*(1-layer*.17)) for a in rgb(shadow))
        d.polygon([(0,h)]+pts+[(w,h)],fill=color)
    if i in (1,5,7):
        for x in range(-10,w,41):
            y=rng.randint(145,260);d.rectangle((x,y,x+36,325),fill=shadow)
            for yy in range(y+8,295,18):d.rectangle((x+8,yy,x+15,yy+5),fill=light)
        if i==1:
            d.polygon([(0,376),(700,279),(700,295),(0,410)],fill='#baa08a')
            for x in range(0,w,40):d.rectangle((x,355-x*.13,x+34,371-x*.13),fill='#172b30')
    if i==3:
        for j in range(120):
            x=rng.randint(0,w);y=rng.randint(235,390);a=rng.randint(18,105)
            d.polygon([(x-12,y),(x,y-a),(x+12,y)],fill=shadow)
    pixels=im.load()
    for y in range(h):
        for x in range(w):
            n=rng.randint(-9,9);pixels[x,y]=tuple(max(0,min(255,c+n)) for c in pixels[x,y])
    im.save(f'assets/scene{i}.jpg',quality=84)
