from preview_1252 import render,root,Image,np
from PIL import ImageDraw
a=root/'train-pack/assets/kintetsu1253'
canvas=Image.new('RGB',(960,550),'#eef0f2')
for i,code in enumerate(('vc57','vc60')):
    name='cab_a_'+code
    out=code+'-front.png'
    render(23,6,13,[0,16,-146],out,name,a,np.array(Image.open(a/'textures'/(name+'.png'))),a.parent/'kintetsu1252')
    canvas.paste(Image.open(root/'docs'/out).crop((285,5,765,555)),(i*480,0))
    ImageDraw.Draw(canvas).text((i*480+18,12),code.upper(),fill='#233146',font_size=23)
canvas.save(root/'docs/VC57-VC60.png')
