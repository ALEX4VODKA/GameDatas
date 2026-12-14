# 驿路百景

一段横向滚动的像素冒险。打开 `dungeon.html` 就能离线试玩《第七盏灯》。通过本地服务输入需求可以生成一关独立故事。拾取符环后故事完结，选择重玩会保留本关的配置。

“驿路”取自陆游诗中的“驿路梨花处处开”，呼应沿路过桥、到驿亭赴约的玩法。“百景”取自《江南百景图》，呼应沿途的古风场景与市井日常。晴日驿站是第一套美术主题，《一封请帖》是其中的试玩故事。[诗句出处](https://imgs.app.gaokaozhitongche.com/resource/pdf/paper/202305/20230505021055_B0tsxd.pdf#page=9) · [游戏官网](https://wwwcdn.coconut.is/game/jiangnan)

**[历史试玩包与 16 张 PNG](https://github.com/ALEX4VODKA/GameDatas/releases/tag/v1.0.0)** · [美术工作流](art/ART_WORKFLOW.md) · [授权与 AI 制作声明](NOTICE.md)

**[用 6.3 Astra 开始美术专用对话](art/ART_CHAT.md)**。在 GameDatas 工作区新建对话，选择 6.3 Astra，把交接文档中的开场指令和第一套美术主题一起发给它。

解压下载的 ZIP 后双击其中的 `dungeon.html`。每个版本都能离线玩，在线创作需另行启动本地服务。代码与工具采用 MIT，《晴日驿站》美术和工作流文档采用 CC BY 4.0，第三方素材按原授权使用。

| 离线包 | 内容 |
| --- | --- |
| [01-three-stages.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/01-three-stages.zip) | 《失落的信标》《山间来信》《水退以后》三站循环 |
| [02-seventh-lamp.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/02-seventh-lamp.zip) | 《第七盏灯》单关横向滚动版 |
| [03-sunny-inn-first.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/03-sunny-inn-first.zip) | 晴日驿站首个试玩版，开场故事《一封请帖》 |
| [04-sunny-inn.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/04-sunny-inn.zip) | 晴日驿站修复版，保留剑柄，额外的武器只在攻击时显示 |

v1.0.0 保存各阶段的前端快照，沿用当时的标题。当前源码采用《驿路百景》。要生成带新标题的晴日驿站试玩版，请按[预览与打包步骤](art/ART_WORKFLOW.md)操作。

![晴日驿站的暖色庭院、角色与物品样稿](art/templates/sunny-inn/sheet.png)

## 试玩

- 用方向键或 WASD 靠近营地的委托人，按 E 或点击角色接下约定。按 E 或点击「继续」读完对话。按 R 重开。
- 沿石道和木桥向右走，上下调整位置过坡。踩到钥匙后前行开门。靠近守卫，面向它按空格攻击。敌人头顶红色标记表示攻击即将落下。
- 击败守卫，在宝箱旁按 E 取物。继续向右走，在前方挂着同一枚徽记的驿亭找到委托人。交付并确认换装，再去山口击败首领。
- 首领倒下后，走到浅青色箭头标记的符环上，或在旁边按 E 拾取，阅读结局。演示到此结束。
- 点击「播放 BGM」开启内置循环音乐，或选择只在本机播放的 MP3。
- 「关卡蓝图」支持编辑和重载 JSON。保留旧版四房间蓝图的读取能力，演示默认使用滚动路线。

## 用一句话创作关卡

在项目根目录的 `.env` 中填写 `DEEPSEEK_API_KEY`。如果没有 `.env`，可以把 `.env.example` 复制为 `.env`。模型默认使用 `deepseek-flash`，也可在 `.env` 中填写 `DEEPSEEK_MODEL`。如果启动服务的终端已经设置了同名环境变量，则优先使用终端配置。[DeepSeek Chat Completions API](https://api-docs.deepseek.com/api/create-chat-completion/)

在项目目录运行 `python server.py`，浏览器打开 `http://127.0.0.1:8000`。服务使用 Python 3 标准库，启动时读取 `.env`。修改 `.env` 后重启服务。

默认服务使用根目录的《第七盏灯》。如需《晴日驿站》，先按[美术工作流](art/ART_WORKFLOW.md)完成构建，再运行打包脚本打印的启动命令。端口可用 `--port` 指定。点击「生成并试玩」会将输入的创意发送至 DeepSeek，请勿输入敏感信息。

在「创作关卡」输入需求，点击「生成并试玩」。例如可以试试下面这句。

> 绿色森林里有金色萤火。女游侠答应年迈的师父，去找回当年两人一起刻的木笛。走南门，难度普通。

「本次冒险」显示故事、路线、难度和关卡徽记。要保存这一关，复制「关卡蓝图」中的 JSON。即使再次提交同一句创意，模型也可能给出不同的故事。

演示目标为一分钟内可玩。页面显示本次用时，网络和模型响应速度会影响结果。上游连接与读取超时设为 45 秒，网页等待上限为 52 秒。失败保留原关卡，可点击「试玩预置关卡」或重试。切关会取消本次等待。没有密钥也可以离线试玩和加载手动蓝图。

## 从创意到可玩关卡

1. `server.py` 从页面读取示例蓝图，并按“开北门”“走南门”等明确要求筛选路线。北坡先上后下，南岸先下后上，中道起伏较小。各条路线的钥匙、宝箱有普通和深入两组点位。
2. DeepSeek 单次返回路线、点位、难度、主角、委托人、17 项文字和美术配置。按角色配套初始和奖励装备。骑士从短剑换金剑，游侠从匕首换长刀，法师从木杖换宝石杖。可参考[驿站示例蓝图](art/demo.json)编写人物关系和对话。
3. 服务端校验字段，使用本地坐标和战斗数值组装蓝图。浏览器检查位置、重叠、可达性和美术格式，再用 Canvas 绘制。模型不提供脚本或图片地址。

可在蓝图中改 `art` 后点击「加载蓝图」预览。旧蓝图省略 `art` 时沿用原来的 `theme`。

| 字段 | 可用值与效果 |
| --- | --- |
| `scene` | `beacon` 灯站、`archive` 档案室、`ferry` 渡口、`grove` 林地、`crystal` 晶洞。场景可与三条路线自由搭配。 |
| `tint`、`light` | 两个 `#RRGGBB` 颜色，分别用于地砖墙面与灯光高光。 |
| `weather` | `none` 无粒子、`snow` 飘雪、`sparks` 流萤。 |
| `emblem` | 8 个字符串，每行 8 格。点号代表透明，`+` 代表主色，`#` 代表亮色，需至少一格亮色。 |

新增场景时，在 `server.py` 的 `SCENES` 中登记编号与用途，在 `dungeon.html` 的 `scenes` 和 `drawTrail` 中补名称和绘制逻辑。沿用 16×16 网格，装饰避开通道。用手工蓝图先看开局、交付后和重玩三种状态，再从创作入口生成试玩。角色待机、奔跑和武器图像已从现有 0x72 素材包内嵌到页面。

像素素材来自 [0x72 · 16×16 DungeonTileset II](https://0x72.itch.io/dungeontileset-ii) 和 [Kenney · Tiny Dungeon](https://kenney-assets.itch.io/tiny-dungeon)，均为 CC0。传送符环使用 Kenney 的 `tile_0056.png`。内置音乐为 [Ironchest's Dungeon Loops](https://ironchestgames.itch.io/ironchests-dungeon-music-loops) 中的 Dungeon Loop 001，CC0。关卡布局、剧情和玩法为本项目实现。
