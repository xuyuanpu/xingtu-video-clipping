"""Choose local fonts without relying on an OS-specific file or font index."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "node_modules/@expo-google-fonts"


def defaults():
    folder = Path(os.environ.get("XT_FONT_DIR", Path.home()/"Library/Fonts")).expanduser()
    fonts = {}
    for face, weight in (("Heavy","900Black"),("Bold","700Bold"),("Medium","500Medium")):
        local = folder / f"Alibaba-PuHuiTi-{face}.ttf"
        portable = FONT_DIR / f"noto-sans-sc/{weight}/NotoSansSC_{weight}.ttf"
        fonts["XT "+face] = str((local if local.is_file() else portable).resolve())
    song = folder / "Song.ttf"
    if not song.is_file():
        song = FONT_DIR / "noto-serif-sc/900Black/NotoSerifSC_900Black.ttf"
    if song.is_file():
        fonts["XT Song"] = str(song.resolve())
    return fonts


def subtitle():
    font = Path(os.environ.get("XT_SUBTITLE_FONT", defaults()["XT Bold"])).expanduser()
    return font.resolve(), int(os.environ.get("XT_SUBTITLE_INDEX", "0"))
