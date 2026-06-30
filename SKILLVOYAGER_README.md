# SkillVoyager 中文说明

SkillVoyager 是一个本地 skill 浏览器。它扫描多个 `SKILL.md` 文件夹，把分散的 agent skills 整理成可搜索、可分类、可收藏的能力地图。

## 当前能力

- 纯 Python 标准库服务，无安装步骤。
- 自动扫描 `~/.agents/skills`、`~/.claude/skills`、`~/.codex/skills` 和项目内 `sample-skills`。
- 按名称去重，同名 skill 保留信息更完整的一份。
- 提取分类、原始英文描述、正文摘要、工具/平台、主要动作。
- 生成中文专业解释和通俗解释。
- 首页是大树状能力图。
- 点击大树分支后，主画布放大成关系图。
- 关系图节点显示 skill 名和用途短句。
- 名人视角单独分类，支持中文名、英文名、双语显示。
- 支持中文、English、双语模式。
- 支持收藏常用 skill，收藏保存在浏览器本地。
- 支持 Markdown 和 JSON 导出。

## 启动方式

```powershell
python skillvoyager.py
```

打开：

```text
http://127.0.0.1:8765
```

Windows 可以双击：

```text
start-skillvoyager.bat
```

指定端口：

```powershell
python serve-current.py 8818
```

## 主要文件

| 文件 | 作用 |
| --- | --- |
| `skillvoyager.py` | 主程序，包含 HTTP 服务和内嵌前端 |
| `serve-current.py` | 指定端口启动当前版本 |
| `skillmgr.py` | 辅助工具脚本 |
| `sample-skills/` | 给 GitHub 用户的最小样例数据 |
| `docs/assets/preview.png` | README 预览图 |
| `skillvoyager.json` | 本地配置，自动生成，不提交 Git |

## GitHub 发布注意

- `skillvoyager.json` 不应提交，它记录的是用户本机路径。
- 根目录的临时截图 `skillvoyager-*.png` 不应提交。
- `sample-skills/` 应提交，否则新用户第一次打开可能没有数据。
- `LICENSE` 已使用 MIT，适合公开项目。

