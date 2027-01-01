---
name: sand3d-index
description: 查找“用代码写成”的 3D 模型（Sandflow 的 sand3d 项目，六个 Hugging Face 数据集共 116,151 个对象：日常物品、CAD/机械零件、可动关节模型、工业/仓储/医疗物件、植物与自然物）。查询离线 SQLite/FTS5 索引，按中英文关键词、数据集、family、关节数、USD 大小、来源许可过滤，查看标题/来源/许可/逐对象署名，并按需下载 OpenUSD 文件或取回生成该模型的 Python 源码。用户提到 sand3d、代码建模、程序化 3D 模型、可动/铰接 3D 模型、3D 素材索引、Objaverse/CAD/SimReady 衍生模型、家具/工具/车辆/灯具/植物/岩石时使用。
---

# sand3d 离线索引（116,151 个代码生成的 3D 模型）

> 想在 sand3d 的六个数据集里找 3D 模型时先查本库。它 **不是模型文件仓库**：只含元数据索引，`get` 按需下载单个 OpenUSD 文件，`program` 取回生成该模型的 Python 源码。这些大多是程序重建的基础/中低模，适合白盒占位、基础造型和可动结构，不是高模扫描。

## 仓库资产

| 项 | 路径 / 值 |
|---|---|
| 离线索引 | `sand3d.db`（SQLite + FTS5，116,151 个对象） |
| 统计 | `stats.json` |
| CLI | `skill/scripts/sand3d_index.py`（仅 Python 标准库） |
| 重建脚本 | `tools/build_index.py`（下载元数据列，需 `pyarrow` + `requests`） |
| 许可文件 | `licenses/CC-BY-4.0.txt`、`licenses/Apache-2.0.txt` |

**六个数据集**（来源：Sandflow 的 Hugging Face 数据集，顶层 CC BY 4.0；每个对象还带自己的 `source_license` 与 `attribution`）：

| 数据集 | 对象数 | 一句话定位 |
|---|---:|---|
| `sand3d-objaverse` | 66,887 | 日常万物，品类最杂；标题来自 `attribution` 里的原标题，`family` 是粗分类 |
| `sand3d-cad` | 24,495 | Zero-To-CAD / CADFS 机械 CAD 零件；没有自然语言标题，`family` 是数字 |
| `sand3d-articraft` | 9,209 | 可动/铰接模型（9,139 个带关节）；`family`、`entry` 都是可读英文名 |
| `sand3d-simready` | 2,334 | NVIDIA SimReady 资产的代码重写版；工程/仓储/医疗/餐厨物件 |
| `sand3d-automate` | 3,169 | AutoMate 机械装配（872 个装配 + 2,297 个零件）；`family` 为空，用 `entry` 和 ID |
| `sand3d-nature` | 10,057 | 程序化植物、树、岩石、地形、水景、冰雪、珊瑚、真菌等；带 `prompt`、`domain`、`subject`、`style` |

## 菜名速查：想找什么，先看哪个库

### 日常物品、家具、工具、车辆、建筑 → `sand3d-objaverse`（66,887，29 个 family）

- 家具 4,252 · 工业/机械 4,141 · 电子 4,138 · 手动工具 4,136 · 容器 4,133 · 餐具 4,129 · 车辆 4,125 · 建筑构件 4,042 · 灯具 3,975 · 建筑 2,862 · 武器/盔甲 2,840 · 飞行器/航天 2,819 · 食品饮料 2,464 · 包装 2,253 · 紧固件/五金 2,109 · 玩具/游戏 1,730 · 园林/户外 1,721 · 水运 1,635。
- 能搜到的菜名：床、沙发、脚凳、扫帚、锤子、电钻、杯子、水果篮、筷子、蒸汽机、机器人、皮卡、火车转向架、NASA 记忆合金车轮、电话亭、路灯、穹顶、大教堂布局、投石机、火炮、NASA 火箭、热气球、玉米、菠萝、香水、保温杯、火柴盒、公交站、足球门、非洲鼓、尤克里里……
- 有明确物品名时优先来这里，例如 `search "washing machine" --dataset objaverse`。

### 能开合、能转动、带铰链/抽屉/滑轨 → `sand3d-articraft`（9,209，9,139 个带关节，238 个 family）

