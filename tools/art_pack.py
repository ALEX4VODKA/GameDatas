"""Review a template, then build a versioned offline game from the approved sheet."""

import argparse
import base64
import hashlib
import io
import json
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "art"
ACTORS = ("hero", "guide", "guard", "boss")
ICONS = ("key", "flask", "letter", "sword", "token")
TILES = ("paving", "wall", "gate", "store", "bench", "tea", "bamboo")
COLORS = ("sky", "haze", "water", "wood", "leaf")


def cut(sheet, box, matte, holes=()):
    x, y, w, h = box
    if not all(type(n) is int for n in box) or min(x, y) < 0 or min(w, h) < 1 or x+w > sheet.width or y+h > sheet.height:
        raise ValueError(f"切片越界或尺寸无效 {box}")
    tile = sheet.crop((x, y, x+w, y+h))
    if matte == "opaque":
        return tile.convert("RGB")
    if matte == "white":
        # A keyed sheet may have a nonzero, irregular alpha over the entire white matte.
        red, green, blue = tile.convert("RGB").split()
        minimum = ImageChops.darker(ImageChops.darker(red, green), blue)
        # Follow the dark outline from outside to keep pale highlights inside it.
        mask = minimum.point(lambda n: 255 if n > 136 else 0)
        for seed in [(0, 0), *holes]:
            if mask.getpixel(tuple(seed)) != 255:
                raise ValueError(f"白底取样点无效 {seed}")
            ImageDraw.floodfill(mask, tuple(seed), 127)
        tile.putalpha(mask.point(lambda n: 0 if n == 127 else 255))
    bounds = tile.getchannel("A").getbbox()
    if not bounds or 0 in bounds[:2] or bounds[2] == w or bounds[3] == h:
        raise ValueError(f"角色或图标为空、触边或底色不符，请检查 {box}")
    return tile.crop(bounds)


def template(slug):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", slug):
        raise ValueError("模板名只接受小写英文、数字和短横线")
    folder = ART / "templates" / slug
    layout = json.loads((folder / "layout.json").read_text(encoding="utf-8-sig"))
    if layout["matte"] not in ("white", "alpha") or set(layout["rects"]) != set(ACTORS + ICONS + TILES):
        raise ValueError("检查底色模式和图块名称")
    if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", layout[k]) for k in COLORS):
        raise ValueError("颜色必须使用 #RRGGBB")
    data = (folder / "sheet.png").read_bytes()
    with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
        if image.width * image.height > 24_000_000:
            raise ValueError("模板不得超过 2400 万像素")
        sheet = image.convert("RGBA")
    parts = {}
    for name, box in layout["rects"].items():
        parts[name] = cut(sheet, box, "opaque" if name in TILES else layout["matte"],
                          layout.get("holes", {}).get(name, []))
    # The source sword points left. The existing hand animation expects tip up.
    parts["sword"] = parts["sword"].transpose(Image.Transpose.ROTATE_270)
    digest = hashlib.sha256(data + json.dumps(layout, sort_keys=True).encode()).hexdigest()[:12]
    return layout, parts, digest


def proof(parts, layout):
    board = Image.new("RGB", (1100, 720), "#f8eddb")
    draw = ImageDraw.Draw(board)
    for row, names in enumerate((ACTORS, ICONS, TILES)):
        w = board.width // len(names)
        y = (0, 310, 535)[row]
        h = (310, 225, 150)[row]
        for i, key in enumerate(names):
            x = i*w
            draw.rectangle((x, y, x+w-1, y+h-1), "#ffefd4")
            draw.rectangle((x+w//2, y, x+w-1, y+h-1), "#304547")
            tile = parts[key].copy()
            tile.thumbnail((w-16, h-38), Image.Resampling.NEAREST)
            board.paste(tile, (x+(w-tile.width)//2, y+(h-26-tile.height)//2), tile if tile.mode=="RGBA" else None)
            draw.text((x+8, y+h-21), key, fill="#513427")
    for i, key in enumerate(COLORS):
        draw.rectangle((220*i,685,220*i+219,719), layout[key])
    return board


def embed(html, element, value):
    marker = f'<script id="{element}" type="application/json">'
    if html.count(marker) != 1:
        raise ValueError(f"缺少唯一的 {element} 数据区")
    start = html.index(marker) + len(marker)
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return html[:start] + encoded + html[html.index("</script>", start):]


def build(slug, layout, parts, digest):
    html = (ROOT / "dungeon.html").read_text(encoding="utf-8")
    demo = json.loads((ART / "demo.json").read_text(encoding="utf-8"))
    sprites = json.loads(html.split('<script id="sprites" type="application/json">')[1].split("</script>")[0])
    render = (ART / "courtyard.js").read_text(encoding="utf-8")
    style = (ART / "courtyard.css").read_text(encoding="utf-8")
    if html.count("/* COURTYARD_RENDERER */") != 1:
        raise ValueError("缺少场景渲染入口")
    html = html.replace("/* COURTYARD_RENDERER */", render)
    html = html.replace("</style>", style + "\n</style>", 1)
    html = html.replace("传送符环", "驿路令牌").replace("符环", "令牌")
    html = embed(html, "courtyard", {k: layout[k] for k in ("name", *COLORS)})
    html = embed(html, "levels", {"demo": demo})
    folder = ART / "build"
    folder.mkdir(exist_ok=True)
    files = {}
    for name, image in parts.items():
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        files[name + ".png"] = buf.getvalue()
        sprites["inn_" + name] = base64.b64encode(buf.getvalue()).decode()
    page = embed(html, "sprites", sprites).encode()
    version = hashlib.sha256(page).hexdigest()[:8]
    output = folder / f"{slug}-{digest}-{version}"
    output.mkdir(exist_ok=True)
    # Publish the playable file last. Re-running can complete missing outputs.
    files["dungeon.html"] = page
    for name, data in files.items():
        path = output / name
        if path.exists():
            if path.read_bytes() != data:
                raise ValueError(f"同版本输出已被修改，未覆盖 {name}")
        else:
            with path.open("xb") as dest:
                dest.write(data)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preview", "build"))
    parser.add_argument("slug")
    parser.add_argument("--approved", help="用户确认过的预览指纹")
    args = parser.parse_args()
    layout, parts, digest = template(args.slug)
    review = ART / "reviews" / f"{args.slug}-{digest}.png"
    if args.action == "preview":
        review.parent.mkdir(exist_ok=True)
        proof(parts, layout).save(review)
        print(review)
        print("Review ID:", digest)
    else:
        if args.approved != digest or not review.exists():
            parser.error("先预览并取得用户确认，再传入该版本的 --approved 指纹")
        output = build(args.slug, layout, parts, digest)
        print(output / "dungeon.html")
        print(f"python server.py --art {output.name} --port 8002")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError) as exc:
        raise SystemExit(f"美术包处理失败，{exc}") from exc
