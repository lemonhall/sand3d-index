---
name: sand3d-index
description: 查找“用代码写成”的 3D 模型（Sandflow 的 sand3d 项目，六个 Hugging Face 数据集共 116,151 个对象：日常物品、CAD/机械零件、可动关节模型、植物与自然物）。查询离线 SQLite/FTS5 索引，按中英文关键词、数据集、family、关节数、USD 大小、来源许可过滤，查看标题/来源/许可/逐对象署名，并按需下载 OpenUSD 文件或取回生成该模型的 Python 源码。用户提到 sand3d、代码建模、程序化 3D 模型、可动/铰接 3D 模型、3D 素材索引、Objaverse/CAD/SimReady 衍生模型时使用。
---

# sand3d 离线索引（116,151 个代码生成的 3D 模型）

> 想在 sand3d 的六个数据集里找 3D 模型时先查本库。它 **不是模型文件仓库**：只含元数据索引，`get` 按需下载单个 OpenUSD 文件，`program` 取回生成该模型的 Python 源码。

## 仓库资产

| 项 | 路径 / 值 |
|---|---|
| 离线索引 | `sand3d.db`（SQLite + FTS5，116,151 个对象） |
| 统计 | `stats.json` |
| CLI | `skill/scripts/sand3d_index.py`（仅 Python 标准库） |
| 重建脚本 | `tools/build_index.py`（下载元数据列，需 `pyarrow` + `requests`） |
| 许可文件 | `licenses/CC-BY-4.0.txt`、`licenses/Apache-2.0.txt` |

**六个数据集**（来源：Sandflow 的 Hugging Face 数据集，顶层 CC BY 4.0；每个对象还带自己的 `source_license` 与 `attribution`）：

| 数据集 | 对象数 | 内容 / 搜索特点 |
|---|---:|---|
| `sand3d-objaverse` | 66,887 | 日常物品；`attribution` 里有原标题、作者、Sketchfab 链接；`family` 是粗分类（furniture、hand tool…）；`entry` 是构建函数名 |
| `sand3d-cad` | 24,495 | Zero-To-CAD / CADFS 机械 CAD 零件；`family` 是数字，`entry` 为空，几乎没有自然语言标题 |
| `sand3d-articraft` | 9,209 | 可动/铰接模型（9,139 个带关节）；`family`、`entry` 都是可读的英文名 |
| `sand3d-simready` | 2,334 | NVIDIA SimReady 资产的代码重写版；`family`/`entry` 可读，`attribution` 带 NVIDIA 资产名 |
| `sand3d-automate` | 3,169 | AutoMate 机械装配（872 个组件对象 + 2,297 个零件对象）；`family` 为空，用 `entry` 和 ID |
| `sand3d-nature` | 10,057 | 植物、树、岩石、珊瑚、真菌等；带 `prompt`、`domain`、`subject`、`style`、`semantic_score`、`triangles` |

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

- **先定数据集再搜**：Objaverse 有标题/作者，适合按物品名找；Nature 有完整 prompt，适合按自然描述找；Articraft/SimReady/AutoMate 的 `entry` 可直接当名字搜；CAD 缺少自然语言标题，建议按 `--dataset cad` + `--max-usda-mb`/`--family` 浏览，或直接用 ID。
- **可动模型**：`--with-joints` 或 `--min-joints 1`；`show` 里的 `n_joints` 是关节数。
- **质量/规模**：`f_score` 是重建程序与源模型形状的接近度（CAD/Objaverse/Articraft/SimReady/AutoMate）；Nature 没有 `f_score`，看 `semantic_score` 和 `triangles`。`--max-usda-mb` 控制下载体积。
- **许可**：`source_license` 是对象来源的许可（CC-BY-4.0 / Apache-2.0 / CC0-1.0；Nature 为空），`license` 是 sand3d 数据集本身的 CC-BY-4.0。可以用 `--source-license CC0` 找上游为 CC0 的对象，但 sand3d 的重写层仍按 CC BY 4.0 发布——复用时请保留 `attribution` 与许可说明。
- **拿到模型**：`get` 给的是 OpenUSD（`.usda`），适合 Omniverse / Isaac / USD 管线或 Blender 导入；要在 Godot / Unreal / Three.js 里用 GLB，需要 `program` 取回源码，安装 sand3d（Python 3.13 或 3.11 + `bpy`）后 `s3d.export(obj, "x.glb")`。本索引不直接提供 GLB。

## 来源与许可

- **sand3d 库**：<https://github.com/Sandflow-ai/sand3d>，Apache-2.0（许可全文见 `licenses/Apache-2.0.txt`）。
- **数据**：Hugging Face `Sandflow/sand3d-objaverse`、`sand3d-cad`、`sand3d-articraft`、`sand3d-simready`、`sand3d-automate`、`sand3d-nature`，CC BY 4.0（`licenses/CC-BY-4.0.txt`）。
- 上游来源：Objaverse（逐对象 CC-BY-4.0 / CC0-1.0）、Zero-To-CAD（Apache-2.0）、CADFS（CC-BY-4.0）、Articraft（CC-BY-4.0，“Articraft Data, Matt Zhou et al.”）、NVIDIA SimReady（CC-BY-4.0）、AutoMate（CC0-1.0，Dryad doi:10.5061/dryad.2547d7wvw）、Nature（Sandflow 原创，CC-BY-4.0）。
- 每个对象的原始署名完整保存在数据库的 `attribution` 列；`show` 会打印它。本仓库只含元数据与索引，不含模型、渲染图或程序源码本体。
