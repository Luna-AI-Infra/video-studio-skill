"""Shared vertical stages and animated components. Coordinates use a 1080 x 1920 canvas."""
from functools import lru_cache
from pathlib import Path
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter


def smooth(x):
    t=min(1,max(0,x))
    return t*t*(3-2*t)


def pop(x):
    t=min(1,max(0,x))-1
    return 1+2.5*t**3+1.5*t**2


@lru_cache(None)
def font(size, paper=False):
    custom=os.getenv("STUDIO_FONT")
    win=Path(os.environ.get("WINDIR","/System/Library"))/"Fonts"
    paths=[custom,win/("simhei.ttf" if paper else "msyhbd.ttc"),win/"msyh.ttc",
           "/System/Library/Fonts/PingFang.ttc","/System/Library/Fonts/STHeiti Medium.ttc",
           "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
           "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
           "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]
    for p in paths:
        if p and Path(p).is_file():
            return ImageFont.truetype(str(p),size)
    raise ValueError("找不到中文字体。请将 STUDIO_FONT 指向本地中文字体文件")


def center(d,x,y,s,n,c,width=900,paper=False):
    f=font(n,paper)
    if f.getlength(s)>width:
        n=max(14,int(n*width/f.getlength(s)))
        f=font(n,paper)
    l,t,r,b=f.getbbox(s)
    d.text((round(x-(r+l)/2),round(y-(t+b)/2)),s,font=f,fill=c,
           stroke_width=1 if paper else 0,stroke_fill=c)


def rect(d,x,y,w,h,r,c,edge=None,th=2):
    d.rounded_rectangle((x,y,x+w,y+h),radius=r,fill=c,outline=edge,width=th)


def dot(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),fill=c)


def paste(dst,src,x,y):
    dst.paste(src,(round(x-src.width/2),round(y-src.height/2)),src if src.mode=="RGBA" else None)


def caption_lines(s):
    if len(s)<=15:
        return [s]
    split=min(range(max(1,len(s)-18),min(19,len(s))),
              key=lambda j: abs(j-len(s)/2)-(4 if s[j-1] in "。！？；，、" else 0)
              +(10 if s[j] in "。！？；，、" else 0))
    return [s[:split],s[split:]]


def background(paper):
    y,x=np.mgrid[0:1:480j,0:1:270j]
    if paper:
        noise=np.random.default_rng(8).normal(0,3,(480,270,1))
        a=np.array([245,237,214])+noise-14*y[...,None]
    else:
        a=np.array([199,232,255])-y[...,None]*[62,65,9]
        for h,c in [(.38,[105,148,246]),(.56,[99,86,205]),(.71,[219,153,218]),(.84,[255,182,142])]:
            r=y-h-.12*np.cos(4*x+h*6)
            mix=np.clip(40*r+.5,0,1)[...,None]
            a=a*(1-mix)+(np.array(c)+24*np.exp(-abs(r[...,None])*18))*mix
    page=Image.fromarray(np.uint8(np.clip(a,0,255))).resize((1080,1920),Image.Resampling.BICUBIC)
    d=ImageDraw.Draw(page,"RGBA")
    if paper:
        for i in range(0,1920,54):
            d.line((0,i,1080,i),fill=(81,113,108,33),width=2)
            if i<1080:
                d.line((i,0,i,1920),fill=(81,113,108,33),width=2)
        for i in range(21):
            x=40+50*i
            d.line((x,50,x,50+(30 if i%5==0 else 14)),fill="#82765c",width=3)
        rect(d,62,177,966,1249,9,"#c9bda5")
        rect(d,53,163,966,1249,9,"#fffcf4")
        for x in [100,807]:
            d.polygon([(x,135),(x+176,150),(x+164,207),(x-12,193)],fill=(220,179,90,155))
    else:
        d.rectangle((0,0,1080,83),fill=(255,255,255,145))
        for x,w in [(48,22),(79,12),(100,9)]:
            rect(d,x,30,w,24,5,"#1f375b")
        for i,s in enumerate(["演示","编辑","显示"]):
            center(d,189+i*112,42,s,28,"#273d63")
        center(d,961,42,"9:41",30,"#173661")
        rect(d,48,157,992,1278,44,(44,49,130,65))
        rect(d,44,141,992,1278,44,"#f8fbff","#ffffff",3)
        d.line((45,240,1034,240),fill="#dbe3f5",width=2)
        for i,col in enumerate(["#ff6259","#ffbc3e","#26c440"]):
            dot(d,96+i*41,190,13,col)
        rect(d,938,174,47,32,7,None,"#627193",3)
        d.line((954,175,954,204),fill="#627193",width=3)
    return page


