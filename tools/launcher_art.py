"""The launcher's backdrop and the loading splash, composed at build time from the installed game.

    python tools/launcher_art.py backdrop|backdrop-upright|splash OUT     (build_apk.py calls them through tools/game_build.py)

Both come from the PC game's splash, WGame/Splash/PC/Splash.bmp (550x422). The game's folder is WOLVERINE_GAME_DIR,
else "game_dir" in local.json, else the installer's default folder. The repository holds none of the game's art.
Requires Pillow.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPLASH = "WGame/Splash/PC/Splash.bmp"
# The 16:9 part between the splash's black bar at the top and the publisher's logos and notice at the bottom.
SCENE = (0, 31, 550, 340)
# Where the middle of Wolverine's head is in the scene, as a part of its width.
HEAD = 0.415


def game_dir():
    local = ROOT / "local.json"
    value = os.environ.get("WOLVERINE_GAME_DIR")
    if not value and local.is_file():
        value = json.loads(local.read_text(encoding="utf-8")).get("game_dir")
    if value:
        path = Path(value).expanduser()
        return path if path.is_absolute() else ROOT / path
    programs = os.environ.get("ProgramFiles(x86)") or "C:/Program Files (x86)"
    return Path(programs) / "Activision/X-Men Origins - Wolverine(TM)"


def scene(width=1920, height=1080):
    from PIL import Image
    path = game_dir() / SPLASH
    if not path.is_file():
        raise SystemExit(f"The game's splash is missing: {path}\n"
                         "Set WOLVERINE_GAME_DIR, or game_dir in local.json, to the installed game's folder.")
    with Image.open(path) as image:
        return image.convert("RGB").crop(SCENE).resize((width, height), Image.LANCZOS)


def save(picture, target, quality):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    picture.save(target, quality=quality, optimize=True)


def splash(target):
    """The loading screen, from Play until the game's first frame."""
    save(scene(), target, 88)


def widened(picture, width, feather=48):
    """The picture in the middle of a wider one: each side is filled with its edge, stretched and blurred, and blended
    in over `feather` pixels."""
    from PIL import Image, ImageFilter
    w, h = picture.size
    side = (width - w) // 2
    wide = Image.new("RGB", (width, h))
    for x, at in ((0, 0), (w - 4, width - side - feather)):
        strip = picture.crop((x, 0, x + 4, h)).resize((side + feather, h), Image.BILINEAR)
        wide.paste(strip.filter(ImageFilter.GaussianBlur(h * 0.03)), (at, 0))
    mask = Image.new("L", (w, h), 255)
    for x in range(feather):
        level = round(255 * x / feather)
        mask.paste(level, (x, 0, x + 1, h))
        mask.paste(level, (w - 1 - x, 0, w - x, h))
    wide.paste(picture, (side, 0), mask)
    return wide


def dark(picture):
    """Darkened, since the launcher's cards and texts lie over it."""
    from PIL import ImageEnhance
    return ImageEnhance.Brightness(picture).enhance(0.7)


def backdrop(target):
    """The launcher's background on a screen held sideways. The launcher fills the window with the picture's middle, so
    it is wider (24:9) than any phone: only the sides are cut, never Wolverine's head."""
    save(dark(widened(scene(), 2880)), target, 85)


def backdrop_upright(target):
    """The same on a screen held upright, which shows a narrow strip of the picture's middle: Wolverine's head."""
    picture = scene()
    save(dark(picture.crop((0, 0, round(2 * HEAD * picture.width), picture.height))), target, 85)


if __name__ == "__main__":
    {"backdrop": backdrop, "backdrop-upright": backdrop_upright, "splash": splash}[sys.argv[1]](Path(sys.argv[2]))
