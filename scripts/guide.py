"""Local, agent-independent choices and resumable approvals for a single film."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from studio import validate, require

ROOT = Path(__file__).resolve().parents[1]
PREFS = Path(os.environ.get("VIDEO_STUDIO_PREFS", ROOT/"local"/"preferences.json"))
STATE = ".video-studio.json"
MODES = {"A":"auto","B":"together","C":"pro"}
THEMES = {"T1":"macos","T2":"paper"}
HOSTS = {"V1":"whale","V2":"claude","V3":"qwen","V4":"gpt","V5":"gemini","V0":"none"}
VOICES = {"S1":"tts","S2":"file","S3":"silent"}
CHOICES = {"mode":MODES,"theme":THEMES,"host":HOSTS,"voice":VOICES}
STAGES = {
    "auto": [],
    "together": ["outline","script","visual","review"],
    "pro": ["direction","outline","script","visual","assets","review","final"],
}
HELP = {
    "direction":"先给两种切入角度，写入 direction.md，选定后确认。",
    "outline":"给两套不同节奏的大纲，把选定版本写入 outline.md 后确认。",
    "script":"展示 lines.txt 的完整台词，空行分镜，每镜最多 36 字，确认后锁定。",
    "visual":"展示关键镜头的演法，把选定分镜写入 plan.json，逐镜核对台词后确认。",
    "assets":"核对 assets.md 中的素材、来源、授权和缺口。",
    "preview":"准备好 plan.json 后运行 preview，生成预览，按所选方式准备声音。",
    "review":"查看预览图，有配音时一起试听。满意后确认，不满意就改计划或回退。",
    "final":"确认输出规格和素材无误后，允许正式渲染。",
    "render":"运行 render 生成成片，保留以前的版本。",
    "done":"成片已生成。要修改时使用 set 或 back。"
}
FILES = {"direction":"direction.md","outline":"outline.md","script":"lines.txt",
         "visual":"plan.json","assets":"assets.md"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
    Path(f.name).replace(path)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def signature(obj):
    return digest(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode())


def file_id(path):
    require(path.is_file(),f"请先准备 {path.name}")
    with path.open("rb") as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1<<20),b""):
            h.update(chunk)
        return h.hexdigest()


def inventory():
    packs={}
    for code,key in HOSTS.items():
        if key=="none":
            packs[key]=True
            continue
        directory=ROOT/"characters"/(key+"_tutorial")
        checks=["character.json"]
        if key=="whale":
            checks += [p+".png" for p in ("head","front-hair","back-hair","ahoge","headwear-restored",
                "torso","arm-left","arm-right","tail-restored","skirt","neck","legs","shoes",
                "neutral-mouth","small-mouth","mouth-open-mouth","curious-mouth","sad-mouth","angry-mouth","happy-eyes")]
        else:
            checks += [p+".png" for p in ("source","small","closed","curious","angry","sad")]
            checks += ["layers/"+p+".png" for p in ("head","front hair","back hair","headwear","face",
                "objects","handwear","topwear","bottomwear","tail","wings")]
        packs[key]=all((directory/p).is_file() for p in checks)
    return packs


def defaults():
    opts={"mode":"together","theme":"macos","host":"whale" if inventory()["whale"] else "none",
          "voice":"tts" if (ROOT/"voices/whale.wav").is_file() else "silent"}
    if PREFS.is_file():
        old=read(PREFS)
        for k,choices in CHOICES.items():
            if old.get(k) in choices.values():
                opts[k]=old[k]
    return opts


def menu():
    have=inventory()
    print("视频制作向导 · 直接说你的主题，也可以发编号组合")
    print("A 一键生成  |  B 交互共创（推荐）  |  C 逐步确认")
    print("T1 macOS 桌面（操作演示）  |  T2 纸质实验台（原理讲解）")
    for code,key in HOSTS.items():
        print(code,{"whale":"大肥鱼（DeepSeek）","none":"不出镜"}.get(key,key.upper() if key=="gpt" else key.title()),
              "可选" if have[key] else "缺少本地角色包")
    print("S1 共用参考音色", "已找到参考音频" if (ROOT/"voices/whale.wav").is_file() else "需 voices/whale.wav")
    print("S2 自带 voice.wav 和 voice.timing.json  |  S3 无声字幕")
    show=defaults()
    if show["host"]=="whale":
        show["host"]="deepseek"
    print("当前默认",json.dumps(show,ensure_ascii=False))
    print("只想试一试？选 A T1 V0 S3，使用 examples/bandwidth.json。")


def gallery(out):
    from PIL import Image,ImageDraw
    from studio_theme import Stage,center
    from whale_rig.layered import load_character
    require(not out.exists() and out.suffix.lower()==".png","请指定新的 PNG 文件")
    data=read(ROOT/"examples/bandwidth.json")
    page=Image.new("RGB",(1440,1250),"#edf2fb")
    d=ImageDraw.Draw(page)
    ink="#142340"
    center(d,720,68,"选一个画面风格",49,ink)
    for i,(code,theme) in enumerate(THEMES.items()):
        stage=Stage(dict(data,theme=theme),ROOT,None,None)
        x=54+i*682
        for j in range(3):
            thumb=stage.frame(j,j+.78,.78).resize((209,372),Image.Resampling.LANCZOS)
            page.paste(thumb,(x+j*220,131))
        center(d,x+323,555,code+("   macOS 桌面" if i==0 else "   纸质实验台"),40,ink)
    center(d,720,673,"选一位主持人",49,ink)
    for i,(key,ok) in enumerate(inventory().items()):
        if key=="none":
            continue
        x=176+i*272
        d.rounded_rectangle((x-126,750,x+126,1108),32,fill="white")
        if ok:
            try:
                avatar=load_character(key,384).render(.45,"neutral",1)
                avatar=avatar.crop(avatar.getbbox())
                avatar.thumbnail((237,273),Image.Resampling.LANCZOS)
                page.paste(avatar,(x-avatar.width//2,896-avatar.height//2),avatar)
            except (ValueError,KeyError,OSError):
                ok=False
        if not ok:
            center(d,x,893,"缺少角色包",29,"#798396")
        if key=="whale":
            center(d,x,1054,"V1  大肥鱼",31,ink,229)
            center(d,x,1088,"DeepSeek",23,"#485b83",229)
        else:
            center(d,x,1061,f"V{i+1}  "+("GPT" if key=="gpt" else key.title()),32,ink,230)
    center(d,720,1180,"V0   不出镜    ·    可直接用字幕和示意动画讲解",36,ink,1330)
    out.parent.mkdir(parents=True,exist_ok=True)
    page.save(out)
    print(out)


def choices(args, previous):
    opts=previous.copy()
    for name,table in CHOICES.items():
        value=getattr(args,name,None)
        if value is None and getattr(args,"interactive",False):
            current="deepseek" if name=="host" and opts[name]=="whale" else opts[name]
            value=input(f"{name}  {' / '.join(table)}  回车沿用 {current} > ").strip()
        if value:
            picked=table.get(value.upper(),value.lower())
            if name=="host" and picked in ("deepseek","大肥鱼","大肥鱼（deepseek）"):
                picked="whale"
            require(picked in table.values(),f"{name} 可用 {table}")
            opts[name]=picked
    require(inventory().get(opts["host"]),f"缺少 {opts['host']} 的本地角色包，可选 V0 不出镜")
    if opts["voice"]=="tts":
        require((ROOT/"voices/whale.wav").is_file(),"缺少 voices/whale.wav，可改用 S2 或 S3")
    return opts


def lines(root):
    import re
    path=root/"lines.txt"
    require(path.is_file(),"请先准备 lines.txt")
    return [" ".join(p.splitlines()) for p in re.split(r"\n\s*\n",path.read_text(encoding="utf-8-sig").strip())]


def plan(root):
    return validate(read(root/"plan.json"),root)


def fingerprint(root,step,st):
    if step=="script":
        raw=lines(root)
        require(raw and all(0<len(s)<=36 for s in raw),"请按每镜 1–36 字，空行分隔台词")
        return signature(raw)
    if step=="visual":
        s=plan(root)
        if "script" in st["confirmed"]:
            require([x["say"] for x in s["scenes"]]==lines(root),"分镜与确认稿不一致。请恢复原文，或 back 到 script")
        return signature(s)
    if step in FILES:
        path=root/FILES[step]
        require(path.is_file() and path.read_text(encoding="utf-8-sig").strip(),f"请先写好 {path.name}")
        return file_id(path)
    return st["proof"]["hash"]


def stamp(root,st,audio):
    data=plan(root)
    files=[root/s["src"] for s in data["scenes"] if s["type"]=="image"]
    if audio:
        files += [audio,audio.with_suffix(".timing.json")]
    return signature([data,st["options"],[file_id(p) for p in files]])


def rewind(st,stage):
    steps=STAGES[st["options"]["mode"]]
    if stage in steps:
        for k in steps[steps.index(stage):]:
            st["confirmed"].pop(k,None)
    if stage not in ("review","final"):
        st.pop("proof",None)
    st.pop("film",None)


def next_step(root,st):
    for step in STAGES[st["options"]["mode"]]:
        if step in ("review","final"):
            break
        if step not in st["confirmed"]:
            return step
        try:
            if st["confirmed"][step]["hash"]==fingerprint(root,step,st):
                continue
        except (OSError,ValueError):
            pass
        rewind(st,step)
        return step
    proof=st.get("proof")
    if proof:
        try:
            audio=root/proof["audio"] if proof["audio"] else None
            if (proof["hash"]!=stamp(root,st,audio) or
                    proof["png"]!=file_id(root/proof["image"])):
                proof=None
        except (OSError,ValueError):
            proof=None
    if not proof:
        st.pop("proof",None)
        for k in ("review","final"):
            st["confirmed"].pop(k,None)
        st.pop("film",None)
        return "preview"
    for step in ("review","final"):
        if step in STAGES[st["options"]["mode"]] and step not in st["confirmed"]:
            return step
    return "done" if st.get("film") and (root/st["film"]).is_file() else "render"


def allowed(root,args):
    """The ordinary renderer also respects a managed project's preview gate."""
    st=read(root/STATE)
    require(next_step(root,st)=="render","共创流程尚未到渲染步骤，请运行 guide.py status")
    proof=st["proof"]
    o=st["options"]
    audio=(root/proof["audio"]).resolve() if proof["audio"] else None
    host=(args.character or "none").lower()
    if host in ("deepseek","大肥鱼","v1"):
        host="whale"
    require(args.plan.resolve()==root/"plan.json" and args.theme==o["theme"] and
            host==o["host"] and
            (args.audio.resolve() if args.audio else None)==audio,
            "渲染设置和已确认的预览不同，请使用 guide.py render")


