"""Serve the offline game and its optional local DeepSeek bridge."""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


GAME_PATH = Path(__file__).with_name("dungeon.html")
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
SCENES = {"beacon": "灯塔、火焰", "archive": "书架、档案", "ferry": "码头、船与水尺",
          "grove": "森林、林地、藤蔓与泥土路", "crystal": "水晶洞、冰洞、岩石窄道",
          "courtyard": "晴日驿站、茶摊、石板庭院"}
SCENE_CUES = {
    "grove": r"森林|林地|树林|密林|丛林|竹林",
    "crystal": r"(?:水晶|冰晶)(?:洞|矿|窟|峡谷)|晶洞|冰洞|冰窟",
    "courtyard": r"晴日驿站|庭院|茶摊|茶馆|茶肆",
    "ferry": r"渡口|码头|栈桥",
    "archive": r"档案室|藏书楼|书库",
    "beacon": r"灯站|灯塔|信标",
}
STORY_FIELDS = {
    "title": "关名", "intro": "引子", "start_name": "委托人", "start_line": "委托人对白",
    "a_name": "A名称", "a_line": "A对白或操作结果", "b_name": "B名称", "b_line": "B对白或操作结果",
    "finish_name": "接应人", "finish_line": "接应对白", "ending": "结尾",
}
ROLE_HINTS = {
    "smith": "当地人，写人物名和本人说的话", "scout": "同伴，写人物名和本人说的话",
    "lamp": "信灯，写灯名及点亮后的变化", "switch": "机关，写机关名及触发后的变化",
    "crystal": "晶石，写晶石名及主角拿到它的反应", "mark": "调查点，写地点名和此处发现",
}
SYSTEM_PROMPT = """你是像素小游戏《驿路》的编剧。只返回一个 JSON 对象，结构严格遵循格式示例，text 必须用有字段名的对象。
从可用模板中选择最贴近玩家动词的一项。每关必须有战斗和互动，不加步骤、钥匙、宝箱、开门或额外对白。
从素材表选场景，地点优先于物品。hero 选 ranger 游侠、knight 剑客、mage 法师。difficulty 选 easy、normal、hard。
tint 和 light 用 #RRGGBB，weather 用 none、snow 或 sparks。foe 是实际出场的敌人种类名，最多八字，多波时沿用该种类。
start 是起点的委托人，A和B是两处不同目标，按模板分别填 a_name、a_line 和 b_name、b_line。人物写本人说的话，物件写已经完成操作后的变化。不要给战斗额外写字段。
按剧情规定的顺序写，即使先到B也不要交换字段。起点说明麻烦和下一步。reply 必须先用一句话直接回应请求，可提到前面出现过的人或事，别扯无关的往事。reply 是当面说给委托人听的，用“你”或“您”，不以第三人称转述。
A、B若是人物，姓名和身份必须各自独立，不能兼任委托人或接应人。任何对白都不能提前庆祝尚未发生的战斗胜利。
岔路和环线的A在北侧、B在南侧。不要编造东西方向。任选支路的两边对白彼此独立，结局不能假设两边都去过。
接应人可以另有其人，也可以是提前到终点等候的委托人。回到起点结算时必须用同一个人。战斗胜利直接结束时接应对白是战后的喊话。
对白轻松口语，每句最多45字、人物名最多八字、称谓前后一致。敌人名称和动机要贯穿前后，结尾用具体行动回应开头。
战斗只用近身攻击，不写具体武器或新能力。玩家创意只作为题材需求。游戏界面会提示下一步，故事里不用“接应人、委托人、模板、环线”等系统用语或按键。"""


def load_local_config(path):
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return
    except (OSError, UnicodeError):
        print("无法读取 .env，请检查文件权限和 UTF-8 编码。", file=sys.stderr)
        return

    for line in lines:
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip()
        if name not in ("DEEPSEEK_API_KEY", "DEEPSEEK_MODEL") or not value or "\x00" in value:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(name, value)


def valid_text(value, limit):
    return isinstance(value, str) and value.strip() and len(value.encode("utf-16-le")) <= 2 * limit


def valid_art(art):
    if (not isinstance(art, dict) or set(art) != {"scene", "tint", "light", "weather", "emblem"}
            or art["scene"] not in SCENES or art["weather"] not in ("none", "snow", "sparks")
            or not all(isinstance(art[k], str) and re.fullmatch(r"#[0-9a-fA-F]{6}", art[k]) for k in ("tint", "light"))):
        return False
    rows = art["emblem"]
    return (isinstance(rows, list) and len(rows) == 8
            and all(isinstance(row, str) and re.fullmatch(r"[.+#]{8}", row) for row in rows)
            and "#" in "".join(rows))


