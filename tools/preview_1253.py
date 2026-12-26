from preview_1252 import render,root,Image,np
from PIL import ImageDraw
a=root/'train-pack/assets/kintetsu1253'
canvas=Image.new('RGB',(1000,5*236),'#eff0f2')
for i,code in enumerate(('vc55','vc56','vc57','vc60','vc61')):
    name='cab_a_'+code
    out=code.upper()+'.png'
    render(62,6,5.6,[0,22,0],out,name,a,np.array(Image.open(a/'textures'/(name+'.png'))),a.parent/'kintetsu1252')
    panel=Image.open(root/'docs'/out).crop((0,103,1050,457)).resize((700,236),Image.Resampling.LANCZOS)
    canvas.paste(panel,(300,i*236))
    pen=ImageDraw.Draw(canvas)
    pen.text((35,i*236+65),code.upper(),fill='#243548',font_size=30)
    pen.text((35,i*236+113),f"12{code[-2:]} + 13{code[-2:]}",fill='#485665',font_size=20)
    pen.text((35,i*236+146),('Standard  /  LCD','Standard  /  LCD','1A  /  LCD','1A  /  Exterior LED','Standard  /  LCD')[i],fill='#485665',font_size=17)
canvas.save(root/'docs/1253.png')
