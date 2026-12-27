from side_renderer import render
from generate_1230 import ASSETS,CATALOG,path_for
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,numpy as np
root=ASSETS.parents[1]
db=json.loads(CATALOG.read_text())
vs={v['id']:v for v in db['vehicles']}
font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',32)
for code,num in [('vh27',1027),('vh29',1029)]:
    key=f'kintetsu_1026_{code}_{num}'
    items=next(f['items'] for f in db['train_formations'] if f['prefix']==key)
    cars=[]
    for slot in items:
        number=slot['id'].split('_')[-1];r=vs[slot['id']]['models'][0];m=path_for(r['modelResource'])
        temp=root/'.deps'/f'profile-{number}.png'
        render(90,0,5.5,[0,23,0],str(temp),m.stem,m.parent.parent,np.array(Image.open(path_for(r['textureResource'])).convert('RGBA')),ASSETS/'kintetsu1620')
        cars.append((number,Image.open(temp).convert('RGB')))
    canvas=Image.new('RGB',(1828,2300),'#f4f4f1');draw=ImageDraw.Draw(canvas)
    draw.text((24,10),code.upper()+'    /    1026 SERIES',font=font,fill='#213743')
    for i,(number,im) in enumerate(cars):
        canvas.paste(im.resize((296,82),Image.Resampling.LANCZOS),(24+i*296,64))
        draw.text((110+i*296,149),number,font=font,fill='#213743')
    for i,(number,im) in enumerate(cars[1:-1]):
        y=202+i*524
        draw.text((24,y),f'{i+2} / 6     {number}',font=font,fill='#213743')
        canvas.paste(im,(24,y+36))
    canvas.save(root/'docs'/f'{code}-six-car-profile.png')
