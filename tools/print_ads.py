"""Reuse LCD artwork on the existing transverse hanging boards."""
from pathlib import Path

CARDS = ('ise', 'nara', 'yoshino', 'osaka', 'toba', 'asuka', 'kyoto', 'nagoya',
         'ikoma', 'coffee', 'books', 'audio', '8a', '1a', '6a', 'hinotori')


def make_library(assets):
    from PIL import Image, ImageDraw, ImageFont
    target = assets / 'kintetsu_ads/textures/posters'
    target.mkdir(parents=True, exist_ok=True)
    for name in CARDS:
        image = Image.open(assets / 'kintetsu1620/textures/lcd' / (name + '.png'))
        panel = Image.new('RGB', (540, 180), image.getpixel((0, 0)))
        panel.paste(image.crop((0, 0, 205, 256)).resize((165, 180), Image.Resampling.LANCZOS), (0, 0))
        panel.paste(image.crop((205, 55, 448, 199)).resize((375, 180), Image.Resampling.LANCZOS), (165, 0))
        panel.save(target / (name+'.png'))
    folder = target / 'deer'
    folder.mkdir(exist_ok=True)
    font = ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('* W6.ttc'))), 36)
    for name, title, sky in [('park', '奈良公園', '#dae3b7'), ('spring', '春の奈良', '#f3d2ca'), ('moon', '月の奈良', '#b8c8e0')]:
        panel = Image.new('RGB', (540, 180), '#faedce')
        pen = ImageDraw.Draw(panel)
        for x in range(0, 545, 45):
            pen.line((x,0,x,180), '#ae8057', 3)
        for y in range(0, 185, 45):
            pen.line((0,y,540,y), '#ae8057', 3)
        pen.ellipse((50, 5, 220, 175), sky, '#906344', 3)
        pen.ellipse((99, 51, 171, 138), '#b07449')
        for side in (-1,1):
            x = 135+side*28
            pen.line((x,66,x+side*17,27,x+side*17,17), '#704327', 5)
            pen.line((x+side*10,42,x+side*2,21), '#704327', 4)
            pen.ellipse((x-12,48,x+12,69), '#a3663c')
            pen.ellipse((x-15,83,x-8,90), '#24201b')
        pen.ellipse((117,102,153,133), '#f7d5a1')
        pen.ellipse((128,105,142,115), '#37231a')
        pen.rectangle((266,51,510,128), '#fff4db')
        pen.text((388,88),title,font=font,anchor='mm',fill='#593920')
        panel.save(folder / (name+'.png'))


if __name__ == '__main__':
    make_library(Path(__file__).resolve().parents[1] / 'train-pack/assets')
