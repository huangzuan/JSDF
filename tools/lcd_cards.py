"""Original destination cards for the Kintetsu interior passenger display."""
from PIL import Image, ImageDraw, ImageFont

def generate(directory, font):
    directory.mkdir(exist_ok=True)
    def text(x,y,value,size,color='white'):
        pen.text((x,y),value,font=ImageFont.truetype(str(font),size),fill=color,anchor='mm')
    im=Image.new('RGB',(576,64),'#142b49')
    pen=ImageDraw.Draw(im)
    pen.rectangle((0,0,188,64),'#0063ad')
    text(94,30,'つぎは',39)
    text(265,31,'NEXT',32)
    for x in range(390,555,42):
        pen.line((x,21,x+12,32,x,43),'#87cef4',5)
    im.save(directory/'header.png')
    for file,jp,en in [('current','ただいま','NOW AT'),('off_route','回送','NOT IN SERVICE')]:
        pen.rectangle((0,0,575,63),'#142b49')
        pen.rectangle((0,0,188,63),'#00786e' if file=='current' else '#444d5c')
        text(94,30,jp,36)
        text(365,31,en,32)
        im.save(directory/(file+'.png'))
    for key,jp,en,sky,mid,deep in [
        ('ise','伊 勢 志 摩','ISE-SHIMA','#ee985e','#137e93','#063b61'),
        ('nara','奈 良','NARA','#a5d3bb','#428e77','#123f39'),
        ('yoshino','吉 野 山','YOSHINO','#ffcede','#b66888','#57294e'),
        ('osaka','大 阪','OSAKA','#f8ad82','#a45d77','#39294f'),
        ('toba','鳥 羽','TOBA','#8cd6e7','#2698ae','#064b6c'),
        ('asuka','飛 鳥','ASUKA','#f4cf79','#8da843','#284f39'),
        ('kyoto','京 都','KYOTO','#f2b6a6','#c45c51','#5b2233'),
        ('nagoya','名 古 屋','NAGOYA','#f5d17b','#69978b','#163f50'),
        ('ikoma','生 駒','IKOMA','#b6c6f4','#6884ad','#233565')]:
        im=Image.new('RGB',(448,256),sky)
        pen=ImageDraw.Draw(im)
        pen.ellipse((45,23,143,121),'#fff1be')
        pen.polygon([(0,150),(78,92),(119,118),(203,67),(316,137),(448,62),(448,256),(0,256)],mid)
        pen.polygon([(0,186),(85,149),(145,173),(228,108),(375,74),(448,38),(448,256),(0,256)],deep)
        if key=='ise':
            for y in range(165,256,18):
                for x in range(-20,205,56):
                    pen.arc((x+y%13,y-15,x+56+y%13,y+8),10,170,'#7ed3d9',3)
            pen.polygon([(8,158),(39,100),(70,112),(91,158)],deep)
            pen.polygon([(130,158),(148,125),(160,143),(180,158)],deep)
            pen.arc((46,71,153,126),0,180,deep,4)
        elif key=='nara':
            pen.rectangle((79,45,85,176),deep)
            for i in range(5):
                h=62+22*i
                w=37+7*i
                pen.polygon([(82,h-15),(82-w,h+4),(82+w,h+4)],deep)
                pen.rectangle((63,h+4,101,h+15),deep)
        elif key=='osaka':
            for x,top,width in ((0,112,32),(36,90,32),(74,50,32),(110,123,26),(141,78,32),(178,116,28)):
                pen.rectangle((x,top,x+width,256),deep)
                for y in range(top+9,220,15):
                    for col in range(x+6,x+width-4,10):
                        pen.rectangle((col,y,col+4,y+5),'#ffdc99')
            pen.rectangle((82,35,99,50),deep)
            pen.line((91,35,91,13),deep,3)
        elif key=='toba':
            pen.rectangle((0,155,220,256),'#167d99')
            pen.polygon([(44,175),(177,175),(157,192),(66,192)],deep)
            pen.line((111,67,111,176),deep,4)
            pen.polygon([(106,73),(106,166),(48,166)],'#fff6df')
            pen.polygon([(117,92),(166,166),(117,166)],'#ffd87b')
            for y in range(203,250,14):
                for x in range(-10,200,50):
                    pen.line((x+y%17,y,x+32+y%17,y),'#a5e9ea',3)
        elif key=='asuka':
            for y in range(160,256,19):
                pen.polygon([(0,y),(210,y-28),(210,y-17),(0,y+13)],'#c4c452')
            pen.rectangle((58,116,141,161),deep)
            pen.polygon([(30,122),(100,73),(170,122)],deep)
            pen.rectangle((92,135,107,162),'#ffdf95')
            for x,y in ((26,43),(160,48),(190,30)):
                pen.arc((x,y,x+18,y+14),190,350,deep,3)
                pen.arc((x+17,y,x+35,y+14),190,350,deep,3)
        elif key=='kyoto':
            for x in (49,137):
                pen.rectangle((x,66,x+13,218),deep)
            pen.rectangle((25,82,174,93),deep)
            pen.polygon([(8,38),(96,50),(191,38),(184,57),(96,70),(15,57)],deep)
            pen.rectangle((91,64,104,83),deep)
            pen.rectangle((17,210,181,256),deep)
        elif key=='nagoya':
            for y,w in ((68,33),(103,49),(140,66),(182,86)):
                pen.rectangle((100-w+10,y,100+w-10,y+40),'#fff1c4')
                pen.polygon([(100-w,y+9),(100,y-12),(100+w,y+9)],deep)
                for x in range(115-w,100+w-10,15):
                    pen.rectangle((x,y+16,x+5,y+23),deep)
            pen.rectangle((14,218,186,256),deep)
            for x in (75,125):
                pen.ellipse((x-5,46,x+5,59),'#ed9b31')
        elif key=='ikoma':
            pen.line((0,63,216,7),deep,3)
            pen.line((0,70,216,14),deep,2)
            pen.line((94,43,94,96),deep,5)
            pen.rounded_rectangle((38,82,150,160),radius=15,fill='#f7e7bc',outline=deep,width=4)
            for x in (48,81,114):
                pen.rectangle((x,94,x+25,126),deep)
            pen.rectangle((42,137,146,146),'#c34042')
            pen.polygon([(0,229),(78,192),(155,211),(215,175),(215,256),(0,256)],deep)
        else:
            for i in range(42):
                x=(i*71)%183
                y=128+(i*43)%95-x//4
                pen.ellipse((x-21,y-19,x+21,y+19),['#f3adc0','#ffe3e8','#d883a3'][i%3])
        text(324,141,jp,37)
        text(324,186,en,19,sky)
        pen.line((229,211,419,211),sky,2)
        text(324,233,'週末、近鉄で。',17)
        im.save(directory/(key+'.png'))

    def poster(key, title, slogan, background, ink):
        nonlocal im, pen
        im = Image.new('RGB', (448, 256), background)
        pen = ImageDraw.Draw(im)
        text(316, 101, title, 36, ink)
        pen.line((207, 137, 425, 137), ink, 2)
        text(316, 169, slogan, 19, ink)

    poster('coffee', '駅前珈琲', '朝の一杯、焼きたて。', '#fee4b5', '#633321')
    for x in (61, 90, 119):
        pen.arc((x, 40, x+23, 93), 100, 270, '#b56f41', 4)
    pen.ellipse((22, 180, 190, 210), '#a45b3a')
    pen.ellipse((125, 107, 183, 165), outline='#633321', width=9)
    pen.rounded_rectangle((38, 94, 150, 190), 25, '#fffaf0')
    pen.ellipse((38, 84, 150, 112), '#633321', '#fffaf0', 5)
    im.save(directory/'coffee.png')

    poster('books', '栞書店', '次の駅まで、あと一章。', '#184950', '#fff3d6')
    for x, color in ((24, '#e79858'), (63, '#d5d99c'), (102, '#f0c582'), (141, '#e17b67')):
        pen.rectangle((x, 58, x+32, 197), color)
        for y in (68, 76, 183):
            pen.line((x+3, y, x+29, y), '#184950', 3)
    pen.rectangle((12, 197, 189, 204), '#fff3d6')
    im.save(directory/'books.png')

    poster('audio', 'SORA', '通勤に、静けさを。', '#d4d6ff', '#272755')
    pen.arc((32, 44, 168, 189), 180, 360, '#272755', 13)
    for x in (25, 136):
        pen.rounded_rectangle((x, 111, x+40, 191), 15, '#272755')
        pen.rounded_rectangle((x+9, 119, x+31, 182), 10, '#777ad2')
    im.save(directory/'audio.png')

    for key, title, slogan, stripe in (
        ('8a', '8A 系', '奈良線を、もっと快適に。', '#aa253a'),
        ('1a', '1A 系', '名古屋線に、新しい風。', '#145a9e'),
        ('6a', '6A 系', '南大阪線の新しい顔。', '#b32b43')):
        poster(key, title, slogan, '#e9edf0', stripe)
        pen.rounded_rectangle((20, 32, 183, 217), 40, stripe)
        pen.rectangle((20, 107, 183, 193), stripe)
        pen.rounded_rectangle((25, 42, 178, 147), 34, '#151e27')
        pen.rectangle((25, 84, 178, 147), '#151e27')
        pen.rounded_rectangle((54, 50, 147, 69), 8, '#102e42')
        text(100, 59, {'8a':'奈良','1a':'名古屋','6a':'吉野'}[key], 13, '#b0dbed')
        for x in (30, 126):
            pen.rectangle((x, 74, x+45, 125), '#304b57')
            pen.line((x, 74, x+45, 74), '#8ba2a8', 2)
        pen.rounded_rectangle((77, 71, 125, 194), 6, '#101820', '#75828a', 2)
        pen.rectangle((83, 79, 119, 128), '#36515e')
        pen.rectangle((83, 147, 119, 185), stripe)
        for x in (25, 163):
            pen.rounded_rectangle((x, 113, x+14, 177), 4, '#59636d')
        for x, direction in ((38, 1), (165, -1)):
            points = [(x, 162), (x+direction*26, 187), (x+direction*38, 187)]
            pen.line(points, '#151e27', 12)
            pen.line(points, '#fff8d2', 3)
        pen.rectangle((61, 211, 142, 222), '#26343a')
        im.save(directory/(key+'.png'))

    poster('hinotori', 'ひのとり', '大阪難波 － 近鉄名古屋', '#581524', '#ffe2ac')
    pen.rounded_rectangle((26, 34, 176, 216), 55, '#ad1624')
    pen.rounded_rectangle((34, 46, 168, 134), 39, '#181e28')
    pen.line((39, 149, 163, 149), '#f0c868', 3)
    for x in (43, 131):
        pen.rounded_rectangle((x, 158, x+27, 166), 4, '#fff6d5')
    im.save(directory/'hinotori.png')