def invoke(tool,*args):
    subprocess.run([sys.executable,"-B",str(ROOT/"scripts"/tool),*map(str,args)],check=True)


def produce(root,st,preview):
    o=st["options"]
    data=plan(root)
    chosen=root/"plan.json"
    arguments=["--theme",o["theme"]]
    if o["host"]!="none":
        arguments.extend(["--character",o["host"]])
    audio=None
    if preview:
        if o["voice"]=="file":
            audio=root/"voice.wav"
        elif o["voice"]=="tts":
            words="\n\n".join(s["say"] for s in data["scenes"])+"\n"
            tag=digest((words+file_id(ROOT/"voices/whale.wav")).encode())[:16]
            script=root/f"spoken-{tag}.txt"
            audio=root/f"voice-{tag}.wav"
            if not (audio.exists() and audio.with_suffix(".timing.json").exists()):
                script.write_text(words,encoding="utf-8")
                invoke("tts.py","-f",script,"--timings","-o",audio)
        mode,ext="preview","png"
    else:
        mode,ext="render","mp4"
        if st["proof"]["audio"]:
            audio=root/st["proof"]["audio"]
    if audio:
        arguments.extend(["--audio",audio])
    out=next(root/f"{mode}-{i:03}.{ext}" for i in range(1,100000)
             if not (root/f"{mode}-{i:03}.{ext}").exists())
    invoke("studio.py",mode,chosen,*arguments,"-o",out)
    if preview:
        st["proof"]={"image":out.name,"audio":audio.name if audio else None,
                     "hash":stamp(root,st,audio),"png":file_id(out)}
    else:
        st["film"]=out.name


