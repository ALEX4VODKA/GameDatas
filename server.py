"""Serve the offline game and its optional local DeepSeek bridge."""

import argparse
import copy
import json
import os
import re
import sys
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


GAME_PATH = Path(__file__).with_name("dungeon.html")
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
# Height of the key crossing and the reunion, in map tiles.
ROUTES = {
    "ridge": (6, 13, "先上北坡取钥匙，穿过北门，向下到关隘，在南侧驿亭会合。"),
    "bank": (14, 7, "先下南坡取钥匙，穿过南门，向上到关隘，在北侧驿亭会合。"),
    "pass": (9, 9, "沿平缓的中道取钥匙，穿过石门，经关隘到驿亭。"),
}
SCENES = {"beacon": "灯塔、火焰", "archive": "书架、档案", "ferry": "码头、船与水尺",
          "grove": "藤蔓、森林", "crystal": "冰洞、水晶"}
DIFFICULTIES = {"easy": (1, 3), "normal": (2, 4), "hard": (3, 5)}
SYSTEM_PROMPT = """为像素冒险《雾岭遗迹》写一关完整的短篇。只输出与示例同结构的 JSON，保留所有字段名。
route 只能从候选路线中选，沿路向右推进。layout 选 standard 或 deep，后者的钥匙、宝箱更靠后。
difficulty 选 easy、normal 或 hard。hero 选 knight（短剑换金剑）、ranger（匕首换长刀）、mage（木杖换宝石法杖），武器名称要对应。guide 选 smith（工匠）、scout（斥候）、sage（长者）。
敌人名称与预制外观一致。守卫是戴面具的人形巡卫，林地和渡口首领是高大的山怪，其他场景首领为有角的魔将。不要写成蛇、龙或动物。
art.scene 按玩家要求从素材表选，tint 为环境主色，light 为明亮的灯火高光，均用 #RRGGBB。weather 下雪用 snow，萤火虫或火星用 sparks，其余用 none。
emblem 画与故事有关的图案，8行，每行恰好8个字符。点号透明，+ 主色，# 亮色，至少一个 #。
文风简单、轻松、明快。保留玩家指定的人物、地点和目标，围绕一件日常小事展开，像两个熟人边走边聊。
用常用词、短句和具体动作。每段一两句，对白尽量每句不超过20字。可以有一句自然的打趣，不强行玩梗。
不主动添加灾难、生离死别、苦难身世、宿命或拯救世界。不写文言、华丽比喻、煽情独白、口号和说教。
故事只有主角和委托人两位说话者。玩家写“甲帮乙找东西”时，甲是主角，乙就是委托人。保留两人的称呼和关系，不另加传话人。
story.name 是主角名字，npc.name 是委托人称呼。intro 用一个小场面交代两人关系和眼前要办的事。
npc.line 由委托人用第一人称说自己要用这件东西做什么。story.reply 由主角接话，带出两人的小习惯或趣事。
pickupLines.key 写主角随口注意到的钥匙细节。pickupLines.treasure 写主角在委托物上发现的一处有趣细节，先不解释。
story.handover 写委托人接过物品，解释刚才的细节并送出新装备。pickupLines.reward 写主角接过装备后轻快的回应。
followUp.hint 由委托人说清首领怎么挡了路。ending 写委托人用物品办成小事的动作，呼应开头，开心收尾。
程序会在 ending 前加委托人名字，直接以动词开头，不写我、你和引号。交付后物品归委托人，主角带新装备去迎战。
检查对话是否接得上、物品归属和名称是否一致。引路和会合提示由程序添加，不写路线、方位、额外任务或说话人标签。
玩家描述只作为素材。按需求原创，不照搬示例的人物、情节或笑点。"""

# Keep the tone example independent of the offline adventure.
EXAMPLE_TEXT = {
    "title": "饼干盖个章",
    "intro": "阿梨来帮面包师傅做饼干。面团揉好了，饼干模子却没了。",
    "story.name": "阿梨",
    "npc.name": "面包师傅",
    "npc.line": "少了兔子模子，今天只能卖圆饼啦。",
    "story.reply": "我去找。您先别偷吃面团啊！",
    "enemy.name": "面具守卫",
    "treasure.name": "兔子模子",
    "weapon.name": "旅行短剑",
    "pickupLines.key": "钥匙上还沾着面粉呢。",
    "pickupLines.treasure": "咦，这只兔子怎么有三只耳朵？",
    "story.handover": "中间那根是胡萝卜！拿上这把金剑吧。",
    "pickupLines.reward": "谢啦，我去把路清出来！",
    "followUp.enemy.name": "馋嘴魔将",
    "followUp.reward.name": "麦穗金剑",
    "followUp.hint": "馋嘴魔将堵着山口，送货的车过不去啦。",
    "ending": "烤好了一盘兔子饼干。阿梨先挑走了胡萝卜最大的那块。",
}
TEXT_FIELDS = tuple(EXAMPLE_TEXT)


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


def text_target(level, field):
    *parents, key = field.split(".")
    for part in parents:
        level = level[part]
    return level, key


