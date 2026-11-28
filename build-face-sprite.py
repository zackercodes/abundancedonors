#!/usr/bin/env python3
"""Pack every small portrait (public/faces/s/*.jpg, 52x64) into one image, public/faces/sprite-v1.jpg,
and write its index into the page and congress-view.js between the SPRITE markers.
The Full Senate and Full House views then load one picture instead of hundreds."""
import glob, os, re
from PIL import Image

CW, CH, PAD, COLS = 52, 64, 2, 27
ids = sorted(os.path.basename(f)[:-4] for f in glob.glob('public/faces/s/*.jpg'))
rows = -(-len(ids) // COLS)
PW, PH = CW + 2 * PAD, CH + 2 * PAD
sheet = Image.new('RGB', (COLS * PW, rows * PH), (15, 19, 24))
for i, b in enumerate(ids):
    im = Image.open('public/faces/s/%s.jpg' % b).convert('RGB')
    if im.size != (CW, CH): im = im.resize((CW, CH), Image.LANCZOS)
    x, y = (i % COLS) * PW, (i // COLS) * PH
    # Stretch the edge pixels into the gutter so neighbours never bleed in.
    sheet.paste(im.resize((PW, PH), Image.BILINEAR), (x, y)); sheet.paste(im, (x + PAD, y + PAD))
sheet.save('public/faces/sprite-v1.jpg', quality=68, optimize=True, progressive=True)  # faces draw at 36px or less, so 68 is visually the same at about a quarter less weight
const = "/*SPRITE*/const SPRITE = {src: 'faces/sprite-v1.jpg', cols: %d, pw: %d, ph: %d, pad: %d, cw: %d, ch: %d, W: %d, H: %d, ids: '%s'.split(',')};/*END-SPRITE*/" % (
    COLS, PW, PH, PAD, CW, CH, sheet.width, sheet.height, ','.join(ids))
for path in ('public/index.html', 'congress-view.js'):
    s = open(path).read()
    assert '/*SPRITE*/' in s, path + ' has no SPRITE marker'
    s = re.sub(r'/\*SPRITE\*/.*?/\*END-SPRITE\*/', lambda m: const, s, flags=re.S)
    open(path, 'w').write(s)
print(len(ids), 'faces', sheet.size, os.path.getsize('public/faces/sprite-v1.jpg'), 'bytes')
