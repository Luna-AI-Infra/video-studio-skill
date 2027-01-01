"""Drive interchangeable tutorial avatars with one WAV. No inference at playback."""
import argparse
import math
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf
from PIL import Image
from whale_rig.controller import LABELS, plan
from whale_rig.puppet import mouth_at
from whale_rig.layered import CAST, load_character


def timeline(audio, rate, cues):
    # Original tutorial envelope, at 50 Hz. Ignore isolated changes over 20 ms.
    step = round(rate / 50)
    rms = [float(np.sqrt(np.mean(audio[i:i+step]**2))) for i in range(0, len(audio), step)]
    reference = max(.025, float(np.percentile(rms, 85)))
    env = [0 if v < max(.008, reference*.12) else 1 if v < reference*.65 else 2 for v in rms]
    for i in range(1, len(env)-1):
        if env[i-1] == env[i+1] and rms[i] > .008:
            env[i] = env[i-1]
    duration = len(audio)/rate
    events = [(0., 'neutral', 'idle')]
    if cues:
        for line in cues.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():
                continue
            start, text = line.strip().split(maxsplit=1)
            t = float(start)
            if not events[-1][0] <= t < duration:
                raise ValueError(f"时间应递增且在音频范围内。{line}")
            if text in LABELS:
                text = f'[{text}] …'
            items = plan(text)
            if not items:
                raise ValueError(f"请填写表情或台词。{line}")
            events.append((t, items[0]['emotion'], items[0]['action']))
    return dict(duration=duration, envelopeHz=rate/step, envelope=env, events=events)


def lineup(character, cast, duration):
    events = [(0., CAST[character])]
    if cast:
        for line in cast.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            start, name = line.split()
            t = float(start)
            if not events[-1][0] <= t < duration or name.lower() not in CAST:
                raise ValueError(f"请检查换角秒数和角色名。{line}")
            if t == events[-1][0]:
                events.pop()
            events.append((t, CAST[name.lower()]))
    return events


def main():
    parser = argparse.ArgumentParser(description="用同一份配音驱动五位角色。MP4 为浅色背景，WebM 为透明背景。")
    parser.add_argument("audio", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("whale.mp4"))
    parser.add_argument("--cues", type=Path, help="UTF-8 文件，每行写起始秒数、空格和表情或台词")
    parser.add_argument("--character", type=str.lower, choices=CAST, default="whale", help="默认使用大肥鱼（DeepSeek）")
    parser.add_argument("--cast", type=Path, help="可选，每行写起始秒数、空格和角色名")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        parser.error("请先安装 FFmpeg 并加入 PATH。")
    out = args.output
    if out.suffix.lower() not in ('.webm', '.mp4') or out.resolve() in {
        p.resolve() for p in (args.audio, args.cues, args.cast) if p
    }:
        parser.error("请指定独立的 .mp4 或 .webm 输出文件。")
    samples, rate = sf.read(args.audio, always_2d=True)
    if len(samples) == 0 or rate < 50:
        parser.error("音频为空或采样率过低。")
    data = timeline(samples.mean(axis=1), rate, args.cues)
    try:
        changes = lineup(args.character, args.cast, data["duration"])
        rigs = {name: load_character(name) for name in dict.fromkeys(name for _,name in changes)}
    except (ValueError, OSError) as exc:
        parser.error(f"无法载入换角表或角色包，请检查本地素材。{exc}")
    fps = 24
    alpha = out.suffix.lower() == ".webm"
    codec = (["-c:v","libvpx-vp9","-pix_fmt","yuva420p","-auto-alt-ref","0","-cpu-used","5",
              "-row-mt","1","-crf","25","-b:v","0","-c:a","libopus"] if alpha else
             ["-c:v","libx264","-pix_fmt","yuv420p","-crf","16","-movflags","+faststart","-c:a","aac"])
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        video = Path(tmp)/out.name
        cmd = ["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgba","-s","640x640",
               "-r",str(fps),"-i","pipe:0","-i",str(args.audio),"-map","0:v","-map","1:a:0",
               *codec,"-threads","4","-b:a","160k","-shortest",str(video)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            events = iter(data["events"])
            next_event = next(events)
            switches = iter(changes)
            switch = next(switches)
            bg = Image.new("RGBA",(640,640),"#eaf3fa")
            for i in range(math.ceil(data["duration"]*fps)):
                t = i/fps
                while switch and t >= switch[0]:
                    rig = rigs[switch[1]]
                    switch = next(switches, None)
                while next_event and t >= next_event[0]:
                    _, emotion, action = next_event
                    next_event = next(events, None)
                frame = rig.render(t, emotion, mouth_at(t, data), action)
                if not alpha:
                    frame = Image.alpha_composite(bg, frame)
                proc.stdin.write(frame.tobytes())
        if proc.returncode:
            raise RuntimeError("FFmpeg 编码失败。")
        video.replace(out)
    print(f"{out} · {data['duration']:.2f} 秒 · {fps} fps")


if __name__ == "__main__":
    main()
