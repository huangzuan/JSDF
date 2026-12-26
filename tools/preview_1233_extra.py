from preview_1252 import render,root,Image,np
from PIL import ImageDraw
assets=root/'train-pack/assets/kintetsu1233'
canvas=Image.new('RGB',(960,550),'#eef0f2')
for i,car in enumerate(('cab_a_ve37','cab_a_ve38')):
    tex=np.array(Image.open(assets/'textures'/(car+'.png')))
    out=car+'.png'
    angle,elev,scale,center=[(23,6,13,[0,16,-146]),(78,11,15,[0,53,-110])][i]
    render(angle,elev,scale,center,out,car,assets,tex,assets.parent/'kintetsu1252')
    panel=Image.open(root/'docs'/out).crop((285,5,765,555))
    canvas.paste(panel,(i*480,0))
    ImageDraw.Draw(canvas).text((i*480+18,12),car[-4:].upper(),fill='#233146',font_size=23)
canvas.save(root/'docs/VE37-VE38.png')