def run(a):
    if a.cmd=="menu":
        menu()
        if a.gallery:
            gallery(a.gallery)
        return
    root=a.project.resolve()
    state=root/STATE
    if a.cmd=="start":
        require(not state.exists(),"已有项目，请使用 status 或 set")
        if a.interactive:
            menu()
        opts=choices(a,defaults())
        st={"version":1,"topic":a.topic,"options":opts,"confirmed":{}}
    else:
        require(state.is_file(),"找不到项目，请先 start")
        st=read(state)
        current=next_step(root,st)
        if a.cmd=="set":
            opts=choices(a,st["options"])
            if opts!=st["options"]:
                if opts["mode"]!=st["options"]["mode"]:
                    st["confirmed"]={}
                st["options"]=opts
                rewind(st,"preview")
        elif a.cmd=="back":
            require(a.stage in STAGES[st["options"]["mode"]]+["preview"],"当前模式没有该步骤")
            rewind(st,a.stage)
        elif a.cmd=="confirm":
            require(current==a.stage and current in STAGES[st["options"]["mode"]],
                    f"不能跳步。当前步骤 {current}")
            st["confirmed"][current]={"hash":fingerprint(root,current,st),"choice":a.choice}
        elif a.cmd in ("preview","render"):
            require(current==a.cmd,f"请先完成 {current}。{HELP[current]}")
            produce(root,st,a.cmd=="preview")
    if getattr(a,"remember",False):
        save(PREFS,st["options"])
    step=next_step(root,st)
    if a.cmd!="status":
        save(state,st)
    print(json.dumps({"topic":st["topic"],**st["options"],"next":step,"hint":HELP[step],
                      "confirmed":{k:v["choice"] for k,v in st["confirmed"].items()},
                      "preview":st.get("proof",{}).get("image"),"audio":st.get("proof",{}).get("audio"),
                      "film":st.get("film")},ensure_ascii=False))


def main():
    ap=argparse.ArgumentParser(description="视频制作引导。先运行 menu 查看本机选项。")
    sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("menu").add_argument("--gallery",type=Path)
    for cmd in ("start","set","status","confirm","back","preview","render"):
        p=sub.add_parser(cmd)
        p.add_argument("project",type=Path)
        if cmd=="start":
            p.add_argument("--topic",default="")
            p.add_argument("--interactive",action="store_true")
        if cmd in ("start","set"):
            for key in CHOICES:
                p.add_argument("--"+key)
            p.add_argument("--remember",action="store_true")
        if cmd in ("confirm","back"):
            p.add_argument("stage")
        if cmd=="confirm":
            p.add_argument("--choice",required=True)
    try:
        run(ap.parse_args())
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError,ImportError) as err:
        ap.error(str(err))


if __name__=="__main__":
    main()