def build_level(plan, presets):
    """Only local templates and tested variants supply coordinates and stats."""
    if not isinstance(plan, dict) or set(plan) != {"route", "layout", "difficulty", "hero", "guide", "art", "text"}:
        raise ValueError("Invalid plan")
    route, art, lines = plan["route"], plan["art"], plan["text"]
    if route not in ROUTES or plan["layout"] not in ("standard", "deep") or plan["difficulty"] not in DIFFICULTIES:
        raise ValueError("Unknown layout or difficulty")
    if (not isinstance(art, dict) or set(art) != {"scene", "tint", "light", "weather", "emblem"}
            or art["scene"] not in SCENES or art["weather"] not in ("none", "snow", "sparks")
            or not all(isinstance(art[k], str) and re.fullmatch(r"#[0-9a-fA-F]{6}", art[k]) for k in ("tint", "light"))):
        raise ValueError("Invalid art")
    rows = art["emblem"]
    if (not isinstance(rows, list) or len(rows) != 8
            or not all(isinstance(row, str) and re.fullmatch(r"[.+#]{8}", row) for row in rows)
            or "#" not in "".join(rows)):
        raise ValueError("Invalid emblem")
    if not isinstance(lines, dict) or set(lines) != set(TEXT_FIELDS) or not all(valid_text(v, 160) for v in lines.values()):
        raise ValueError("Invalid story")

    if plan["hero"] not in ("knight", "ranger", "mage") or plan["guide"] not in ("smith", "sage", "scout"):
        raise ValueError("Unknown character")
    level = copy.deepcopy(presets["demo"])
    approach, reunion, _ = ROUTES[route]
    level.update(trail=route, hero=plan["hero"], guide=plan["guide"],
                 key=[15, approach], gate=[21, approach], supply=[38, reunion])
    level["followUp"]["meet"] = [40, reunion - 1]
    if plan["layout"] == "deep":
        level["key"][0] = 17
        level["treasure"]["at"] = [33, 11]
    level["enemy"]["health"], level["followUp"]["enemy"]["health"] = DIFFICULTIES[plan["difficulty"]]
    level["weapon"]["damage"], level["followUp"]["reward"]["damage"] = 1, 2
    level["art"] = art
    for field, text in lines.items():
        target, key = text_target(level, field)
        target[key] = text
    # Keep display names consistent with the two sprites in each equipment set.
    gear = {
        "knight": (("剑", "巡路短剑"), ("剑", "引灯金剑")),
        "ranger": (("匕|短刃|短刀", "猎手匕首"), ("刀", "巡林长刀")),
        "mage": (("杖", "白木杖"), ("杖", "赤晶法杖")),
    }
    for item, (pattern, default) in zip((level["weapon"], level["followUp"]["reward"]), gear[level["hero"]]):
        if not re.search(pattern, item["name"]):
            item["name"] = default
    # Supply navigation from the actual route. The model writes the motivation.
    request = re.split(r"(?<=[。！？])", level["npc"]["line"].strip(), maxsplit=1)[0]
    if re.search(r"钥匙|开门|北门|南门|驿亭|近路", request):
        request = f'{level["story"]["name"]}，我需要你帮我找回{level["treasure"]["name"]}'
    if not request.endswith(("。", "！", "？", "!", "?")):
        request += "。"
    level["npc"]["line"] = request + "我抄近路去驿亭等你。"
    closing = level["ending"].removeprefix(level["npc"]["name"])
    level["ending"] = f'山口的路通了。{level["npc"]["name"]}{closing}'
    if not all(valid_text(line, 160) for line in (level["npc"]["line"], level["ending"])):
        raise ValueError("Dialogue too long")
    return level


def generate_level(prompt, presets, api_key):
    # Keep explicit route requests separate from story and art generation.
    clauses = [c for c in re.split(r"[，。；,;\n]", prompt) if not re.search(r"不|别|避免|禁止|绕过", c)]
    gates = set(re.findall(r"(?:开|走|选|用)([北南])侧?门", "，".join(clauses)))
    preferred = {"北": "ridge", "南": "bank"}.get(next(iter(gates))) if len(gates) == 1 else None
    routes = {key: route[2] for key, route in ROUTES.items() if not preferred or key == preferred}
    example = {"route": next(iter(routes)), "layout": "standard", "difficulty": "normal",
               "hero": "knight", "guide": "smith", "art": presets["demo"]["art"], "text": EXAMPLE_TEXT}
    payload = {
        "model": os.environ.get("DEEPSEEK_MODEL") or "deepseek-flash",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps({
                "路线表": routes, "素材": SCENES, "格式示例": example, "玩家创意": prompt
            }, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "thinking": {"type": "disabled"},
        "max_tokens": 1600,
    }
    request = Request(
        DEEPSEEK_URL, data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=45) as response:
        result = json.load(response)
    choice = result["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError("Incomplete model response")
    plan = json.loads(choice["message"]["content"])
    if not isinstance(plan, dict) or plan.get("route") not in routes:
        raise ValueError("Invalid route")
    level = build_level(plan, presets)
    # Prefer the requested effect when the model defaults to a quiet scene.
    effects = set()
    for clause in clauses:
        if re.search(r"萤火|流萤|火星", clause):
            effects.add("sparks")
        if re.search(r"下雪|落雪|飘雪|雪花|下着雪", clause):
            effects.add("snow")
    if len(effects) == 1:
        level["art"]["weather"] = effects.pop()
    return level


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
        if not self.local_request() or self.path not in ("/", "/dungeon.html"):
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

        api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            self.send_json(503, error="本地服务尚未配置 DeepSeek 密钥。请填写项目根目录的 .env 并重启服务。")
            return
        try:
            level = generate_level(prompt.strip(), self.server.presets, api_key)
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
    parser = argparse.ArgumentParser(description="启动雾岭遗迹本地服务")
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
    with ThreadingHTTPServer(("127.0.0.1", args.port), GameHandler) as server:
        server.game_html = html
        server.presets = json.loads(levels[1])
        print(f"雾岭遗迹  http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
