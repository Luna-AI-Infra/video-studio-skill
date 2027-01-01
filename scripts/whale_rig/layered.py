"""See-through skinning for registered chibi packs. CPU playback, no model required."""
import json
from functools import lru_cache
from math import sin

import numpy as np
from PIL import Image, ImageFilter

from .puppet import ROOT, Puppet

CAST = {"whale": "whale", "deepseek": "whale", "大肥鱼": "whale", "v1": "whale",
        "claude": "claude", "c1": "claude", "qwen": "qwen", "q1": "qwen",
        "gpt": "gpt", "g1": "gpt", "gemini": "gemini", "m1": "gemini"}


def load_character(name, size=640):
    key = CAST[name.lower()]
    directory = ROOT / (key + "_tutorial")
    cfg = json.loads((directory / "character.json").read_text(encoding="utf-8"))
    if key == "whale":
        if (cfg.get("id"), cfg.get("mouthRevision")) != (
                "whale-paper-puppet-long-skirt-r2", "r3-fixed-support-exclusive-state"):
            raise ValueError("需要教程长裙版大肥鱼和 R3 嘴型修复。")
        return Puppet(size)
    if cfg.get("rig") != "layered-chibi-v1" or cfg.get("id") != key:
        raise ValueError(f"请检查 {directory} 的角色 ID 和分层版本。")
    return LayeredPuppet(directory, cfg, size)


def smooth(a, b, v):
    z = np.clip((v-a)/(b-a), 0, 1)
    return z*z*(3-2*z)


