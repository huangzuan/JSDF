from preview_1252 import render,root,Image,np
from PIL import ImageDraw
assets=root/'train-pack/assets/kintetsu1233'
canvas=Image.new('RGB',(960,550),'#eef0f2')
for i,car in enumerate(('cab_a_ve33','cab_a_ve34')):
    tex=np.array(Image.open(assets/'textures'/(car+'.png')))
    out=car+'.png'
    render(23,6,14,[0,20,-146],out,car,assets,tex,assets.parent/'kintetsu1252')
    panel=Image.open(root/'docs'/out).crop((285,5,765,555))
    canvas.paste(panel,(i*480,0))
    ImageDraw.Draw(canvas).text((i*480+18,12),car[-4:].upper(),fill='#233146',font_size=23)
canvas.save(root/'docs/VE33-VE34.png')
