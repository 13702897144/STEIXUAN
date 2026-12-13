# -*- coding: utf-8 -*-
"""WatchForge 图标生成器 —— 从 STEIXUAN 品牌图标源图生成全平台图标。

源图来源（按优先级）：
  1. 命令行参数 argv[1]
  2. 环境变量 WATCHFORGE_ICON_SRC
  3. 本机默认路径

输出：
  shared/icons/win/icon.ico                 Windows 多尺寸 ICO
  shared/icons/win/icon-*.png               Windows 安装包用 PNG
  shared/icons/mac/icon.png                 macOS 圆角图标 1024
  shared/icons/mac/icon.icns                macOS ICNS
  shared/icons/ios/AppIcon-*.png            iOS 全尺寸（无 alpha）
  shared/icons/android/fg.png / bg.png      Android 自适应图标前景/背景
  shared/icons/android/mipmap-*.png         Android 传统图标
  shared/icons/pwa/icon-*.png               PWA 图标
  shared/icons/master-1024.png              通用母版

生成完成后自动安装到各平台工程目录（desktop/build、ios、android res）。
"""
import os
import sys
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DEFAULT_SRC = r"C:\Users\kevin\.workbuddy\clipboard-images\clipboard-2026-12-11T23-57-09-082Z-3679ef35.jpg"
SRC = (sys.argv[1] if len(sys.argv) > 1
       else os.environ.get("WATCHFORGE_ICON_SRC")
       or DEFAULT_SRC)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.environ.get("WATCHFORGE_ICON_OUT") or os.path.join(ROOT, "shared", "icons")

# 品牌色（取自源图表盘）
NAVY = (16, 49, 96)
BLUE = (44, 120, 190)
LIGHT = (106, 180, 226)


def ensure(p):
    os.makedirs(p, exist_ok=True)
    return p


def load():
    im = Image.open(SRC).convert("RGB")
    return im


def subject_alpha(im, thresh=244):
    """提取主体（手表 + 文字）的 alpha 通道，背景透明。"""
    a = np.asarray(im).astype(np.int16)
    lum = a.max(axis=2)
    m = Image.fromarray(((lum < thresh).astype(np.uint8) * 255), "L")
    # 闭运算填补高光缝隙，不改变外轮廓
    m = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    mb = m.copy()
    w, h = mb.size
    for pt in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        ImageDraw.floodfill(mb, pt, 128)
    solid = (np.asarray(mb) != 128)
    alpha = Image.fromarray((solid.astype(np.uint8) * 255), "L")
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.9))
    return alpha


def crop_subject(im, alpha, pad=0):
    box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    if pad:
        box = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
    return im.crop(box), alpha.crop(box)


def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return m.filter(ImageFilter.GaussianBlur(size[0] / 512.0))


def fit(img, size):
    return img.resize(size, Image.LANCZOS)