class LayeredPuppet:
    """A joint palette drives the source texture via See-through's registered mattes.

    Each grid vertex is shared by its neighbours, including at the shoulders and
    jaw. The face uses independent, exclusive eye and lip plates before skinning.
    """

    def __init__(self, directory, cfg, size):
        self.size = size
        self.cfg = cfg
        self.directory = directory
        self.art = Image.open(directory/"source.png").convert("RGBA")
        w, h = self.art.size
        self.side = max(w, h)
        self.pad = ((self.side-w)//2, (self.side-h)//2)
        self.origin = tuple(cfg["faceOrigin"])
        self.plates = {}
        for name in ("closed", "small", "curious", "angry", "sad"):
            with Image.open(directory/f"{name}.png") as im:
                self.plates[name] = im.convert("RGB").resize((400, 240), Image.Resampling.LANCZOS)
        x, y = self.origin
        self.base = self.art.crop((x, y, x+400, y+240)).convert("RGB")
        # Match the whole eyelash, including tips. The lip support stays clear
        # of the chin edge. Exactly one plate supplies each interior pixel.
        yy, xx = np.mgrid[:240, :400]
        low = 140 + 36*smooth(44, 87, abs(xx-200))
        eyes = np.minimum.reduce([xx/11, (399-xx)/11, yy/5, (low-yy)/9])
        lips = np.minimum.reduce([(xx-142)/10, (258-xx)/10, (yy-139)/8, (221-yy)/7])
        self.eyes, self.lips = (Image.fromarray((255*smooth(0, 1, s)).astype("uint8"))
                                 for s in (eyes, lips))
        self._texture = lru_cache(maxsize=12)(self._assemble)
        self._bind()

    def _assemble(self, gaze, lip):
        face = self.base.copy()
        if gaze in self.plates:
            face.paste(self.plates[gaze], mask=self.eyes)
        if lip in self.plates:
            face.paste(self.plates[lip], mask=self.lips)
        # Maintain the original outline and alpha, including translucent hair tips.
        square = Image.new("RGBA", (self.side, self.side))
        square.paste(self.art, self.pad)
        square.paste(face, tuple(a+b for a,b in zip(self.origin, self.pad)))
        return square.convert("RGBa").resize((self.size, self.size), Image.Resampling.LANCZOS)

    def _bind(self):
        # Work in the original square-pad coordinate system used by LayerDiff.
        n = 40
        size = self.size
        axis = np.round(np.linspace(0, size, n+1)).astype(int)
        y, x = np.meshgrid(axis/size, axis/size, indexing="ij")
        self.rects = [(int(a), int(b), int(c), int(d)) for b,d in zip(axis,axis[1:])
                      for a,c in zip(axis,axis[1:])]
        self.rest = np.stack([x, y], axis=-1)
        self.bones = []

        def region(*tags):
            fields = []
            for tag in tags:
                with Image.open(self.directory/"layers"/(tag+".png")) as src:
                    matte = src.getchannel("A")
                    field = np.asarray(matte.filter(ImageFilter.GaussianBlur(matte.width*.021)))
                    fields.append(field[np.rint(y*(matte.height-1)).astype(int),
                                        np.rint(x*(matte.width-1)).astype(int)]/255.)
            return np.maximum.reduce(fields)

        def bone(weight, px, py):
            # Tangent to a small rigid rotation at each joint.
            self.bones.append(weight[...,None]*np.stack([py-y,x-px],axis=-1))

        neck = self.cfg["neck"]
        hair = region("back hair")
        face = region("head", "front hair", "headwear", "face")
        props = region("objects", "handwear")
        outfit = region("topwear", "bottomwear")
        side = smooth(.04,.16,abs(x-.50))
        head = np.maximum(face, 1-smooth(neck-.06,neck+.06,y))
        head *= 1-.92*side*props
        torso = 1-smooth(.40,.91,y)
        tips = smooth(.31,.68,y)*side*(1-outfit)*(1-props)
        arms = np.maximum(props, outfit*side*.18)*(1-face)
        bone(torso, .50, .68)
        bone(head, .50, neck)
        bone(hair*tips, .50, .33)
        bone(arms*(x<.5), .42, neck+.055)
        bone(arms*(x>.5), .58, neck+.055)
        bone(region("tail", "wings")*side, .50, .56)
        bone(outfit*smooth(.54,.91,y), .5, .55)
        self.lift = (torso*.7 + .3*head)[...,None]
        self.bones = np.stack(self.bones)

    def render(self, t, emotion="neutral", mouth=0, action="idle", blink=None):
        if blink is None:
            blink = any(0 <= (t % 12.6)-at < .125 for at in (.85, 4.42, 7.15, 7.43, 11.1))
        gaze = "closed" if blink or emotion == "happy" else emotion
        shut = emotion if emotion in ("sad", "angry") else "closed"
        lip = shut if mouth == 0 else "curious" if emotion == "curious" and mouth == 1 else (
            "small" if mouth == 1 else "open")
        pose = self.cfg["motion"]
        tilt = {"happy":.032, "curious":-.063, "angry":-.018, "sad":.048}.get(emotion, 0.)
        breath = sin(2.38*t)
        wave = action in ("celebrate", "wave")
        cycles = (.012*sin(1.85*t),
                  tilt + .022*sin(1.85*t-.46) + (.018*sin(5*t) if action == "nod" else 0.),
                  .027*sin(1.85*t-1.23),
                  pose[0]*(.038*sin(2.4*t-.35) + (.058*sin(5*t) if wave else 0.)),
                  -pose[1]*(.039*sin(2.4*t+.28) + (.061*sin(5*t-.12) if wave else 0.)),
                  .049*sin(2.6*t-.52), .008*sin(1.85*t-.8))
        lift = .003*breath + (.007*abs(sin(5*t)) if wave else 0.)
        delta = np.einsum("i,ijkl->jkl", cycles, self.bones) - self.lift*[0,lift]
        coords = ((self.rest-.5)/.961+.5-delta)*self.size
        points = np.concatenate((coords[:-1,:-1], coords[1:,:-1],
                                 coords[1:,1:], coords[:-1,1:]), axis=2).reshape(-1,8)
        mesh = list(zip(self.rects, points.tolist()))
        tex = self._texture(gaze, lip)
        return tex.transform(tex.size, Image.Transform.MESH, mesh,
                             resample=Image.Resampling.BICUBIC).convert("RGBA")
