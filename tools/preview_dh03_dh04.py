from preview_1252 import render,root,Image,np
from PIL import ImageDraw
assets=root/'train-pack/assets/kintetsu5800sets'
canvas=Image.new('RGB',(960,550),'#eef0f2')
for i,car in enumerate(('dh03_5803','dh04_5804')):
    tex=np.array(Image.open(assets/'textures'/(car+'.png')))
    out=car+'.png'
    render(23,6,14,[0,20,-146],out,car,assets,tex,assets.parent/'kintetsu5800')
    panel=Image.open(root/'docs'/out).crop((285,5,765,555))
    canvas.paste(panel,(i*480,0))
    ImageDraw.Draw(canvas).text((i*480+18,12),car.upper().replace('_',' / '),fill='#233146',font_size=23)
canvas.save(root/'docs/DH03-DH04.png')
