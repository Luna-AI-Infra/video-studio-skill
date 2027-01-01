"""Run with python -B -m unittest discover -s tests. No account or GPU needed."""
import sys
import tempfile
import unittest
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from studio import validate, clock
from studio_theme import Stage
from PIL import Image


class Studio(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"examples/bandwidth.json").read_text(encoding="utf8"))

    def test_unknown_operation(self):
        self.data["scenes"][0]["execute"]="arbitrary"
        with self.assertRaisesRegex(ValueError,"多余字段"):
            validate(self.data,ROOT)

    def test_image_path(self):
        self.data["scenes"]=[dict(type="image",src="../image.png",heading="图",say="看这张图。")]
        with self.assertRaisesRegex(ValueError,"项目内"):
            validate(self.data,ROOT)

    def test_dsh_repair(self):
        self.data["scenes"][-1]["items"][0]="小写 b 1000 Mb/s"
        with self.assertRaisesRegex(ValueError,r"第 5 镜 items\[0\]"):
            validate(self.data,ROOT)

    def test_all_components(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            Image.new("RGB",(200,150),"#f2b868").save(path/"demo.png")
            self.data["scenes"] += [
                dict(type="chart",heading="示意",say="示意数据。",items=["甲","乙"],values=[10,20],unit="秒"),
                dict(type="terminal",heading="查看版本",say="只作演示。",items=["python --version","Python 3.12"]),
                dict(type="chat",heading="对话",say="今天学什么？",items=["今天学什么？","学习使用本地模板。"]),
                dict(type="image",heading="局部放大",say="看看右边。",src="demo.png",focus=2)]
            for theme in ("paper","macos"):
                self.data["theme"]=theme
                stage=Stage(validate(self.data,path),path,None,None)
                for i in range(len(self.data["scenes"])):
                    for u in (0,.43,.89):
                        self.assertEqual(stage.frame(i,i+u,u).size,(1080,1920))

    def test_audio_mismatch(self):
        import soundfile as sf
        import numpy as np
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/"audio.wav"
            sf.write(a,np.zeros(1000),24000)
            a.with_suffix(".timing.json").write_text('{"text":["X"],"rate":24000,"ends":[1000]}')
            with self.assertRaisesRegex(ValueError,"台词"):
                clock(["Y"],a)

    def test_chart(self):
        for numbers in ([1],[-1,2],[0,0],[float("nan"),2]):
            self.data["scenes"]=[dict(type="chart",heading="示意",say="示意",items=["一","二"],values=numbers,unit="次")]
            with self.assertRaisesRegex(ValueError,"values"):
                validate(self.data,ROOT)
