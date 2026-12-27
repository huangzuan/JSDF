from pathlib import Path
import json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from preview_1252 import render
from generate_1230 import ASSETS,CATALOG,path_for
root=ASSETS.parents[1]
data=json.loads(CATALOG.read_text())
font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',32)
panels=[]
for code in ('ve37','ve52','vc57','vl35'):
    v=next(v for v in data['vehicles'] if '_'+code+'_' in v['id'] and ('cab_1' in v['id'] or v['id'].endswith('1035')))
    ref=v['models'][0];path=path_for(ref['modelResource'])
    model=json.loads(path.read_text())
    model['elements']=[e for e in model['elements'] if e['from'][0]<0 and not e['name'].startswith(('front_dest','side_dest'))]
    folder=root/'.deps'/('interior-'+code)
    (folder/'models').mkdir(parents=True,exist_ok=True)
    path=folder/'models'/'interior.bbmodel'
    path.write_text(json.dumps(model))
    out=root/'.deps'/f'inside-button-{code}.png' 
    render(90,0,22,[0,18,-36],str(out),path.stem,path.parent.parent,np.array(Image.open(path_for(ref['textureResource'])).convert('RGBA')),ASSETS/'kintetsu1620')
    im=Image.open(out).convert('RGB')
    panel=Image.new('RGB',(1100,850),'#f3f3ef')
    panel.paste(im,(25,60))
    d=ImageDraw.Draw(panel);d.text((25,12),code.upper()+' / INTERIOR DOOR BUTTONS',font=font,fill='#253c46')
    # The renderer maps z=-50 to x=345 in its 1050-wide output.
    crop=im.crop((704,180,764,280)).resize((150,230),Image.Resampling.NEAREST)
    panel.paste(crop,(475,610))
    panels.append(panel)
canvas=Image.new('RGB',(2200,1700))
for i,p in enumerate(panels):canvas.paste(p,((i%2)*1100,(i//2)*850))
canvas.save(root/'docs/interior-door-buttons-four-sets.png')
