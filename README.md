# 驿路

打开 `dungeon.html` 即可离线试玩 12 个单关故事。每关都包含战斗和互动。启动本地服务后，可让 DeepSeek 根据一句创意选择玩法、搭配美术并写一段新故事。

“驿路”取自陆游诗中的“驿路梨花处处开”，呼应沿路过桥、到驿亭赴约的玩法。晴日驿站是第一套美术主题，《一封请帖》是其中的试玩故事。[诗句出处](https://imgs.app.gaokaozhitongche.com/resource/pdf/paper/202305/20230505021055_B0tsxd.pdf#page=9)

**[历史试玩包与 16 张 PNG](https://github.com/ALEX4VODKA/GameDatas/releases/tag/v1.0.0)** · [美术工作流](art/ART_WORKFLOW.md) · [授权与 AI 制作声明](NOTICE.md) · [原创资产使用声明](ASSETS-LICENSE.md)

**© 2026 ALEX_VODKA** · 代码按 [MIT](LICENSE) 开源。**新增原创资产未经 ALEX_VODKA 事先书面许可禁止商用**，包括随游戏内嵌的新增配乐。已授权资产和第三方素材继续适用原许可，具体范围见 [授权清单](NOTICE.md)。

**[用 6.3 Astra 开始美术专用对话](art/ART_CHAT.md)**。在 GameDatas 工作区新建对话，选择 6.3 Astra，把交接文档中的开场指令和第一套美术主题一起发给它。

解压下载的 ZIP 后双击其中的 `dungeon.html`。每个版本都能离线玩，在线创作需另行启动本地服务。历史包中的《晴日驿站》美术和工作流文档仍按 CC BY 4.0 授权。

| 离线包 | 内容 |
| --- | --- |
| [01-three-stages.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/01-three-stages.zip) | 《失落的信标》《山间来信》《水退以后》三站循环 |
| [02-seventh-lamp.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/02-seventh-lamp.zip) | 《第七盏灯》单关横向滚动版 |
| [03-sunny-inn-first.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/03-sunny-inn-first.zip) | 晴日驿站首个试玩版，开场故事《一封请帖》 |
| [04-sunny-inn.zip](https://github.com/ALEX4VODKA/GameDatas/releases/download/v1.0.0/04-sunny-inn.zip) | 晴日驿站修复版，保留剑柄，额外的武器只在攻击时显示 |

v1.0.0 保存各阶段的前端快照，沿用当时的标题。要生成《驿路》的晴日驿站试玩版，请按[预览与打包步骤](art/ART_WORKFLOW.md)操作。

![晴日驿站的暖色庭院、角色与物品样稿](art/templates/sunny-inn/sheet.png)

## 试玩

打开游戏默认进入「岔路求援」。在页顶选玩法，点「试玩模板」即刻切关。点击「试玩示例」可回到旧版取钥匙的故事，原版为《第七盏灯》，晴日驿站包为《一封请帖》。

方向键或 WASD 移动。靠近黄标按 E 或点击互动，再按 E 继续。青色小点标示自己，红色是敌人。走到敌人相邻格，按方向键面朝它，按空格攻击。按 R 重玩。可选内置 BGM 或本机 MP3。

| 地图 | 可选玩法 | 影响通关的选择和时机 |
| --- | --- | --- |
| 南北岔路 | 岔路求援、两岸夹击、回防营地 | 任选帮手得到强攻或护盾，或分别解救两岸的人，或拉铃后折回营地迎敌。 |
| 环线 | 双闸合流、巡查水痕、晶石镇守、逆序封印 | 两闸都开后横道才浮起。巡查时先看的地点决定另一处遭遇。晶石可用来引敌，也可以先带着它迎战再封印。 |
| 折径 | 折返救援、烽火接力 | 先冲到远端救人，再折回通知同伴。点灯时每到一处都要守住，第二战后直接结算。 |
| 连桥 | 守住桥头、突围会合、擂台试炼 | 守完两波桥面才修通。突围从战斗开始，擂台先选支援再连战两场。 |

## 用一句话创作关卡

在项目根目录的 `.env` 中填写 `DEEPSEEK_API_KEY`。如果没有 `.env`，可以把 `.env.example` 复制为 `.env`。默认模型使用官方标识 `deepseek-flash`，由 DeepSeek 路由到最新的 V4.1 Flash，截至 2026-12-14 对应 DeepSeek-V4.1-Flash-1214。也可在 `.env` 中填写 `DEEPSEEK_MODEL`。终端中的同名环境变量优先。[DeepSeek API 模型说明](https://api-docs.deepseek.com/zh-cn/)

在项目目录运行 `python server.py`，浏览器打开 `http://127.0.0.1:8000`。服务使用 Python 3 标准库，启动时读取 `.env`。修改 `.env` 后重启服务。

默认服务使用根目录的 `dungeon.html`。如需《晴日驿站》，先按[美术工作流](art/ART_WORKFLOW.md)完成构建，再运行打包脚本打印的启动命令。端口可用 `--port` 指定。点击「生成并试玩」会将输入的创意发送至 DeepSeek，请勿输入敏感信息。

在「创作关卡」中保留自动匹配，或指定一个玩法后点击「生成并试玩」。以下两句可用来对比。

> 游侠在森林帮守山人找水晶，用来镇压怪物。

> 在渡口沿环线调查水痕，先看哪边都行，赶走另一边捣乱的河怪。

演示目标为一分钟内可玩，耗时受上游服务影响。模型返回内容校验失败时，服务端在剩余时间允许的情况下最多重试一次。页面等待上限为 52 秒。失败保留原关卡，可重试或点「试玩预置关卡」。切关会取消页面等待。

## 从创意到可玩关卡

1. `POST /api/generate` 接收 `prompt` 与可选的 `template` 编号。手选玩法优先。自动模式识别模板名和寻找晶石的需求，其余交给 DeepSeek 匹配。
2. 服务端读取同一份 HTML 中的 `adventures`。模型只需选模板、角色、敌人名称、难度、场景和配色，填写引子、对白、主角回应与结尾。坐标和通关条件由游戏决定。美术使用预制素材。
3. 浏览器按 `journey-maps` 加载地图，检查路线与互动点。标题栏的本地试玩和创作区的生成选择相互独立。「关卡蓝图」可选，用于复制、修改或重新载入 JSON。旧四房间和单线示例仍可读取，旧探访和勘察存档会按新规则加入战斗。

新模板在 `dungeon.html` 的 `adventures` 里登记。`route` 引用地图，`roles` 对应 A、B 两处的表现，`steps` 是完成顺序，`plot` 写明模型需要遵守的因果和对白限制。调整后可用 [浏览器回归脚本](tools/check_adventures.js) 在游戏页面运行 `await checkAdventures("sluice", 1)`，第二个参数为 0 或 1，选择先走哪一支。脚本会切换当前关卡并重玩。

可在「关卡蓝图」中编辑 `art` 预览配色。

| 字段 | 可用值与效果 |
| --- | --- |
| `scene` | `beacon` 灯站、`archive` 档案室、`ferry` 渡口、`grove` 林地、`crystal` 晶洞。驿站构建还提供 `courtyard` 庭院。场景可与四种路线搭配。 |
| `tint`、`light` | 两个 `#RRGGBB` 颜色，分别用于地砖墙面与灯光高光。 |
| `weather` | `none` 无粒子、`snow` 飘雪、`sparks` 流萤。 |
| `emblem` | 8 个字符串，每行 8 格。点号代表透明，`+` 代表主色，`#` 代表亮色，需至少一格亮色。 |

新增场景时，在 `server.py` 的 `SCENES` 中登记编号与用途，在 `dungeon.html` 的 `scenes`、`drawJourney` 和 `drawSky` 中补名称和绘制逻辑。关卡模板负责碰撞和通行状态，装饰应避开通道。

像素素材来自 [0x72 · 16×16 DungeonTileset II](https://0x72.itch.io/dungeontileset-ii) 和 [Kenney · Tiny Dungeon](https://kenney-assets.itch.io/tiny-dungeon)，均为 CC0。传送符环使用 Kenney 的 `tile_0056.png`。内置音乐为 [Ironchest's Dungeon Loops](https://ironchestgames.itch.io/ironchests-dungeon-music-loops) 中的 Dungeon Loop 001，CC0。关卡布局、剧情和玩法为本项目实现。
