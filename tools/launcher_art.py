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
    """The loading screen, from Play until the game's first frame: the launcher's sideways background, not darkened."""
    save(sideways(), target, 88)


def covered(part, top, bottom, trees, soft=0.09):
    """The rows from top to bottom (parts of the height) replaced by as many mirrored rows from `trees` on, blended
    in softly."""
    from PIL import Image, ImageOps
    w, h = part.size
    top, bottom, trees, soft = (round(value * h) for value in (top, bottom, trees, soft))
    rows = ImageOps.flip(part.crop((0, trees, w, trees + bottom - top)))
    mask = Image.new("L", rows.size, 255)
    for y in range(soft):
        mask.paste(round(255 * y / soft), (0, y, w, y + 1))
        mask.paste(round(255 * y / soft), (0, rows.height - 1 - y, w, rows.height - y))
    part.paste(rows, (0, top), mask)
    return part


def widened(picture, width, edge=10):
    """The picture in the middle of a wider one: each side goes on as the forest mirrored at that edge, a little
    blurred, with trees in place of the claws. `edge` leaves out the light line around the game's picture."""
    from PIL import Image, ImageFilter, ImageOps
    w, h = picture.size
    side = (width - w) // 2 + edge
    left = covered(picture.crop((edge, 0, edge + side, h)), 0.36, 0.68, 0.68)
    right = covered(picture.crop((w - edge - side, 0, w - edge, h)), 0.25, 0.56, 0.02)
    wide = Image.new("RGB", (width, h))
    for part, at in ((left, 0), (right, width - side)):
        wide.paste(ImageOps.mirror(part).filter(ImageFilter.GaussianBlur(5)), (at, 0))
    wide.paste(picture.crop((edge, 0, w - edge, h)), (side, 0))
    return wide


def sideways():
    """The scene for a screen held sideways. GameActivity and the launcher fill the screen with the picture's middle, so
    it is wider (24:9) than any phone: only the sides are cut, never Wolverine's head."""
    return widened(scene(), 2880)


def dark(picture):
    """Darkened, since the launcher's cards and texts lie over it."""
    from PIL import ImageEnhance
    return ImageEnhance.Brightness(picture).enhance(0.7)


def backdrop(target):
    """The launcher's background on a screen held sideways."""
    save(dark(sideways()), target, 85)


def backdrop_upright(target):
    """The same on a screen held upright, which shows a narrow strip of the picture's middle: Wolverine's head."""
    picture = scene()
    save(dark(picture.crop((0, 0, round(2 * HEAD * picture.width), picture.height))), target, 85)


if __name__ == "__main__":
    {"backdrop": backdrop, "backdrop-upright": backdrop_upright, "splash": splash}[sys.argv[1]](Path(sys.argv[2]))
