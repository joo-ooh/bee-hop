"""Copies the rendered artwork into the Xcode and Android projects and makes the store graphics.

The pictures themselves are drawn by scripts/art/scene.html (same shapes as the game) and saved by
scripts/render_art.mjs into resources/art/. Run both from the project root with:  npm run art
"""
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "resources"
ART = RES / "art"
IOS_ASSETS = ROOT / "ios/App/App/Assets.xcassets"
ANDROID_RES = ROOT / "android/app/src/main/res"
DENSITIES = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}


def make_android(res):
    """Launcher icons (legacy, round, adaptive layers) and pre-Android-12 launch images."""
    bg = Image.open(ART / "icon-bg.png").convert("RGBA")
    fg = Image.open(ART / "icon-fg.png").convert("RGBA")
    big = bg.size[0]
    full = bg.copy()
    full.alpha_composite(fg)
    # adaptive foreground: the artwork shrunk into the 66dp safe circle of the 108dp layer
    safe = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    inner = round(big * 0.62)
    safe.alpha_composite(fg.resize((inner, inner), Image.LANCZOS), ((big - inner) // 2, (big - inner) // 2))
    for name, scale in DENSITIES.items():
        folder = res / f"mipmap-{name}"
        folder.mkdir(exist_ok=True)
        icon, layer = round(48 * scale), round(108 * scale)
        full.convert("RGB").resize((icon, icon), Image.LANCZOS).save(folder / "ic_launcher.png")
        round_icon = full.resize((icon, icon), Image.LANCZOS)
        mask = Image.new("L", (icon * 4, icon * 4), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, icon * 4 - 1, icon * 4 - 1], fill=255)
        round_icon.putalpha(mask.resize((icon, icon), Image.LANCZOS))
        round_icon.save(folder / "ic_launcher_round.png")
        bg.convert("RGB").resize((layer, layer), Image.LANCZOS).save(folder / "ic_launcher_background.png")
        safe.resize((layer, layer), Image.LANCZOS).save(folder / "ic_launcher_foreground.png")
    # launch images for Android 11 and older: crop the square splash to each screen shape
    splash = Image.open(RES / "splash.png")
    for path in res.glob("drawable*/splash.png"):
        w, h = Image.open(path).size
        side = max(w, h)
        img = splash.resize((side, side), Image.LANCZOS)
        img.crop(((side - w) // 2, (side - h) // 2, (side - w) // 2 + w, (side - h) // 2 + h)).save(path)


def make_play_assets(folder):
    """Google Play listing graphics: 512x512 icon and 1024x500 feature graphic."""
    folder.mkdir(parents=True, exist_ok=True)
    Image.open(RES / "icon.png").resize((512, 512), Image.LANCZOS).save(folder / "play-icon-512.png")
    Image.open(ART / "feature.png").convert("RGB").resize((1024, 500), Image.LANCZOS).save(folder / "feature-graphic-1024x500.png")


if __name__ == "__main__":
    # App Store icons must have no alpha channel
    Image.open(ART / "icon.png").convert("RGB").save(RES / "icon.png")
    Image.open(ART / "splash.png").convert("RGB").save(RES / "splash.png")
    if IOS_ASSETS.exists():
        shutil.copy(RES / "icon.png", IOS_ASSETS / "AppIcon.appiconset/AppIcon-512@2x.png")
        for name in ("splash-2732x2732.png", "splash-2732x2732-1.png", "splash-2732x2732-2.png"):
            shutil.copy(RES / "splash.png", IOS_ASSETS / "Splash.imageset" / name)
        print("icon and splash copied into the Xcode project")
    if ANDROID_RES.exists():
        make_android(ANDROID_RES)
        print("launcher icons and launch images written into the Android project")
    make_play_assets(ROOT / "store/play")
    print("wrote resources/icon.png, resources/splash.png and store/play/ graphics")
