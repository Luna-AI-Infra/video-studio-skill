"""Programmatic Dock artwork for the desktop theme. No external icon files."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageColor

APPS=("cover","compare","build","image","steps","chart","terminal","chat")
COLORS=(("#51bdff","#1760dd"),("#9787fc","#5942e7"),("#29dcc5","#00958f"),
        ("#65cdfa","#3272dc"),("#ffd65f","#f09415"),("#71d972","#12a55f"),
        ("#49536b","#131a2e"),("#57ccff","#2271ec"))


@lru_cache(None)
def icon(key,size):
    top,bottom=COLORS[APPS.index(key)]
    icon=ImageOps.colorize(Image.linear_gradient("L"),top,bottom).convert("RGBA")
    mask=Image.new("L",icon.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,255,255),59,255)
    icon.putalpha(mask)
    d=ImageDraw.Draw(icon)
    white="#ffffff"
    if key=="cover":
        d.ellipse((37,37,219,219),outline=white,width=12)
        d.polygon([(104,74),(104,181),(184,128)],fill=white)
    elif key=="compare":
        d.rounded_rectangle((44,47,210,209),26,outline=white,width=12)
        d.rounded_rectangle((60,63,121,193),14,fill="#dae4ff")
        d.line((132,43,132,211),fill=white,width=10)
        d.polygon([(145,105),(145,150),(183,128)],fill=white)
    elif key=="build":
        for y,c in [(161,"#99efe3"),(119,"#d3fff6"),(77,white)]:
            d.polygon([(30,y),(128,y-45),(226,y),(128,y+52)],fill=c,outline="#07988b",width=4)
    elif key=="image":
        d.ellipse((145,55,193,103),fill="#ffe07e")
        d.polygon([(32,192),(103,93),(155,159),(179,129),(227,192)],fill=white)
    elif key=="steps":
        d.rounded_rectangle((52,30,204,225),21,fill=white)
        for i in range(3):
            y=78+i*51
            d.ellipse((76,y-8,92,y+8),fill=bottom)
            d.rounded_rectangle((106,y-6,176,y+6),6,fill="#556586")
    elif key=="chart":
        for x,y in [(43,143),(108,96),(173,48)]:
            d.rounded_rectangle((x,y,x+39,204),10,fill=white)
    elif key=="terminal":
        d.line([(52,69),(111,125),(52,180)],fill=white,width=18,joint="curve")
        d.line((131,177,202,177),fill=white,width=15)
    else:
        d.ellipse((28,43,227,193),fill=white)
        d.polygon([(70,148),(51,219),(120,177)],fill=white)
        for x in (82,128,174):
            d.ellipse((x-10,109,x+10,129),fill=bottom)
    return icon.resize((size,size),Image.Resampling.LANCZOS)


@lru_cache(1)
def glass():
    a=Image.new("RGBA",(930,200))
    ImageDraw.Draw(a).rounded_rectangle((16,34,914,182),52,fill="#23205238")
    a=a.filter(ImageFilter.GaussianBlur(12))
    d=ImageDraw.Draw(a)
    d.rounded_rectangle((14,25,916,175),50,fill="#fcfdff96",outline="#ffffffe5",width=3)
    d.line((685,43,685,156),fill="#65578045",width=2)
    return a


def draw_dock(page,key,progress):
    bg=glass()
    page.paste(bg,(75,1649),bg)
    for i,name in enumerate(APPS):
        active=name==key
        x=145+109*i+(31 if i>=6 else 0)
        dy=round(18*(1-min(1,progress/.16))**2) if active else 0
        p=icon(name,103 if active else 87)
        page.paste(p,(x-p.width//2,1744-p.height//2-(9 if active else 0)-dy),p)
        if active:
            ImageDraw.Draw(page).ellipse((x-6,1798,x+6,1810),fill="#242442")