- 台灯 86 · 抽油烟机 82 · 带抽屉书桌 81 · 抽屉柜 76 · 炉灶 75 · 吸顶灯 73 · 伸缩梯 72 · 落地灯 71 · 相机镜头 66 · 搅拌机 66 · 台钻倾角台 65 · 画架 64 · 道闸 63 · 影棚聚光灯 62 · 遥控器 62；还有直线滑台、转轴模块、单轴滑台等机构件。
- 要"动起来"的结构先来这里：`search lamp --dataset articraft --with-joints`。

### 仓储、工程、医疗、餐厨、商用物件 → `sand3d-simready`（2,334，32 个 family）

- 包装 397 · 食品饮料 309 · 容器 271 · 手动工具 183 · 车辆 165 · 机械 150 · 医疗/个护 127 · 餐具 120 · 炊具 89 · 家具 86 · 文具 60 · 电子 53 · 紧固件 48 · 建筑构件 37 · 灯具 36 · 纺织陈设 28 · 标识 26。
- 例子：玻璃瓶、陶瓶、威士忌酒瓶、玉米、纸杯蛋糕、扰流板、转向齿轮箱、格栅、悬挂支柱、拔轮器、长嘴钳、进气歧管、空压软管卷盘、鼻导管、PPE 手套、输液架、水壶、办公椅、图钉、金属笔、键盘、延长线、防滑告示牌……
- 例：`search kettle --dataset simready`、`search glove --dataset simready`。

### 机械机构、装配、单个零件 → `sand3d-automate`（3,169；`config=default` 872 个装配 + `config=parts` 2,297 个零件）

- 可调导轨组件、柜体钣金件布局、修枝剪、台式砂轮机、推拉门、面霜罐、眼镜、六角螺栓螺母、齿轮减速器、折叠桌、剪刀、轴承座、弯管接头、双轮、折叠支撑臂、台钻、滑板组件、XY 龙门、直线滑台、四连杆、折叠屏风、铰接链条、皮带张紧导轮、可调货架、铰链仓、伸缩探针、滚筒筛……
- 例：`search "pruning shears" --dataset automate --source-license CC0`；找零件可加 `--family` 或直接用 `entry` 名称（如 `mounting bracket`、`hinge pin`）。

### 植物、树、花、岩石、地形、水景、冰雪、真菌 → `sand3d-nature`（10,057，200 个 family）

- 人造物+植物 1,649 · 工艺自然物 1,129 · 草本花卉 730 · 户外道具 647 · 岩石/矿物/水晶 644 · 树 560 · 果蔬种子 557 · 其他植物 468 · 地形地貌 464 · 灌木树篱 429 · 植物部位 400 · 水景 337 · 冰雪 288 · 藻类/珊瑚 283 · 真菌 277。
- 例子：铁线蕨、狐尾蕨、肉桂蕨、玫瑰、蛇瓜藤、浮萍、浮石、冰斗谷、磨坊水闸、丝带蝴蝶结花环、仙人掌、苔藓、被植物覆盖的搅拌机、吊床椅、羽状芦苇草……每个都带 prompt 和 low-poly / realistic 风格标签。
- 例：`search fern --dataset nature`、`search "low-poly cactus" --dataset nature`。

### 机械 CAD 零件 → `sand3d-cad`（24,495：Zero-To-CAD 16,766 + CADFS 7,729）

- 没有自然语言标题，`family` 是数字，`entry` 为空；只能按 `--max-usda-mb`、`--min-fscore`、`--json` 或 ID 浏览，再 `program` 取源码看里面是什么。平均 USD 只有 0.1 MB。
- 例：`search --dataset cad --max-usda-mb 2 --limit 20`。

### 一条路由总结

| 想找 | 先查 |
|---|---|
| 椅子、杯子、锤子、汽车、火箭、电话亭…… | `objaverse` |
| 任何能开合/转动/带关节的 | `articraft`（必要时 `--with-joints`） |
| 工业、仓储、医疗、消防、商用、餐厨 | `simready` |
| 机构、装配、钣金、单个机械零件 | `automate` |
| 植物、树、花、岩石、地形、水、冰、真菌 | `nature` |
| 纯机械 CAD | `cad` |
| 不确定 | 先不带 `--dataset` 全局搜；结果太杂再按上表收窄 |

## 最快用法

```powershell
$env:PYTHONUTF8='1'
$CLI = 'skill/scripts/sand3d_index.py'

python $CLI stats
python $CLI search "washing machine" --limit 5
python $CLI search 椅子 --with-joints
python $CLI search lamp --dataset articraft --with-joints
python $CLI search fern --dataset nature --limit 5
python $CLI search --dataset cad --max-usda-mb 2 --limit 5
python $CLI search "curved pruning shears" --source-license CC0 --dataset automate
python $CLI show simready-measurement_ruler_speedsquare_a02
python $CLI get simready-measurement_ruler_speedsquare_a02 --dest sand3d-downloads
python $CLI program simready-measurement_ruler_speedsquare_a02 --dest sand3d-downloads
```

