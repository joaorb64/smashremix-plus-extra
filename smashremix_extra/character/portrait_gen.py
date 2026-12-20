"""CSS portrait + flash portrait.

The game uses two 32x32 images per character: the portrait (frame + 28x28
picture on a fire background) and the flash portrait (shown on selection: the
same picture on white). In a character folder they are:

    portrait_base.png, portrait_flash.png   the finished images, used as they are
    portrait.png                            a source picture: any size (resized
                                            to 28x28), transparent where the
                                            background should show. Both finished
                                            images are generated from it into
                                            the build folder, composited over the
                                            templates in templates/portraits/
                                            (frame, fire / white background).

portrait.png wins when a folder has it together with the finished images.
"""
import os
from PIL import Image

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "..", "..", "templates", "portraits")
AREA = (1, 1, 29, 29)          # picture area inside the 32x32 frame
SIZE = 28


def has_portrait(folder):
    return any(os.path.isfile(os.path.join(folder, n))
               for n in ("portrait.png", "portrait_base.png"))


def _picture(path):
    """The 28x28 RGBA picture of the source `path`."""
    img = Image.open(path).convert("RGBA")
    if img.size == (SIZE, SIZE):
        return img
    # premultiplied resize so transparent pixels' colour doesn't bleed in
    alpha = img.getchannel("A")
    zero = Image.new("L", img.size, 0)
    pre = Image.merge("RGBA", [Image.composite(c, zero, alpha)
                               for c in img.split()[:3]] + [alpha])
    pre = pre.resize((SIZE, SIZE), Image.LANCZOS)
    out = Image.new("RGBA", (SIZE, SIZE))
    out.putdata([(tuple(min(255, c * 255 // a) for c in (r, g, b)) + (a,)) if a
                 else (r, g, b, a) for r, g, b, a in pre.getdata()])
    return out


def generate(output_path, log=print):
    """Build portrait_base.png and portrait_flash.png in `output_path` from its
    portrait.png, if there is one. Returns True when they were generated."""
    src = os.path.join(output_path, "portrait.png")
    if not os.path.isfile(src):
        return False
    names = ("portrait_base.png", "portrait_flash.png")
    outs = [os.path.join(output_path, n) for n in names]
    from smashremix_extra import cache
    return cache.cached_step(
        "portrait", ("portrait", cache.fingerprint(__file__), cache.file_digest(src),
                     cache.tree_digest(TEMPLATES, ("",), (".png",)), output_path.replace("\\", "/")),
        outs, lambda: _generate(src, output_path, log))


def _generate(src, output_path, log):
    picture = _picture(src)
    for name, tmpl in (("portrait_base.png", "portrait.png"),
                       ("portrait_flash.png", "portrait_flash.png")):
        out = Image.open(os.path.join(TEMPLATES, tmpl)).convert("RGBA")
        area = out.crop(AREA)
        area.alpha_composite(picture)
        out.paste(area, AREA[:2])
        out.save(os.path.join(output_path, name))
    log(f"{output_path}: portrait.png -> generated portrait_base.png and portrait_flash.png")
    return True