@lru_cache(6)
def load_photo(path):
    with Image.open(path) as pic:
        im=ImageOps.exif_transpose(pic).convert("RGBA")
        im.thumbnail((1850,1510),Image.Resampling.LANCZOS)
        return im


class Stage:
    def __init__(self,data,root,rig,env):
        self.scenes=data["scenes"]
        self.root,self.rig,self.env=root,rig,env
        self.paper=p=data["theme"]=="paper"
        self.ink,self.muted,self.accent,self.second,self.tint=(
            ("#2c352e","#786d58","#b9462d","#167868","#f5e8c8") if p else
            ("#152a52","#536586","#265ce8","#087a79","#e4efff"))
        self.base=background(p)
        center(ImageDraw.Draw(self.base),540,225 if p else 189,data["title"],34,self.muted,620,p)

    def label(self,d,x,y,s,size=48,c=None,w=870):
        center(d,x,y,s,size,c or self.ink,w,self.paper)

    def tile(self,im,x,y,w,h,s,size,fill,fg,angle=0):
        p=self.paper
        layer=Image.new("RGBA",(w+40,h+44))
        d=ImageDraw.Draw(layer)
        rect(d,24,23,w,h,5 if p else 34,"#433b292b")
        rect(d,16,12,w,h,5 if p else 34,fill,"#fffdf8" if p else None,6)
        self.label(d,w/2+16,h/2+9,s,size,fg,w-36)
        if p and angle:
            layer=layer.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        paste(im,layer,x,y)

    def component(self,im,d,s,u):
        k=s["type"]
        a=s.get("items",[])
        acc,sec,ink,tint=self.accent,self.second,self.ink,self.tint
        lift=round(70*(1-pop(u*4)))
        if k=="cover":
            # A hinged reveal on paper and a radial gauge on the desktop.
            for i in range(43):
                theta=math.radians(150+i*240/42)
                r=305 if i%3==0 else 318
                c=acc if i<=42*smooth(u*1.6) else ("#e1d6bd" if self.paper else "#d3e2fa")
                d.line([(540+q*math.cos(theta),780+q*math.sin(theta)) for q in (r,344)],fill=c,width=8)
            self.tile(im,540,764+lift,790,225,a[0],114,acc,"white",-3)
            for i in range(3):
                y=977+i*34
                d.line([(497,y),(540,y+22),(583,y)],fill=sec if i<=int(u*8)%4 else tint,width=10)
        elif k=="compare":
            turn=s.get("switch",.56)
            focus=s.get("focus",int(u>=turn))
            delta=smooth((u-turn+.045)/.09) if "focus" not in s else float(focus)
            for i,word in enumerate(a):
                x=327+427*i
                hot=focus==i
                weight=delta if i else 1-delta
                h=round(320+64*weight)
                c=sec if i else acc
                self.tile(im,x,770+lift-round(30*weight),382,h,word,112,c if hot else tint,
                          "white" if hot else ink,4 if not i else -4)
                if "labels" in s:
                    self.label(d,x,474,s["labels"][i],46,c,360)
            x=327+427*delta
            # Drawn emphasis mark under the active item.
            d.line([(x-99,1010),(x+17,1001),(x+97,1006)],fill=sec if focus else acc,width=12)
            if self.paper:
                d.line([(x-73,1029),(x+84,1018)],fill=acc,width=4)
        elif k=="build":
            n=s["count"]
            join=smooth((u-.32)/.34)
            step=min(122,795/n)
            self.label(d,540,476,f"{n} × {a[0]}",63,acc)
            if join>.7:
                rect(d,103,731,874,200,12 if self.paper else 38,tint,sec,5)
            for i in range(n):
                x=540+(i-(n-1)/2)*step*(1.07-.18*join)
                y=612+math.sin(i*1.6)*35*(1-join)+218*join
                nudge=pop((u-i*.024)/.18)
                if nudge<=0:continue
                w=int(step*.78)
                rect(d,x-w/2,y-60+(1-nudge)*55,w,123,6 if self.paper else 17,
                     sec if join>.8 else acc)
                self.label(d,x,y+(1-nudge)*55,str(i+1),min(49,w-8),"white")
            if u>.57:
                self.label(d,540,1023+60*(1-pop((u-.57)/.23)),a[1],79,sec,820)
        elif k=="steps":
            for i,word in enumerate(a):
                f=pop((u-.65*i/len(a))/.23)
                if f<=0:continue
                y=766+(i-(len(a)-1)/2)*164
                last=i==len(a)-1
                self.tile(im,540+104*(1-f),y,820,134,word,72,acc if last else tint,
                          "white" if last else ink,(-1)**i*1.4)
        elif k=="chart":
            vals=s["values"]
            for i,(label,v) in enumerate(zip(a,vals)):
                y=739+(i-(len(a)-1)/2)*158
                self.label(d,279,y-21,label,40,ink,310)
                self.label(d,733,y-21,f"{v:g} {s['unit']}",42,acc,385)
                rect(d,133,y+22,812,40,15,tint)
                w=812*v/max(vals)*smooth((u-i*.08)/.43)
                if w>1:rect(d,133,y+22,w,40,14,acc if v==max(vals) else sec)
        elif k=="image":
            pic=load_photo(self.root/s["src"])
            f=smooth((u-.2)/.47) if "focus" in s else 0
            scale=min(882/pic.width,655/pic.height)*(1+.6*f)
            view=Image.new("RGB",(882,655),tint)
            layer=pic.resize((max(1,round(scale*pic.width)),max(1,round(scale*pic.height))),Image.Resampling.BICUBIC)
            offset=max(0,(layer.width-882)/2)*(1-s.get("focus",1))
            paste(view,layer,441+offset,327)
            paste(im,view,540,763)
        else:
            terminal=k=="terminal"
            if terminal:
                rect(d,102,450,876,630,22,"#152442")
                for i,c in enumerate(["#f76964","#ffc450","#3dc885"]):
                    dot(d,141+i*34,493,9,c)
            self.label(d,540,506,"终端示意" if terminal else "对话示意",32,
                       "#d2e2ff" if terminal else self.muted)
            for i,word in enumerate(a):
                f=pop((u-i*.66/len(a))/.21)
                if f<=0:continue
                y=604+i*130+42*(1-f)
                if terminal:
                    self.label(d,540,y,("> " if not i else "")+word,42,
                               "#74edd5" if not i else "white",792)
                else:
                    self.tile(im,480+120*(i%2),y,728,99,word,42,
                              acc if not i%2 else tint,"white" if not i%2 else ink)

    def frame(self,i,t,u):
        im=self.base.copy()
        d=ImageDraw.Draw(im)
        s=self.scenes[i]
        self.label(d,540,334,s["heading"],72,self.ink,868)
        self.component(im,d,s,u)
        n=len(self.scenes)
        x=358 if self.rig else 540
        self.label(d,x,1228,f"{i+1:02}    /    {n:02}",36,self.muted)
        rect(d,x-207,1294,414,14,6,self.tint)
        rect(d,x-207,1294,max(6,414*(i+u)/n),14,6,self.accent)
        if self.rig:
            from whale_rig.puppet import mouth_at
            mouth=mouth_at(t,self.env) if self.env else 0
            emo=s.get("emotion","neutral")
            actor=self.rig.render(t,emo,mouth,"celebrate" if emo=="happy" else "idle")
            paste(im,actor.resize((332,332),Image.Resampling.LANCZOS),805,1254)
        lines=caption_lines(s["say"])
        rect(d,55,1467,970,182,12 if self.paper else 43,self.ink)
        for j,line in enumerate(lines):
            self.label(d,540,1556+(j-(len(lines)-1)/2)*73,line,55,"white",910)
        if not self.paper:
            from studio_dock import draw_dock
            draw_dock(im,s["type"],u)
        return im

    def preview(self,ends):
        n=len(self.scenes)
        cols=min(5,n)
        dst=Image.new("RGB",(cols*270,math.ceil(n/cols)*480),"#edeef3")
        for i in range(n):
            t=ends[i]*.2+ends[i+1]*.8
            frame=self.frame(i,t,.8).resize((270,480),Image.Resampling.LANCZOS)
            dst.paste(frame,((i%cols)*270,(i//cols)*480))
        return dst
