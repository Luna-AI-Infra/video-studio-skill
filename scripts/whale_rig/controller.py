"""Editable text-to-expression rules. Explicit tags override keyword guesses."""
import re
LABELS={'平静':'neutral','开心':'happy','疑惑':'curious','委屈':'sad','难过':'sad','认真':'angry','生气':'angry',
 'neutral':'neutral','happy':'happy','curious':'curious','sad':'sad','angry':'angry'}
def plan(text):
 items=[]
 for paragraph in re.split(r'\n+',text.strip()):
  m=re.match(r'^\[([^\]]+)\]\s*',paragraph)
  clean=paragraph[m.end():].strip() if m else paragraph.strip()
  if not clean:continue
  emotion=LABELS.get(m.group(1),'neutral') if m else ('curious' if any(w in clean for w in ['？','?','为什么','咦']) else 'sad' if any(w in clean for w in ['难过','失败','委屈']) else 'happy' if any(w in clean for w in ['开心','太好了','成功','！']) else 'neutral')
  items.append({'id':f'line-{len(items)+1:02d}','text':clean,'emotion':emotion,'action':'celebrate' if emotion=='happy' else 'nod' if emotion=='angry' else 'idle','emotionMethod':'explicit tag' if m else 'editable keyword rules'})
 return items
