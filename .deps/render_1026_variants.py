import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from preview_1252 import render
from generate_1230 import ASSETS,path_for,CATALOG
root=ASSETS.parents[1]; data=json.loads(CATALOG.read_text()); panels=[]
for code,num in [('vl35',1035),('vh26',1026),('vh27',1027),('vh29',1029)]:
 v=next(v for v in data['vehicles'] if v['id']==f'kintetsu_1026_{code}_{num}');r=v['models'][0]
 m=path_for(r['modelResource']);im=Image.open(path_for(r['textureResource'])).convert('RGBA')
 out=root/'docs'/f'1026-{code}-preview.png'
 render(62,12,5.5,[0,23,0],str(out),m.stem,m.parent.parent,np.array(im),ASSETS/'kintetsu1620')
 p=Image.open(out).convert('RGB').resize((1100,587),Image.Resampling.LANCZOS)
 ImageDraw.Draw(p).text((25,20),code.upper(),font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',32),fill='#203743')
 panels.append(p)
canvas=Image.new('RGB',(2200,1174))
for i,p in enumerate(panels):canvas.paste(p,((i%2)*1100,(i//2)*587))
canvas.save(root/'docs/1026-four-sets-preview.jpg',quality=95)
print(root/'docs/1026-four-sets-preview.jpg')