`search` 支持 `--dataset`（objaverse / cad / articraft / simready / automate / nature）、`--source`、`--family`、`--source-license`（CC-BY / CC0 / Apache）、`--with-joints`、`--min-joints`、`--min-fscore`、`--max-usda-mb`、`--limit`（0 = 全部）、`--json`。中文别名覆盖常见物品/家具/工具/车辆/植物等；英文关键词命中更稳。

- **`show <id>`**：完整元数据 + 许可 + 逐对象 `attribution` + HF/USDA 链接。
- **`get <id>`**：从 Hugging Face 下载该对象的 `.usda` 文件（默认 `./sand3d-downloads/`，可用 `--dest`；校验 `usda_sha256`；`--dry-run` 只打印 URL）。
- **`program <id>`**：通过 HF datasets-server 取回生成该对象的 Python 源码，存成 `.py`（或 `--stdout` 直接看）。
- 索引查找顺序：`$SAND3D_INDEX_DB` → `./sand3d.db` → 仓库根 `sand3d.db`。离开仓库使用本 skill 时，把 `SAND3D_INDEX_DB` 指到 `sand3d.db`。

## 选型提示

- **先按菜名定数据集再搜**：Objaverse 有标题/作者，适合按物品名找；Nature 有完整 prompt，适合按自然描述找；Articraft/SimReady/AutoMate 的 `entry` 可直接当名字搜；CAD 缺少自然语言标题，建议按 `--dataset cad` + `--max-usda-mb`/`--family` 浏览，或直接用 ID。
- **可动模型**：`--with-joints` 或 `--min-joints 1`；`show` 里的 `n_joints` 是关节数。
- **质量/规模**：`f_score` 是重建程序与源模型形状的接近度（CAD/Objaverse/Articraft/SimReady/AutoMate）；Nature 没有 `f_score`，看 `semantic_score` 和 `triangles`。`--max-usda-mb` 控制下载体积。平均 USD 体积：CAD 0.1 MB、AutoMate 0.4 MB、Articraft 0.9 MB、SimReady 2.0 MB、Objaverse 2.7 MB、Nature 19.3 MB——它们大多是程序重建的基础/中低模，不是高模扫描。
- **许可**：`source_license` 是对象来源的许可（CC-BY-4.0 / Apache-2.0 / CC0-1.0；Nature 为空），数据集本身的 `license` 是 CC-BY-4.0。可以用 `--source-license CC0` 找上游为 CC0 的对象（AutoMate 3,169 个 + 612 个 Objaverse 对象），但 sand3d 的重写层仍按 CC BY 4.0 发布——复用时请保留 `attribution` 与许可说明。
- **拿到模型**：`get` 给的是 OpenUSD（`.usda`），适合 Omniverse / Isaac / USD 管线或 Blender 导入；要在 Godot / Unreal / Three.js 里用 GLB，需要 `program` 取回源码，安装 sand3d（Python 3.13 或 3.11 + `bpy`）后 `s3d.export(obj, "x.glb")`。本索引不直接提供 GLB。

## 来源与许可

- **sand3d 库**：<https://github.com/Sandflow-ai/sand3d>，Apache-2.0（许可全文见 `licenses/Apache-2.0.txt`）。
- **数据**：Hugging Face `Sandflow/sand3d-objaverse`、`sand3d-cad`、`sand3d-articraft`、`sand3d-simready`、`sand3d-automate`、`sand3d-nature`，CC BY 4.0（`licenses/CC-BY-4.0.txt`）。
- 上游来源：Objaverse（逐对象 CC-BY-4.0 / CC0-1.0）、Zero-To-CAD（Apache-2.0）、CADFS（CC-BY-4.0）、Articraft（CC-BY-4.0，“Articraft Data, Matt Zhou et al.”）、NVIDIA SimReady（CC-BY-4.0）、AutoMate（CC0-1.0，Dryad doi:10.5061/dryad.2547d7wvw）、Nature（Sandflow 原创，CC-BY-4.0）。
- 每个对象的原始署名完整保存在数据库的 `attribution` 列；`show` 会打印它。本仓库只含元数据与索引，不含模型、渲染图或程序源码本体。
