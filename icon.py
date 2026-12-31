"""Cuts the thumbs up of the addon AllSet to the launcher's icon and writes it into the program. Needs Pillow.

Usage: icon.py <docs/icon.png of holgua/wow-forever-addon-allset>
"""
import base64
import io
import pathlib
import re
import sys
import textwrap

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

PROGRAM = pathlib.Path(__file__).with_name("allset-launcher")


def cut(source, size):
    """Rounded corners. Small sizes get a closer cut, more light and more contrast at the edges."""
    image = source.crop((8, 2, 500, 494)) if size <= 32 else source
    image = image.resize((size, size), Image.Resampling.LANCZOS)
    if size <= 64:
        image = ImageEnhance.Brightness(image).enhance(1.12).filter(ImageFilter.UnsharpMask(0.6, 60, 0))
    mask = Image.new("L", (size * 8, size * 8))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size * 8 - 1, size * 8 - 1), size * 1.44, fill=255)
    return image, mask.resize((size, size), Image.Resampling.LANCZOS)


def png(image, mask):
    """Large sizes with 250 colours and 5 steps of transparency, which can't be told from the full ones and is a third of the size."""
    file = io.BytesIO()
    if image.width <= 32:
        image.putalpha(mask)
        image.save(file, "PNG", optimize=True)
        return file.getvalue()
    palette = image.quantize(250, method=Image.Quantize.MEDIANCUT, kmeans=3)
    image = image.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG)
    steps = (0, 50, 100, 150, 200)
    colours = (image.getpalette() + [0] * 768)[:251 * 3] + [14, 24, 38] * 5
    pixels = [pixel if alpha > 225 else 251 + min(range(5), key=lambda k: abs(steps[k] - alpha))
              for pixel, alpha in zip(image.tobytes(), mask.tobytes(), strict=True)]
    image = Image.frombytes("P", image.size, bytes(pixels))
    image.putpalette(colours)
    image.save(file, "PNG", optimize=True, transparency=bytes([255] * 251) + bytes(steps))
    return file.getvalue()


source = Image.open(sys.argv[1]).convert("RGB")
text = "".join(f'    {size}: """\n' + "\n".join(textwrap.wrap(base64.b64encode(png(*cut(source, size))).decode(), 160)) + '""",\n'
               for size in (16, 24, 32, 48, 64, 128, 256))
program = PROGRAM.read_text()
new, count = re.subn(r"\nICON = \{.*?\n\}\n", lambda _: "\nICON = {\n" + text + "}\n", program, flags=re.S)
assert count == 1
PROGRAM.write_text(new)
