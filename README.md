# sand3d 离线索引

把 [sand3d](https://github.com/Sandflow-ai/sand3d)（Sandflow 的“用 Python 程序写 3D 模型”库）在 Hugging Face 上发布的六个数据集整理成一个**可离线搜索的 SQLite + FTS5 索引**，附查询 CLI、Agent skill 和重建脚本。

**116,151 个对象**（2027-01-01 快照），覆盖日常物品、机械/CAD 零件、可动关节模型、NVIDIA SimReady 的代码重写版、AutoMate 装配与零件，以及植物/自然物。索引只有元数据，**不含模型、渲染或程序源码本体**。

![sand3d 洗衣机示例](docs/sand3d-washer.png)

*上图：上游 sand3d README 里的洗衣机示例（38 行代码生成，带 4 个关节）。图片来自 sand3d 仓库，Apache-2.0，© Sandflow。*

## 数据快照（2027-01-01）

| 数据集（Hugging Face `Sandflow/…`） | 对象数 | 带关节 | 关节总数 | USD 合计 | 上游来源许可（逐对象记录在 `source_license`） |
|---|---:|---:|---:|---:|---|
| `sand3d-objaverse` | 66,887 | 14 | 57 | 180.94 GB | CC-BY-4.0（66,275）/ CC0-1.0（612） |
| `sand3d-cad` | 24,495 | 0 | 0 | 3.30 GB | Zero-To-CAD Apache-2.0（16,766）/ CADFS CC-BY-4.0（7,729） |
| `sand3d-articraft` | 9,209 | 9,139 | 33,444 | 8.17 GB | CC-BY-4.0 |
| `sand3d-simready` | 2,334 | 434 | 2,767 | 4.62 GB | CC-BY-4.0 |
| `sand3d-automate` | 3,169 | 869 | 2,121 | 1.19 GB | CC0-1.0 |
| `sand3d-nature` | 10,057 | 17 | 18 | 194.38 GB | CC-BY-4.0（Sandflow 原创） |
| **合计** | **116,151** | **10,473** | **38,407** | **392.60 GB** | |

- 六个数据集本身由 Sandflow 以 **CC BY 4.0** 发布；每个对象还带 `source_license`（上游来源的许可）和 `attribution`（逐对象署名），都完整保存在索引里。
- `sand3d-automate` 的对象数包含 `default` 配置的 872 个装配对象和 `parts` 配置的 2,297 个零件对象；索引的 `config` 字段记录来源配置。
- 微信文章里说的“约 10 万个模型”是概数；截至这份快照，六个数据集实际共 **116,151** 个对象。
- `sand3d-nature` 于 2026-11-24 发布，其余五个数据集最后更新于 2026-11-04/05。

## 仓库内容

| 文件 | 说明 |
|---|---|
| `sand3d.db` | SQLite + FTS5，约 89 MB（85 MiB），`assets` 表 + `assets_fts` 全文索引，116,151 行 |
| `stats.json` | 总览：各数据集数量、带关节数、USD 体积、来源许可分布、数据快照与文件清单 |
| `skill/SKILL.md` | 给 AI Agent 用的 skill：何时查、怎么选、怎么取、许可注意事项 |
| `skill/scripts/sand3d_index.py` | 查询 / 下载 CLI，仅依赖 Python 标准库 |
| `tools/build_index.py` | 从 Hugging Face 抓取六个数据集的元数据列并重建索引（实测 `pyarrow 27.0.0`） |
| `docs/sand3d-washer.png` | 上游 README 的示例渲染（Apache-2.0，© Sandflow） |
| `licenses/` | CC BY 4.0、Apache-2.0 许可原文 |
| `THIRD-PARTY-NOTICES.md` | 数据来源、逐来源许可与署名说明 |

本仓库**不含**以下内容：3D 模型文件（`.usda`/GLB/STL 等）、渲染图、Python 程序源码、原始 Parquet 分片。`get` 与 `program` 只按需取单个对象。

## 快速开始

需要 Python 3.10+，查询只用标准库：

```bash
git clone https://github.com/lemonhall/sand3d-index.git
cd sand3d-index

python skill/scripts/sand3d_index.py stats
python skill/scripts/sand3d_index.py search "washing machine" --limit 5
python skill/scripts/sand3d_index.py search 椅子 --with-joints
python skill/scripts/sand3d_index.py search lamp --dataset articraft --with-joints
python skill/scripts/sand3d_index.py search fern --dataset nature --limit 5
python skill/scripts/sand3d_index.py show simready-measurement_ruler_speedsquare_a02

# 取一个对象的 OpenUSD（.usda，约 53 KB），校验 usda_sha256
python skill/scripts/sand3d_index.py get simready-measurement_ruler_speedsquare_a02 --dest sand3d-downloads

# 取生成该对象的 Python 源码（走 Hugging Face datasets-server）
python skill/scripts/sand3d_index.py program simready-measurement_ruler_speedsquare_a02 --dest sand3d-downloads
```

Windows PowerShell 下建议先 `$env:PYTHONUTF8='1'`，中文输出才正常。

**索引定位**：`$SAND3D_INDEX_DB` → 当前目录 `sand3d.db` → 仓库根 `sand3d.db`。把 `skill/` 单独装进 Agent 的 skills 目录时，设置 `SAND3D_INDEX_DB=/path/to/sand3d.db` 即可。`get` 默认存 `./sand3d-downloads/`（可用 `--dest` 或 `SAND3D_DEST` 覆盖，`--dry-run` 只打印 URL）；`program` 默认存 `./sand3d-downloads/<id>.py`，加 `--stdout` 直接打印。访问 Hugging Face 需要代理时设置 `HTTP_PROXY` / `HTTPS_PROXY`。

### search 参数

- `--limit N`（0 = 全部）、`--json`
- `--dataset`：`objaverse` / `cad` / `articraft` / `simready` / `automate` / `nature`
- `--source`、`--family`、`--source-license`（如 `CC-BY` / `CC0` / `Apache`）
- `--with-joints`、`--min-joints N`：只看可动/铰接对象
- `--min-fscore X`：重建形状与源模型的接近度
- `--max-usda-mb N`：限制 USD 体积

中文别名覆盖常见物品/家具/工具/车辆/植物等（`椅子`、`台灯`、`洗衣机`、`扳手`、`蘑菇`……）；英文关键词命中更稳。搜索会同时匹配标题、family、entry、Nature prompt、subject/style/domain 和对象 ID；`show` 输出逐对象 `attribution` 与来源许可，**复用模型时请保留这些信息**。

### 引用与导出

- **`get`** 返回 `.usda`（OpenUSD），适合 Omniverse / Isaac / USD 管线或 Blender 导入；它**不是 GLB**。
- **`program`** 返回该对象的原始 sand3d Python 源码（`entry` 字段是构建函数名）。要进 Godot / Unreal / Three.js，请按上游 [sand3d 文档](https://github.com/Sandflow-ai/sand3d) 安装（Python 3.13 或 3.11 + `bpy`），运行后调用 `s3d.export(obj, "out.glb")` 导出 GLB（也支持 URDF / USDA / IFC / OBJ / STL）。
- **选型提示**：Objaverse 的标题从 `attribution` 中提取（含原标题、作者、Sketchfab 链接）；Nature 带完整 prompt、风格与语义评分；Articraft / SimReady / AutoMate 的 `entry` 可直接当名字搜；CAD 的 `family` 是数字、没有自然语言标题，建议按数据集/大小/质量分筛选或直接用 ID。

## 索引了哪些字段

`sand3d.db` 的 `assets` 表：

`id`、`dataset`、`config`、`source`、`family`、`title`（派生）、`entry`、`prompt`、`domain`、`subject`、`style`、`split`、`row_index`、`usda_path`、`usda_bytes`、`usda_sha256`、`n_joints`、`f_score`、`semantic_score`、`triangles`、`source_license`、`attribution`、`sand3d_version`

- `row_index` 是对象在对应数据集/配置/`split` 中的行号，`program` 命令用它去 datasets-server 取回程序源码；`config` 区分 AutoMate 的 `default` 与 `parts`。
- `assets_fts` 用 FTS5 索引 `id / title / family / entry / prompt / subject / style / domain`，外接 `assets` 表；SQLite 查询完全离线。
- 完整逐对象字段可看 `stats.json` 或 `show --json`。

## 重建索引

`raw/` 不入库。重建会下载六个数据集 `default`（以及 AutoMate 的 `parts`）配置下约 **2.8 GB 的 Parquet 分片**到 `raw/`，用 `pyarrow` 只读取元数据列（`program` 与 `render` 列不读入索引），再重建 `sand3d.db` 与 `stats.json`：

```bash
uv venv .venv --python 3.13
uv pip install --python .venv/Scripts/python.exe pyarrow requests
.venv/Scripts/python.exe tools/build_index.py            # 下载（可续传）+ 建库
.venv/Scripts/python.exe tools/build_index.py --skip-download   # 用本地 raw/ 重建
```

Linux/macOS 把 `.venv/Scripts/python.exe` 换成 `.venv/bin/python`。建库不需要 392 GB 的 USD 文件；访问 Hugging Face 走代理时设置 `HTTP_PROXY` / `HTTPS_PROXY`。上游数据集更新后重新运行即可刷新。

## 许可

- **本仓库原创代码与文档**（`skill/`、`tools/`、`README.md`、`stats.json`、索引结构与派生标题）：**MITNC-1.0**（MIT + NO CLAUDE；source-available 自定义许可，不是 OSI 认证的开源许可），见 `LICENSE`。
- **索引数据**（`sand3d.db`、`stats.json`）派生自 Sandflow 的六个 sand3d 数据集，按 **CC BY 4.0** 提供（`licenses/CC-BY-4.0.txt`），版权归 Sandflow 及上游来源权利人；署名的逐对象文本保存在 `attribution` 列。
- **sand3d 库**（及其 README 里的示例图）按 **Apache-2.0** 提供（`licenses/Apache-2.0.txt`）。
- 逐上游来源：Objaverse（CC-BY-4.0 / CC0-1.0）、Zero-To-CAD（Apache-2.0）、CADFS（CC-BY-4.0）、Articraft（CC-BY-4.0）、NVIDIA SimReady（CC-BY-4.0）、AutoMate（CC0-1.0）、Nature（CC-BY-4.0）。详见 `THIRD-PARTY-NOTICES.md`。

本仓库不包含任何模型文件；使用模型时请遵守上游各自的许可并保留其署名，不要暗示 NVIDIA、codepawl、Sandflow 或其它上游为本项目背书。
