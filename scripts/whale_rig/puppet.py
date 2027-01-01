"""Reusable raster puppet runtime. No See-through or torch dependency at playback."""
from pathlib import Path
import math,json
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]/'characters'
class Puppet:
 def __init__(self,size=600):
  self.size=size;self.scale=size/1024;self.parts={}
  self.config=json.loads((ROOT/'whale_tutorial/character.json').read_text(encoding='utf-8'));self.pivots=self.config['pivots'];self.revised='long-skirt' in self.config['id']
  for p in (ROOT/'whale_tutorial').glob('*.png'):
   if not p.stem.endswith('-registered'):self.parts[p.stem]=Image.open(p).convert('RGBA').resize((size,size),Image.Resampling.LANCZOS)
  self.heads={}
  for emotion in ['neutral','happy','curious','sad','angry']:
   for blink in [False,True]:
    for mouth in [0,1,2]:
     h=Image.new('RGBA',(size,size));h.alpha_composite(self.parts['head'])
     eyes='happy-eyes' if blink or emotion=='happy' else emotion+'-eyes'
     if eyes in self.parts:h.alpha_composite(self.parts[eyes])
     closed=emotion+'-mouth' if emotion in ['angry','sad'] else 'neutral-mouth'
     # One opaque-interior, fixed-coordinate mouth patch at a time.
     # Never squash a patch containing skin/chin to synthesize another mouth.
     name=closed if mouth==0 else 'curious-mouth' if emotion=='curious' else 'small-mouth' if mouth==1 else 'mouth-open-mouth'
     h.alpha_composite(self.parts[name])
     h.alpha_composite(self.parts['front-hair']);h.alpha_composite(self.parts['headwear-restored'])
     self.heads[(emotion,blink,mouth)]=h
 def rotate(self,im,angle,pivot,shift=(0,0)):
  out=im.rotate(angle,Image.Resampling.BICUBIC,center=(pivot[0]*self.scale,pivot[1]*self.scale))
  if shift!=(0,0):
   canvas=Image.new('RGBA',out.size);canvas.alpha_composite(out,(round(shift[0]*self.scale),round(shift[1]*self.scale)));out=canvas
  return out
 def render(self,t,emotion='neutral',mouth=0,action='idle',blink=None):
  emotion=emotion if emotion in ['neutral','happy','curious','sad','angry'] else 'neutral'
  phase=t%4.1;blink=(phase>.08 and phase<.21) if blink is None else blink
  tilt={'happy':2,'curious':-4,'sad':3,'angry':-1}.get(emotion,0)+1.5*math.sin(t*2)
  if action=='nod':tilt+=2*math.sin(t*5)
  body=Image.new('RGBA',(self.size,self.size))
  tail=self.rotate(self.parts['tail-restored'],3*math.sin(t*2.7),self.pivots['tail'],(0,0) if self.revised else (-110,-215));body.alpha_composite(tail)
  body.alpha_composite(self.rotate(self.parts['back-hair'],tilt*.35,self.pivots['head']))
  for n in ['legs','shoes','skirt','neck','torso']:body.alpha_composite(self.parts[n])
  a=2*math.sin(t*2.2)
  if action in ['wave','celebrate']:a+=5*math.sin(t*5)
  body.alpha_composite(self.rotate(self.parts['arm-left'],a,self.pivots['armLeft']))
  body.alpha_composite(self.rotate(self.parts['arm-right'],-a,self.pivots['armRight']))
  h=self.heads[(emotion,bool(blink),int(max(0,min(2,mouth))))]
  body.alpha_composite(self.rotate(h,tilt,self.pivots['head']))
  body.alpha_composite(self.rotate(self.parts['ahoge'],tilt+4*math.sin(t*3),self.pivots['ahoge']))
  # Breathing translates the assembled rig, leaving its internal joints coherent.
  out=Image.new('RGBA',body.size);out.alpha_composite(body,(0,round(1.3*self.scale*math.sin(t*2.4))))
  return out

def active_segment(t,timeline):
 for item in timeline.get('segments',[]):
  if item['start']<=t<item['end']:return item
 return None

def mouth_at(t,timeline):
 env=timeline.get('envelope',[]);hz=timeline.get('envelopeHz',50)
 return env[min(len(env)-1,max(0,int(t*hz)))] if env else 0
