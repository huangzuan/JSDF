from preview_1252 import render,root,Image,np
from PIL import ImageDraw
assets=root/'train-pack/assets/kintetsu5800sets'
canvas=Image.new('RGB',(900,930),'#eef0f2')
for i,car in enumerate(('dh05_5805','df11_5811','dg12_5812')):
    tex=np.array(Image.open(assets/'textures'/(car+'.png')))
    out=car+'.png'
    render(65,8,5.45,[0,22,0],out,car,assets,tex,assets.parent/'kintetsu5800')
    panel=Image.open(root/'docs'/out).crop((0,88,1050,438)).resize((900,300),Image.Resampling.LANCZOS)
    canvas.paste(panel,(0,i*310))
    ImageDraw.Draw(canvas).text((25,i*310+12),car.split('_')[0].upper(),fill='#233146',font_size=22)
canvas.save(root/'docs/5800-sets.png')
