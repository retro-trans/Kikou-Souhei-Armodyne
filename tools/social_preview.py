"""social_preview.py [COVER]: GitHub social preview (1280x640) in the layout of retro-trans/SRW-Z.

COVER defaults to incoming/boxart/armodyne_jp_front.png, the Japanese PS2 box front (libretro-thumbnails, Sony_-_PlayStation_2, Named_Boxarts,
"Kikou Souhei Armodyne (Japan).png"); incoming/ is not in git.  Output: assets/social-preview.jpg (upload it in Settings > Social preview)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = 'C:/Windows/Fonts/'; W, H = 1280, 640
CREAM, BLUE, GOLD, FRAME = (248, 240, 220), (132, 170, 236), (240, 192, 80), (190, 182, 158)
def text(d, x, top, s, f, fill, sp=0):
    """letters with their capitals' top edge at `top`, sp pixels apart"""
    y = top - f.getbbox('H')[1]
    for c in s: d.text((x, y), c, font=f, fill=fill); x += d.textlength(c, font=f) + sp
    return x - sp
def main():
    y, x = np.mgrid[0:H, 0:W].astype(float); t = np.clip(np.hypot((x - 760) / 900, (y - 300) / 520), 0, 1)[..., None] ** 1.3
    im = Image.fromarray((np.array([19, 36, 88]) * (1 - t) + np.array([6, 13, 38]) * t).astype(np.uint8))
    c = Image.open(sys.argv[1] if len(sys.argv) > 1 else R + '/incoming/boxart/armodyne_jp_front.png').convert('RGB')
    h = 488; w = round(c.width * h / c.height); x0, y0 = 90, 72; x1, y1 = x0 + w + 8, y0 + h + 8
    s = Image.new('L', (W, H), 0); ImageDraw.Draw(s).rectangle((x0 + 6, y0 + 10, x1 + 6, y1 + 10), fill=160); im = Image.composite(Image.new('RGB', (W, H)), im, s.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im); d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=FRAME); d.rectangle((x0 + 2, y0 + 2, x1 - 3, y1 - 3), fill=(24, 24, 30)); im.paste(c.resize((w, h), Image.LANCZOS), (x0 + 4, y0 + 4))
    X = 510; f = ImageFont.truetype(F + 'segoeuib.ttf', 25); text(d, X, 123, 'PLAYSTATION 2', f, BLUE, 4)
    b = ImageFont.truetype(F + 'seguibl.ttf', 88); text(d, X - 4, 186, 'KIKOU SOUHEI', b, CREAM); text(d, X - 4, 272, 'ARMODYNE', b, CREAM)
    d.rounded_rectangle((X, 357, X + 290, 363), radius=3, fill=GOLD); text(d, X, 390, 'English translation patch', ImageFont.truetype(F + 'segoeuib.ttf', 42), CREAM)
    s = 'retro-trans'; text(d, 1222 - sum(d.textlength(c, font=f) for c in s) - 3 * (len(s) - 1), 580, s, f, BLUE, 3)
    os.makedirs(R + '/assets', exist_ok=True); im.save(R + '/assets/social-preview.jpg', quality=93, subsampling=0); print('assets/social-preview.jpg', os.path.getsize(R + '/assets/social-preview.jpg'), 'bytes')
if __name__ == '__main__': main()