def paste_center(canvas, fg, scale):
    """把 fg 等比缩放到画布 scale 比例后居中贴上。"""
    cw, ch = canvas.size
    fw, fh = fg.size
    k = min(cw * scale / fw, ch * scale / fh)
    nw, nh = max(1, int(round(fw * k))), max(1, int(round(fh * k)))
    f = fg.resize((nw, nh), Image.LANCZOS)
    pos = ((cw - nw) // 2, (ch - nh) // 2)
    canvas.paste(f, pos, f if f.mode == "RGBA" else None)
    return canvas


# ---------------------------------------------------------------- 母版 / iOS / PWA
def build_master(im):
    """满幅母版：保留品牌原图（近白底），1024x1024，无 alpha。"""
    return fit(im, (1024, 1024)).convert("RGB")


def build_ios(master):
    d = ensure(os.path.join(OUT, "ios"))
    # iOS 图标名 -> 像素
    specs = {
        "AppIcon-20@2x": 40, "AppIcon-20@3x": 60,
        "AppIcon-29@2x": 58, "AppIcon-29@3x": 87,
        "AppIcon-40@2x": 80, "AppIcon-40@3x": 120,
        "AppIcon-60@2x": 120, "AppIcon-60@3x": 180,
        "AppIcon-76": 76, "AppIcon-76@2x": 152,
        "AppIcon-83.5@2x": 167,
        "AppIcon-1024": 1024,
    }
    for name, px in specs.items():
        fit(master, (px, px)).save(os.path.join(d, name + ".png"), optimize=True)
    # 兼容旧命名
    fit(master, (1024, 1024)).save(os.path.join(d, "icon-1024.png"), optimize=True)
    print("  iOS  :", len(specs) + 1, "files")


def build_pwa(master):
    d = ensure(os.path.join(OUT, "pwa"))
    for px in (32, 64, 120, 152, 167, 180, 192, 256, 384, 512):
        fit(master, (px, px)).save(os.path.join(d, "icon-%d.png" % px), optimize=True)
    # maskable：主体缩到 80% 安全区，白底
    canvas = Image.new("RGB", (1024, 1024), (250, 250, 252))
    paste_center(canvas, master, 0.80)
    fit(canvas, (512, 512)).save(os.path.join(d, "maskable-512.png"), optimize=True)
    print("  PWA  : 11 files")


# ---------------------------------------------------------------- Windows
def build_windows(master):
    d = ensure(os.path.join(OUT, "win"))
    sizes = [16, 24, 32, 48, 64, 128, 256]
    ico_src = []
    for px in sizes:
        img = fit(master, (px, px)).convert("RGBA")
        ico_src.append(img)
        img.save(os.path.join(d, "icon-%d.png" % px), optimize=True)
    ico_src[-1].save(os.path.join(d, "icon.ico"), format="ICO",
                     sizes=[(s, s) for s in sizes])
    # 安装包/任务栏大图
    fit(master, (512, 512)).save(os.path.join(d, "icon-512.png"), optimize=True)
    print("  Win  : icon.ico +", len(sizes) + 1, "png")


# ---------------------------------------------------------------- macOS
def build_mac(im, alpha=None):
    """macOS 图标：白色圆角底板 + 品牌原图（不做透明抠图，避免高光误判）。"""
    d = ensure(os.path.join(OUT, "mac"))
    S = 1024
    g = np.linspace(0, 1, S)[:, None, None]
    top = np.array([252, 252, 253], dtype=float)[None, None, :]
    bot = np.array([244, 245, 248], dtype=float)[None, None, :]
    arr = np.broadcast_to(top * (1 - g) + bot * g, (S, S, 3))
    plate = Image.fromarray(arr.astype(np.uint8), "RGB")

    # 主体（手表+文字）占画布约 74%，符合 Apple 观感
    art = fit(im, (S, S)).convert("RGB")
    inner = plate.copy()
    inner.paste(art, (0, 0))

    radius = int(S * 0.2237)
    mask = rounded_mask((S, S), radius)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    canvas.paste(inner, (0, 0), mask)

    # 柔和投影
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh = Image.new("L", (S, S), 0)
    ImageDraw.Draw(sh).rounded_rectangle((S * 0.06, S * 0.08, S * 0.94, S * 0.96),
                                         radius=radius * 0.8, fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    shadow.putalpha(sh)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.alpha_composite(shadow)
    out.alpha_composite(canvas)
    out.save(os.path.join(d, "icon.png"), optimize=True)
    out.save(os.path.join(d, "icon.icns"), format="ICNS")
    for px in (16, 32, 64, 128, 256, 512):
        fit(out, (px, px)).save(os.path.join(d, "icon-%d.png" % px), optimize=True)
    print("  macOS: icon.icns + icon.png + 6 png")


# ---------------------------------------------------------------- Android
def build_android(im, alpha=None):
    """Android 自适应图标：前景=品牌原图（带底色，居中内缩），背景=同款浅底。"""
    d = ensure(os.path.join(OUT, "android"))
    S = 512

    # 背景：与原图一致的极浅渐变
    g = np.linspace(0, 1, S)[:, None, None]
    top = np.array([252, 252, 253], dtype=float)[None, None, :]
    bot = np.array([240, 243, 248], dtype=float)[None, None, :]
    arr = np.broadcast_to(top * (1 - g) + bot * g, (S, S, 3))
    bg = Image.fromarray(arr.astype(np.uint8), "RGB")
    bg.save(os.path.join(d, "bg.png"), optimize=True)

    # 前景：铺满与背景同款底色（避免系统裁切后出现方块边界），主体缩到 75% 居中
    fg = bg.convert("RGBA")
    art = fit(im, (int(S * 0.75), int(S * 0.75))).convert("RGBA")
    fg.paste(art, ((S - art.size[0]) // 2, (S - art.size[1]) // 2))
    fg.save(os.path.join(d, "fg.png"), optimize=True)

    # 合成预览（圆形裁切）
    prev = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    prev.paste(bg, (0, 0))
    prev.alpha_composite(fg)
    cm = Image.new("L", (S, S), 0)
    ImageDraw.Draw(cm).ellipse((0, 0, S - 1, S - 1), fill=255)
    prev.putalpha(cm)
    prev.save(os.path.join(d, "adaptive-preview.png"), optimize=True)

    # 传统 mipmap 图标：满幅圆角
    master = fit(im, (512, 512)).convert("RGBA")
    master.putalpha(rounded_mask((512, 512), 96))
    for name, px in (("mipmap-mdpi", 48), ("mipmap-hdpi", 72), ("mipmap-xhdpi", 96),
                     ("mipmap-xxhdpi", 144), ("mipmap-xxxhdpi", 192)):
        sub = ensure(os.path.join(d, name))
        fit(master, (px, px)).save(os.path.join(sub, "ic_launcher.png"), optimize=True)
        fit(master, (px, px)).save(os.path.join(sub, "ic_launcher_round.png"), optimize=True)
    print("  Andr : fg/bg/preview + 5 mipmap dirs")


def install():
    """把生成的图标安装到各平台工程目录。"""
    jobs = [
        ("win/icon.ico", "desktop/build/icon.ico"),
        ("win/icon-256.png", "desktop/build/icon-256.png"),
        ("mac/icon.icns", "desktop/build/icon.icns"),
        ("mac/icon.png", "desktop/build/icon.png"),
        ("ios/AppIcon-1024.png",
         "ios/WatchForge/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"),
        ("android/fg.png", "android/app/src/main/res/drawable-nodpi/ic_launcher_foreground.png"),
        ("android/bg.png", "android/app/src/main/res/drawable-nodpi/ic_launcher_background.png"),
    ]
    for name in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        for f in ("ic_launcher.png", "ic_launcher_round.png"):
            jobs.append(("android/mipmap-%s/%s" % (name, f),
                         "android/app/src/main/res/mipmap-%s/%s" % (name, f)))

    n = 0
    for src, dst in jobs:
        s = os.path.join(OUT, src)
        d = os.path.join(ROOT, dst)
        if not os.path.exists(s):
            continue
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
        n += 1
    print("  install:", n, "files ->", os.path.abspath(ROOT))


def main():
    print("WatchForge icon builder")
    print("  source:", SRC)
    ensure(OUT)
    im = load()
    print("  size  :", im.size)
    alpha = subject_alpha(im)
    master = build_master(im)
    master.save(os.path.join(OUT, "master-1024.png"), optimize=True)
    build_ios(master)
    build_pwa(master)
    build_windows(master)
    build_mac(im, alpha)
    build_android(im, alpha)
    install()
    print("done ->", os.path.abspath(OUT))


if __name__ == "__main__":
    main()

# 仓库迁移至 13702897144/STEIXUAN（2026-12-14）
