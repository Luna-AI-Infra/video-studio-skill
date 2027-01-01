"""单次运行，所有角色共用一份本地参考音频。"""
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"


def chunks(text, limit=150):
    """保留原文，合并软换行，优先在完整句末分段。"""
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        line = " ".join(s.strip() for s in paragraph.splitlines()).strip()
        while len(line) > limit:
            head = line[:limit]
            cut = 0
            for pattern in (r'[。！？!?…]+[”」』’"]*|[.](?=\s)', r"[，；：,;:]\s*|\s+"):
                matches = list(re.finditer(pattern, head))
                if matches and matches[-1].end() >= limit // 3:
                    cut = matches[-1].end()
                    break
            cut = cut or limit
            yield line[:cut].strip()
            line = line[cut:].strip()
        if line:
            yield line


def main():
    parser = argparse.ArgumentParser(description="用 Qwen3-TTS 将中文口播转成一个 WAV，完成后退出。")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("text", nargs="?", help="直接输入要读的台词")
    source.add_argument("-f", "--file", type=Path, help="UTF-8 纯文本稿件")
    parser.add_argument("-o", "--output", type=Path, default=Path("voice.wav"))
    parser.add_argument("--ref", type=Path, default=ROOT / "voices/whale.wav", help="共用的参考 WAV")
    parser.add_argument("--model", help="本地 Qwen3-TTS Base 模型目录或模型 ID")
    parser.add_argument("--timings", action="store_true", help="同时保存各段的文本和结束采样点至同名 .timing.json")
    args = parser.parse_args()
    try:
        text = args.file.read_text(encoding="utf-8-sig") if args.file else args.text
    except (OSError, UnicodeError) as exc:
        parser.error(f"无法读取稿件，请使用 UTF-8 文本。{exc}")
    if not text.strip():
        parser.error("台词为空。")
    if not args.ref.is_file():
        parser.error("缺少参考音频。请将有权使用的单人干声放在 voices/whale.wav，或传入 --ref 文件路径。")
    out = args.output
    if out.suffix.lower() != ".wav" or out.resolve() in {p.resolve() for p in (args.ref, args.file) if p}:
        parser.error("输出须为独立的 .wav 文件，不能覆盖原始素材。")
    try:
        import torch
        import numpy as np
        import soundfile as sf
        from qwen_tts import Qwen3TTSModel
    except ImportError as exc:
        parser.error(f"请先安装依赖，运行 python -m pip install -r requirements.txt。{exc}")

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.float32
    if device != "cpu":
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    local = ROOT / "models/base.local.txt"
    model = args.model or (local.read_text(encoding="utf-8-sig").strip() if local.is_file() else BASE)
    print(f"加载 Qwen3-TTS · {device}", flush=True)
    tts = Qwen3TTSModel.from_pretrained(model, device_map=device, dtype=dtype, attn_implementation="sdpa")
    prompt = tts.create_voice_clone_prompt(ref_audio=str(args.ref), x_vector_only_mode=True)
    parts = list(chunks(text))
    ends = []
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        wav = Path(tmp) / "speech.wav"
        with torch.inference_mode():
            for index, part in enumerate(parts, 1):
                print(f"配音 {index}/{len(parts)}", flush=True)
                audio, sr = tts.generate_voice_clone(text=part, language="Chinese", voice_clone_prompt=prompt)
                samples = np.asarray(audio[0], dtype=np.float32).reshape(-1)
                if not samples.size or not np.isfinite(samples).all() or np.abs(samples).max() < 1e-5:
                    raise ValueError(f"第 {index} 段音频异常，请检查台词或参考音频。")
                if index == 1:
                    sf.write(wav, samples, sr, subtype="PCM_16")
                else:
                    with sf.SoundFile(wav, "r+") as track:
                        if track.samplerate != sr:
                            raise ValueError("段落采样率不一致。")
                        track.seek(0, 2)
                        track.write(samples)
                ends.append(sf.info(wav).frames)
        duration = sf.info(wav).duration
        wav.replace(out)
    if args.timings:
        out.with_suffix(".timing.json").write_text(json.dumps(
            {"rate": sr, "ends": ends, "text": parts}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{out} · {duration:.2f} 秒 · {sr} Hz")


if __name__ == "__main__":
    main()
