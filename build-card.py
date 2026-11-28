# Draws public/card.png, the picture shown when the site's link is pasted into iMessage or X.
from PIL import Image, ImageDraw, ImageFont
S = 2; W, H = 1200 * S, 630 * S
HN = '/System/Library/Fonts/HelveticaNeue.ttc'
names = {}
for i in range(14):
    try: names[ImageFont.truetype(HN, 10, index=i).getname()[1]] = i
    except Exception: break
B, M = names.get('Bold', 1), names.get('Medium', names.get('Regular', 0))
font = lambda sz, idx: ImageFont.truetype(HN, sz * S, index=idx)
im = Image.new('RGB', (W, H), '#0f1318'); d = ImageDraw.Draw(im)
head = 'Thank you for the hard work on BAAJA'; sz = 64
while d.textlength(head, font=font(sz, B)) > W - 128 * S: sz -= 1
d.text((64 * S, 54 * S), head, font=font(sz, B), fill='#ffffff')
F = [('H001090', 'Josh Harder'), ('G000605', 'Adam Gray'), ('P000608', 'Scott Peters')]
D = 210 * S; gap = min((W - 2 * 64 * S - len(F) * D) // max(1, len(F) - 1), 90 * S); y = 190 * S
for i, (bid, nm) in enumerate(F):
    x = 64 * S + i * (D + gap)
    f = Image.open('public/faces/%s.jpg' % bid).convert('RGB'); w, h = f.size; f = f.crop((0, 0, w, w)).resize((D, D), Image.LANCZOS)
    mask = Image.new('L', (D, D), 0); ImageDraw.Draw(mask).ellipse((0, 0, D - 1, D - 1), fill=255)
    d.ellipse((x - 6 * S, y - 6 * S, x + D + 6 * S, y + D + 6 * S), fill='#3d8fe6'); im.paste(f, (x, y), mask)
    fn = font(30, M); d.text((x + D / 2 - d.textlength(nm, font=fn) / 2, y + D + 22 * S), nm, font=fn, fill='#ffffff')
fn = font(38, B); txt = 'See who is opposing it'; d.text((64 * S, H - 104 * S), txt, font=fn, fill='#f08b8f')
ax = 64 * S + d.textlength(txt, font=fn) + 26 * S; ay = H - 79 * S
d.line((ax, ay, ax + 34 * S, ay), fill='#f08b8f', width=5 * S); d.polygon([(ax + 24 * S, ay - 11 * S), (ax + 40 * S, ay), (ax + 24 * S, ay + 11 * S)], fill='#f08b8f')
fn = font(28, M); t2 = 'abundancedonors.org'; d.text((W - 64 * S - d.textlength(t2, font=fn), H - 96 * S), t2, font=fn, fill='#9aa6b4')
im.resize((1200, 630), Image.LANCZOS).save('public/card.png', optimize=True)
