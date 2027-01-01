"""Small, declarative film runner. No model-generated code is executed."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata

TYPES = {"cover":(1,1,14),"compare":(2,2,10),"build":(2,2,10),
         "steps":(2,4,14),"chart":(2,4,8),"terminal":(2,4,22),"chat":(2,4,22)}
EXTRA = {"build":{"count"},"chart":{"unit","values"},"compare":{"focus","labels","switch"},"image":{"src","focus"}}
EMOTIONS = {"neutral","curious","happy","sad","angry"}
THEMES = ("macos","paper")
FPS = 24


def require(test, message):
    if not test:
        raise ValueError(message)


def string(value, cap, loc):
    require(isinstance(value,str) and value.strip()==value and 0<len(value)<=cap and
            not any(unicodedata.category(c).startswith("C") for c in value),
            f"{loc} 需要 1–{cap} 字的单行文本，去掉首尾空格")


def validate(data, base):
    require(isinstance(data,dict) and set(data)=={"version","theme","title","scenes"},
            "顶层需使用 version, theme, title, scenes")
    require(type(data["version"]) is int and data["version"]==1,"version 必须为 1")
    require(data["theme"] in THEMES,"theme 必须为 macos 或 paper")
    string(data["title"],14,"title")
    scenes=data["scenes"]
    require(isinstance(scenes,list) and 1<=len(scenes)<=60,"scenes 需要 1–60 镜")
    for i,s in enumerate(scenes,1):
        loc=f"第 {i} 镜"
        require(isinstance(s,dict),loc+" 必须为对象")
        k=s.get("type")
        require(isinstance(k,str) and (k in TYPES or k=="image"),loc+" type 不支持")
        fields={"type","heading","say","emotion"}|EXTRA.get(k,set())
        if k!="image":
            fields.add("items")
            mn,mx,cap=TYPES[k]
            items=s.get("items")
            require(isinstance(items,list) and mn<=len(items)<=mx,f"{loc} items 应有 {mn}–{mx} 项")
            for j,item in enumerate(items):
                string(item,cap,f"{loc} items[{j}]")
        else:
            src=s.get("src")
            string(src,240,loc+" src")
            path=(base/src).resolve()
            require(not Path(src).is_absolute() and path.is_relative_to(base.resolve()) and
                    path.is_file() and path.suffix.lower() in (".png",".jpg",".jpeg"),
                    loc+" 需要项目内的 PNG/JPG")
            from PIL import Image
            with Image.open(path) as img:
                require(img.width*img.height<=32000000 and img.format in ("PNG","JPEG"),loc+" 图片格式或尺寸不支持")
                img.verify()
        unknown=set(s)-fields
        require(not unknown,loc+" 多余字段 "+str(sorted(unknown)))
        string(s.get("heading"),12,loc+" heading")
        string(s.get("say"),36,loc+" say")
        require(isinstance(s.get("emotion","neutral"),str) and s.get("emotion","neutral") in EMOTIONS,loc+" emotion 无效")
        if "focus" in s:
            require(type(s["focus"]) is int and 0<=s["focus"]<(2 if k=="compare" else 3),loc+" focus 越界")
        if k=="compare":
            if "switch" in s:
                require("focus" not in s and type(s["switch"]) in (int,float) and 0<s["switch"]<1,
                        loc+" switch 需在 0 和 1 之间，不能与 focus 同用")
            if "labels" in s:
                require(isinstance(s["labels"],list) and len(s["labels"])==2,loc+" labels 需要两项")
                for label in s["labels"]:
                    string(label,8,loc+" labels")
        if k=="build":
            require(type(s.get("count")) is int and 2<=s["count"]<=12,loc+" count 应为整数 2–12")
        if k=="chart":
            string(s.get("unit"),8,loc+" unit")
            values=s.get("values")
            require(isinstance(values,list) and len(values)==len(items) and
                    all(type(v) in (int,float) and 0<=v<=1e12 for v in values) and max(values)>0,
                    loc+" values 须为对应数量的非负数，至少一个正数")
    return data


def clock(lines, audio):
    if not audio:
        ends=[0.]
        for line in lines:
            ends.append(ends[-1]+max(2.,len(line)/4.4))
        return ends,None
    import soundfile as sf
    from avatar import timeline
    a,r=sf.read(audio,always_2d=True)
    meta=json.loads(audio.with_suffix(".timing.json").read_text(encoding="utf-8-sig"))
    require(isinstance(meta,dict) and meta.get("text")==lines and meta.get("rate")==r,
            "音频时间表与台词或采样率不符，请重新运行配音并加 --timings")
    e=meta.get("ends")
    require(isinstance(e,list) and len(e)==len(lines) and all(type(n) is int for n in e)
            and e[-1]==len(a) and all(b-a0>=r/FPS for a0,b in zip([0]+e,e)),
            "时间表的段数或采样位置有误")
    return [0.]+[n/r for n in e],timeline(a.mean(axis=1),r,None)


def main():
    ap=argparse.ArgumentParser(description="按分镜 v1 制作双主题竖屏视频")
    ap.add_argument("mode",choices=["check","script","preview","render"])
    ap.add_argument("plan",type=Path)
    ap.add_argument("--theme",choices=THEMES)
    ap.add_argument("--character",type=str.lower)
    ap.add_argument("--audio",type=Path,help="使用带同名 .timing.json 的 WAV")
    ap.add_argument("-o","--output",type=Path)
    args=ap.parse_args()
    try:
        root=args.plan.resolve().parent
        if args.mode=="render" and (root/".video-studio.json").is_file():
            from guide import allowed
            allowed(root,args)
        data=validate(json.loads(args.plan.read_text(encoding="utf-8-sig")),root)
        if args.theme:
            data["theme"]=args.theme
        lines=[s["say"] for s in data["scenes"]]
        ends,env=clock(lines,args.audio)
        if args.mode=="check":
            print(f"OK · {data['theme']} · {len(lines)} 镜")
            return
        out=args.output
        ext={"script":".txt","preview":".png","render":".mp4"}[args.mode]
        require(out and out.suffix.lower()==ext,"请用 -o 指定 "+ext+" 文件")
        require(not out.exists(),"输出已存在，请另选文件名")
        out.parent.mkdir(parents=True,exist_ok=True)
        if args.mode=="script":
            out.write_text("\n\n".join(lines)+"\n",encoding="utf-8")
            return
        from studio_theme import Stage
        rig=None
        if args.character:
            from whale_rig.layered import CAST,load_character
            require(args.character in CAST,"角色无效。可选 "+", ".join(CAST))
            rig=load_character(args.character,384)
        stage=Stage(data,root,rig,env)
        if args.mode=="preview":
            stage.preview(ends).save(out)
            print(out)
            return
        require(shutil.which("ffmpeg"),"请安装 FFmpeg")
        with tempfile.TemporaryDirectory(dir=out.parent) as temp:
            path=Path(temp)/"film.mp4"
            cmd=["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920",
                 "-r",str(FPS),"-i","-"]
            if args.audio:
                cmd+=["-i",str(args.audio),"-map","0:v","-map","1:a:0","-c:a","aac","-b:a","160k"]
            cmd+=["-c:v","libx264","-pix_fmt","yuv420p","-crf","16","-preset","veryfast",
                  "-threads","4","-movflags","+faststart",str(path)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
                i=0
                for n in range(math.ceil(ends[-1]*FPS)):
                    t=n/FPS
                    while i+1<len(lines) and t>=ends[i+1]:
                        i+=1
                    frame=stage.frame(i,t,(t-ends[i])/(ends[i+1]-ends[i]))
                    proc.stdin.write(frame.tobytes())
                proc.stdin.close()
                require(proc.wait()==0,"FFmpeg 输出失败")
            path.replace(out)
        print(f"{out} · {ends[-1]:.2f}s")
    except (ValueError,OSError,RuntimeError,ImportError) as exc:
        ap.error(str(exc))


if __name__=="__main__":
    main()
