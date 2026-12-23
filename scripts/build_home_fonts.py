#!/usr/bin/env python3
"""첫 페이지(견우와 직녀 테마) 글꼴을 index.html·assets/home.js에 나오는 글자만 남겨 assets/fonts/에 만든다.

첫 페이지 문구를 바꾸면 다시 실행한다. 빠진 글자는 시스템 글꼴로 보인다.
Pretendard는 OFL Reserved Font Name이라 줄인 파일의 이름을 "Ojakgyo Body"로 바꾼다.

  python3 scripts/build_home_fonts.py --fonts <Jua-Regular.ttf·Pretendard-*.otf·OFL-*.txt 폴더>
필요한 것: fonttools, brotli
"""
import argparse
import shutil
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "fonts"
FACES = [("Jua-Regular.ttf", "jua", None), ("Pretendard-Regular.otf", "body-400", "Regular"),
         ("Pretendard-Bold.otf", "body-700", "Bold"), ("Pretendard-ExtraBold.otf", "body-800", "ExtraBold")]


def rename(font, style):
    keep = {0, 13, 14}
    table = font["name"]
    table.names = [n for n in table.names if n.nameID in keep]
    full = f"Ojakgyo Body {style}"
    for name_id, value in ((1, "Ojakgyo Body"), (2, style), (3, full), (4, full), (6, full.replace(" ", ""))):
        table.setName(value, name_id, 3, 1, 0x409)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames = [full.replace(" ", "")]
        top = cff.topDictIndex[0]
        top.FullName, top.FamilyName = full, "Ojakgyo Body"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", type=Path, required=True)
    src = ap.parse_args().fonts
    chars = set("".join((ROOT / p).read_text() for p in ("index.html", "assets/home.js"))) | {chr(c) for c in range(0x20, 0x7F)}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, out, style in FACES:
        opt = subset.Options()
        opt.layout_features = ["kern", "tnum", "liga", "calt", "ccmp"]
        opt.name_IDs = ["*"]
        opt.hinting = False
        font = TTFont(src / name)
        sub = subset.Subsetter(opt)
        sub.populate(unicodes=[ord(c) for c in chars])
        sub.subset(font)
        if style:
            rename(font, style)
        font.flavor = "woff2"
        path = OUT / f"{out}.woff2"
        font.save(path)
        print(path.name, path.stat().st_size)
    for lic in ("OFL-Jua.txt", "OFL-Pretendard.txt"):
        shutil.copyfile(src / lic, OUT / lic)


main()
