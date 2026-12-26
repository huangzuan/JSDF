from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
directory=root/'train-pack/assets/kintetsu1620/textures/lcd'
font=next(Path('/System/Library/Fonts').glob('* W6.ttc'))
for code,label,color in [
    ('local','普通','1966da'),('supsemi','区間準急','158f68'),('rapidexp','快速急行','f32935'),
    ('exp','急行','fa6d15'),('semi','準急','16a54a'),('supexp','区间急行','fa6d15'),
    ('oneman','ワンマン','00846c'),('onemanlocal','ワンマン普通','1966da'),('charter','贷切','20242a'),
    ('test','试运行','20242a'),('not','回送','20242a')]:
    for state in ('header','current'):
        im=Image.new('RGB',(576,64),'#'+color)
        pen=ImageDraw.Draw(im)
        pen.text((18,31),label,font=ImageFont.truetype(str(font),47),anchor='lm',fill='white')
        im.save(directory/(state+'_'+code+'.png'))
Image.new('RGB',(576,64),'#142b49').save(directory/'service_blank.png')
