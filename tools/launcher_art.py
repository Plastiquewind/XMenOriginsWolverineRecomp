"""The launcher's backdrop and the loading splash, composed at build time from the installed game.

    python tools/launcher_art.py backdrop|splash OUT     (build_apk.py calls them through tools/game_build.py)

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


def backdrop(target):
    """The launcher's background: the scene darkened, since the launcher's cards and texts lie over it."""
    from PIL import ImageEnhance
    save(ImageEnhance.Brightness(scene()).enhance(0.7), target, 85)


if __name__ == "__main__":
    {"backdrop": backdrop, "splash": splash}[sys.argv[1]](Path(sys.argv[2]))