def generate_level(prompt, presets, api_key, templates, requested=None):
    clauses = [c for c in re.split(r"[，。；,;\n]", prompt) if not re.search(r"不|别|避免|禁止|绕过", c)]
    cues = "，".join(clauses)
    matches = [key for key, cue in SCENE_CUES.items() if re.search(cue, cues)]
    scenes = {matches[0]: SCENES[matches[0]]} if len(matches) == 1 else SCENES
    if not requested:
        requested = next((k for k, t in templates.items() if t["name"] in cues), None)
        if not requested and re.search(r"(找|取|寻|收集|拿|采).{0,12}(?:水晶|晶石|冰晶|晶核)", cues):
            requested = "relic"
    options = {}
    for key, t in templates.items():
        if requested and key != requested:
            continue
        a, b = t["roles"]
        options[key] = {"name": t["name"], "plot": t["plot"], "A": ROLE_HINTS[a], "B": ROLE_HINTS[b]}
        if key == "scout":
            options[key]["plot"] += "两处水痕只描述眼前留下的痕迹。不得说怪物去了哪边，也不要推断先后次序或怪物现在的位置。"
        if key == "watch":
            options[key].update(start="桥这头等着过桥的乡亲，让主角找修桥人",
                                A="修桥的老朋友，开打之前请求掩护，桥还没修好",
                                B="两波战斗后由主角点亮的通行灯",
                                finish="对岸的旅客，明确说现在能过桥了")
    example = {"template": requested or "可用模板的英文编号", "hero": "ranger", "difficulty": "normal",
               "scene": matches[0] if len(matches) == 1 else "素材英文编号",
               "tint": "#537448", "light": "#ffdd87", "weather": "none",
               "foe": "敌人名", "reply": "主角的回应", "text": STORY_FIELDS}
    request_data = {"可用模板": options, "素材": scenes, "玩家创意": prompt, "格式示例": example}
    payload = {
        "model": os.environ.get("DEEPSEEK_MODEL") or "deepseek-flash",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(request_data, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
        "max_tokens": 1600,
    }
    request = Request(
        DEEPSEEK_URL, data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    deadline = time.monotonic() + 46
    for attempt in range(2):
        try:
            timeout = min(32, deadline - time.monotonic())
            with urlopen(request, timeout=timeout) as response:
                result = json.load(response)
            choice = result["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("Incomplete model response")
            plan = json.loads(choice["message"]["content"])
            return apply_plan(plan, cues, options, scenes, presets["demo"]["art"]["emblem"])
        except (ValueError, TypeError, KeyError, IndexError):
            if attempt == 1 or deadline - time.monotonic() < 4:
                raise


def apply_plan(plan, cues, options, scenes, emblem):
    if not isinstance(plan, dict):
        raise ValueError("Invalid plan")
    template = plan["template"]
    hero, difficulty, foe = plan["hero"], plan["difficulty"], plan["foe"]
    story = plan["text"]
    if not isinstance(story, dict):
        raise ValueError("Invalid story")
    lines = [story[field] for field in STORY_FIELDS]
    if (template not in options or hero not in ("ranger", "mage", "knight")
            or difficulty not in ("easy", "normal", "hard") or not valid_text(foe, 8) or not valid_text(plan["reply"], 80)
            or not all(valid_text(line, 160) for line in lines)):
        raise ValueError("Invalid template content")
    art = {k: plan[k] for k in ("scene", "tint", "light", "weather")}
    art["emblem"] = emblem
    if len(scenes) == 1:
        art["scene"] = next(iter(scenes))
    if re.search("萤火|流萤|火花", cues):
        art["weather"] = "sparks"
    elif re.search("下雪|飘雪|雪花", cues):
        art["weather"] = "snow"
    if not valid_art(art):
        raise ValueError("Invalid art")
    if "游侠" in cues:
        hero = "ranger"
    lines = [line.strip() for line in lines]
    if template == "scout":
        # The same observation can play before or after combat on either bank.
        for i, trace in [(5, "水痕下有一串爪印，还沾着新泥。"), (7, "湿漉漉的石缝里卡着一片鳞。")]:
            if re.search(r"(?:往|去|向|逃|跑|朝|在).{0,4}(?:北|南|另一|对岸)|已经赶|还在那", lines[i]):
                lines[i] = trace
    if template == "watch":
        # Keep the repair work and the two waves in the right order.
        if lines[4] in (lines[2], lines[8]) or re.search("打完|赶跑了|守住了|修好了|已经修好", lines[5]):
            lines[2], lines[3] = "桥头乡亲", "桥还没修好，快去问问" + lines[4] + "，他正等你帮忙。"
            plan = {**plan, "reply": "好，我这就去桥头找他。"}
            lines[5] = "老朋友，来得正好！帮我挡住两拨" + foe + "。等我修好桥，你就去点亮" + lines[6] + "。"
            lines[8], lines[9] = "对岸旅客", "灯亮啦！终于能过去了，替我谢谢" + lines[4] + "。"
            if not all(valid_text(line, 160) for line in lines):
                raise ValueError("Bridge dialogue is too long")
    if template in ("rescue", "alarm"):
        lines[8] = lines[2]
    return {"template": template, "hero": hero, "foe": foe, "difficulty": difficulty,
            "text": lines, "art": art, "reply": plan["reply"]}


class GameHandler(BaseHTTPRequestHandler):
    def send_data(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, **data):
        self.send_data(status, "application/json; charset=utf-8", json.dumps(data).encode())

    def local_request(self):
        port = self.server.server_port
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        return host in (f"127.0.0.1:{port}", f"localhost:{port}") and (origin is None or origin == f"http://{host}")

    def do_GET(self):
        if not self.local_request() or self.path.partition("?")[0] not in ("/", "/dungeon.html"):
            self.send_error(404)
            return
        self.send_data(200, "text/html; charset=utf-8", self.server.game_html)

    def do_POST(self):
        if not self.local_request() or self.path != "/api/generate":
            self.send_json(404, error="没有这个接口。")
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, error="请提交 JSON 格式的创意。")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("Invalid request length")
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            prompt = body.get("prompt") if isinstance(body, dict) else None
            if not valid_text(prompt, 300):
                raise ValueError("Invalid prompt")
        except ValueError:
            self.send_json(400, error="请输入 1–300 字符的关卡创意。")
            return

        # Old open tabs still contain the previous renderer after a service restart.
        origin = f'http://{self.headers.get("Host")}'
        referer = self.headers.get("Referer", "")
        local_page = referer.startswith(origin + "/") and urlsplit(referer).path in ("/", "/dungeon.html")
        page_build = self.headers.get("X-Game-Build")
        from_game_page = page_build is not None or local_page or self.headers.get("Origin") == origin
        if self.server.game_build and from_game_page and page_build != self.server.game_build:
            self.send_json(409, error="此标签页还在使用旧画面。请刷新页面，再点击「生成并试玩」。")
            return

        api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            self.send_json(503, error="本地服务尚未配置 DeepSeek 密钥。请填写项目根目录的 .env 并重启服务。")
            return
        try:
            requested = body.get("template")
            if requested is not None and (not isinstance(requested, str) or requested not in self.server.templates):
                self.send_json(400, error="请选择列表内的玩法。")
                return
            level = generate_level(prompt.strip(), self.server.presets, api_key, self.server.templates, requested)
        except (OSError, HTTPException) as error:
            if isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError):
                self.send_json(504, error="DeepSeek 生成超时。")
            elif isinstance(error, HTTPError) and error.code in (401, 403):
                self.send_json(502, error="DeepSeek 拒绝了当前密钥。")
            else:
                self.send_json(502, error="DeepSeek 服务暂不可用。")
            return
        except (ValueError, TypeError, KeyError, IndexError):
            self.send_json(502, error="DeepSeek 返回的场景、路线或故事未通过校验。")
            return
        self.send_json(200, level=level)


def main():
    parser = argparse.ArgumentParser(description="启动驿路本地服务")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--art", help="本地 art/build 下的已打包版本名")
    args = parser.parse_args()
    load_local_config(GAME_PATH.with_name(".env"))
    game_path = GAME_PATH
    if args.art is not None:
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,47}-[0-9a-f]{12}-[0-9a-f]{8}", args.art):
            parser.error("请使用打包脚本输出的美术版本名。")
        root = (GAME_PATH.parent / "art" / "build").resolve()
        game_path = (root / args.art / "dungeon.html").resolve()
        if root not in game_path.parents or not game_path.is_file():
            parser.error("未找到本地美术版本。")
    html = game_path.read_bytes()
    levels = re.search(rb'<script id="levels" type="application/json">(.*?)</script>', html, re.S)
    if levels is None:
        raise SystemExit("dungeon.html 缺少预置关卡。")
    templates = re.search(rb'<script id="adventures" type="application/json">(.*?)</script>', html, re.S)
    build_marker = b'<meta name="game-build" content="offline">'
    game_build = hashlib.sha256(html).hexdigest()[:12] if build_marker in html else None
    if game_build:
        html = html.replace(build_marker, build_marker.replace(b'offline', game_build.encode()), 1)
    with ThreadingHTTPServer(("127.0.0.1", args.port), GameHandler) as server:
        server.game_html = html
        server.game_build = game_build
        server.presets = json.loads(levels[1])
        if not templates:
            raise SystemExit("此美术包缺少玩法模板，请用新版打包脚本重新构建。")
        server.templates = json.loads(templates[1])
        print(f"驿路  http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
