"""Isolated workflow regression tests; no network, credentials or voice tracks."""
import json
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import guide


class GuideTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)
        self.state={"topic":"test","options":{"mode":"together","theme":"macos","host":"none","voice":"silent"},
                    "confirmed":{}}
        self.data=json.loads((ROOT/"examples/bandwidth.json").read_text(encoding="utf8"))
        self.words="\n\n".join(s["say"] for s in self.data["scenes"])
        (self.p/"lines.txt").write_text(self.words,encoding="utf8")
        (self.p/"outline.md").write_text("Example",encoding="utf8")
        guide.save(self.p/"plan.json",self.data)

    def step(self):
        return guide.next_step(self.p,self.state)

    def approve(self,*steps):
        for step in steps:
            self.assertEqual(self.step(),step)
            self.state["confirmed"][step]={"hash":guide.fingerprint(self.p,step,self.state),"choice":"test"}

    def test_locked_voice(self):
        self.approve("outline","script")
        self.data["scenes"][0]["say"]="更改的台词"
        guide.save(self.p/"plan.json",self.data)
        with self.assertRaisesRegex(ValueError,"确认稿"):
            guide.fingerprint(self.p,"visual",self.state)

    def test_reopen(self):
        self.approve("outline","script","visual")
        (self.p/"lines.txt").write_text("Changed",encoding="utf8")
        self.assertEqual(self.step(),"script")
        self.assertEqual(list(self.state["confirmed"]),["outline"])

    def test_review_and_render(self):
        self.approve("outline","script","visual")
        args=Namespace(plan=self.p/"plan.json",theme="macos",character=None,audio=None)
        guide.save(self.p/guide.STATE,self.state)
        with self.assertRaises(ValueError):
            guide.allowed(self.p,args)
        img=self.p/"demo.png"
        img.write_bytes(b"preview")
        self.state["proof"]={"hash":guide.stamp(self.p,self.state,None),"image":img.name,
                             "audio":None,"png":guide.file_id(img)}
        self.approve("review")
        guide.save(self.p/guide.STATE,self.state)
        guide.allowed(self.p,args)
        args.character="qwen"
        with self.assertRaises(ValueError):
            guide.allowed(self.p,args)
        img.write_bytes(b"replacement")
        self.assertEqual(self.step(),"preview")

    def test_modes(self):
        self.state["options"]["mode"]="auto"
        self.assertEqual(self.step(),"preview")
        self.state["options"]["mode"]="pro"
        self.assertEqual(self.step(),"direction")
        (self.p/"direction.md").write_text("question",encoding="utf8")
        self.approve("direction","outline","script","visual")
        self.assertEqual(self.step(),"assets")

    def test_clean_install(self):
        with patch.object(guide,"ROOT",self.p),patch.object(guide,"PREFS",self.p/"prefs.json"):
            self.assertEqual(guide.defaults()["host"],"none")
            self.assertEqual(guide.defaults()["voice"],"silent")
            with self.assertRaisesRegex(ValueError,"角色包"):
                guide.choices(Namespace(host="V1"),guide.defaults())
            opts=guide.choices(Namespace(mode="B",host="V0",voice="S3",theme="T2"),guide.defaults())
            guide.save(guide.PREFS,opts)
            self.assertEqual(guide.defaults(),opts)

    def test_deepseek_display_name(self):
        from whale_rig.layered import CAST
        with patch.object(guide,"inventory",return_value={"whale":True}):
            for alias in ("DeepSeek","大肥鱼","V1","whale"):
                self.assertEqual(CAST[alias.lower()],"whale")
                opts=guide.choices(Namespace(host=alias),self.state["options"])
                self.assertEqual(opts["host"],"whale")
