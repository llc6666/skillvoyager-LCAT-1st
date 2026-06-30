#!/usr/bin/env python
"""
SkillVoyager - Agent Skills Navigator
本地 HTTP 服务，浏览器实时管理多个 skill 文件夹。
python skillvoyager.py
"""
import datetime as _dt
import http.server
import json
import os
import re
import threading
import webbrowser

PORT = 8765
CONFIG_FILE = "skillvoyager.json"

CATEGORIES = {
    "core": {"label": "核心", "desc": "技能管理、代理能力和本地工作流"},
    "engineering": {"label": "工程", "desc": "编码、测试、调试和自动化"},
    "design": {"label": "设计", "desc": "界面、视觉风格和体验设计"},
    "media": {"label": "媒体", "desc": "图片、视频、语音和创意资产"},
    "security": {"label": "安全", "desc": "审计、威胁建模和漏洞验证"},
    "data": {"label": "数据", "desc": "表格、量化、研究和数据处理"},
    "docs": {"label": "文档", "desc": "PDF、Office、知识库和写作"},
    "celebrity": {"label": "名人视角", "desc": "蒸馏名人的思维框架和判断方式"},
    "browser": {"label": "浏览器", "desc": "网页搜索、浏览器控制和页面测试"},
    "deploy": {"label": "部署", "desc": "云平台发布和线上交付"},
    "other": {"label": "其他", "desc": "尚未归入固定场景的技能"},
}

CATEGORY_RULES = [
    ("celebrity", ("elon-musk-perspective", "feynman-perspective", "munger-perspective", "naval-perspective", "paul-graham-perspective", "steve-jobs-perspective", "taleb-perspective", "zhang-yiming-perspective", "andrej-karpathy-perspective", "ilya-sutskever-perspective", "mrbeast-perspective", "sun-yuchen-perspective", "trump-perspective", "zhangxuefeng-perspective", "思维框架")),
    ("security", ("security", "semgrep", "codeql", "threat", "vulner", "finding", "triage", "attack-path", "supply-chain-risk")),
    ("media", ("image", "video", "audio", "voice", "speech", "tts", "stt", "avatar", "sora", "veo", "flux", "seedance", "photo")),
    ("deploy", ("deploy", "vercel", "netlify", "cloudflare", "render")),
    ("browser", ("browser", "chrome", "playwright", "screenshot", "webapp", "wechat", "bilibili")),
    ("data", ("stock", "akshare", "tushare", "finnhub", "spreadsheet", "xlsx", "jupyter", "notebook", "research", "paper", "quant", "finance")),
    ("design", ("design", "frontend", "ui", "ux", "figma", "color", "logo", "visual", "brand", "threejs", "shader", "gsap")),
    ("engineering", ("debug", "test", "tdd", "aspnet", "react", "next", "cli", "mcp", "plugin", "migration", "git", "ci", "api", "code")),
    ("docs", ("document", "documents", "docx", "pdf", "pptx", "presentation", "writing", "copywriting", "notion", "obsidian", "knowledge")),
    ("core", ("skill", "agent", "memory", "handoff", "goal", "planning", "local-defaults", "codex", "claude")),
]

TOOL_PATTERNS = [
    "GPT-Image-2", "inference.sh", "P-Video-Avatar", "OmniHuman", "PixVerse",
    "ElevenLabs", "Whisper", "Sora", "Veo", "FLUX", "Gemini", "Grok", "Seedream", "Runway", "Kling",
    "AkShare", "Tushare", "Finnhub", "Pandas", "Jupyter", "Notebook",
    "Semgrep", "CodeQL", "SARIF", "Sentry",
    "Playwright", "Chrome", "Chromium", "Figma", "GSAP", "Three.js", "D3", "WebGL", "GLSL",
    "Node.js", "npm", "npx", "pnpm", "React", "Next.js", "Vue", "Svelte", "Tailwind", "shadcn/ui",
    "ASP.NET Core", ".NET", "Blazor", "Razor Pages", "MVC", "Minimal APIs", "SignalR", "gRPC",
    "OpenAI", "ChatGPT", "MCP", "Codex", "Claude", "Claude Code", "Anthropic",
    "PDF", "DOCX", "PPTX", "XLSX", "CSV", "Pandoc", "LaTeX",
    "Vercel", "Netlify", "Cloudflare",
    "Python", "http.server", "pathlib", "PowerShell", "GitHub CLI",
    "Notion", "Obsidian", "Mixpanel", "Linear",
]

NOISE_TOOL_TOKENS = {
    "os", "gh", "git", "bash", "cli", "cd", "ls", "cat", "echo", "true", "false",
    "json", "path", "file", "files", "user", "skill", "skills", "command",
}

WORKFLOW_WORDS = {
    "scan": "扫描",
    "search": "搜索",
    "generate": "生成",
    "edit": "编辑",
    "review": "审查",
    "deploy": "部署",
    "transcribe": "转写",
    "debug": "调试",
    "test": "测试",
    "audit": "审计",
    "triage": "分诊",
    "extract": "提取",
    "convert": "转换",
    "automate": "自动化",
    "screenshot": "截图",
    "analyze": "分析",
    "query": "查询",
    "write": "写作",
}


def get_desktop():
    return os.path.join(os.path.expanduser("~"), "Desktop")


def default_folders():
    home = os.path.expanduser("~")
    project_sample = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample-skills")
    folders = [
        os.path.join(home, ".agents", "skills"),
        os.path.join(home, ".claude", "skills"),
        os.path.join(home, ".codex", "skills"),
    ]
    if os.path.isdir(project_sample):
        folders.append(project_sample)
    return folders


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"folders": [d for d in default_folders() if os.path.isdir(d)]}


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def read_frontmatter(text):
    data = {}
    if not text.startswith("---"):
        return data
    end = text.find("---", 3)
    if end <= 0:
        return data
    for line in text[3:end].split("\n"):
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def strip_frontmatter(text):
    if not text.startswith("---"):
        return text
    end = text.find("---", 3)
    if end <= 0:
        return text
    return text[end + 3 :].strip()


def compact_text(text, limit=520):
    text = re.sub(r"```[\s\S]*?```", " ", text)
    text = re.sub(r"[#>*`|_\[\](){}]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def extract_tools(text):
    found = []
    lowered = text.lower()
    for tool in TOOL_PATTERNS:
        if tool.lower() in lowered and tool not in found:
            found.append(tool)
    code_tokens = re.findall(r"`([^`\n]{2,48})`", text)
    for token in code_tokens:
        cleaned = token.strip()
        if not cleaned or cleaned.lower() in NOISE_TOOL_TOKENS or cleaned.startswith(("-", "--")):
            continue
        if re.search(r"[\\/]", cleaned) and len(cleaned) > 32:
            continue
        if re.search(r"[A-Za-z]", cleaned) and cleaned not in found:
            found.append(cleaned)
        if len(found) >= 9:
            break
    return found[:9]


def extract_workflows(text):
    lowered = text.lower()
    flows = []
    for word, label in WORKFLOW_WORDS.items():
        if word in lowered and label not in flows:
            flows.append(label)
    return flows[:6]


def category_focus(category):
    return {
        "core": "代理工作流、上下文管理和技能调度",
        "engineering": "工程实现、调试、测试和代码交付",
        "design": "界面设计、视觉风格和前端体验",
        "media": "图片、视频、语音等多媒体生成或处理",
        "security": "安全审计、漏洞验证和攻击路径分析",
        "data": "数据查询、分析、研究和结果整理",
        "docs": "文档读取、生成、转换和知识整理",
        "celebrity": "名人思维框架、判断模型和表达方式复用",
        "browser": "浏览器自动化、网页操作和页面验证",
        "deploy": "构建、部署、配置和上线检查",
        "other": "特定任务流程的复用执行",
    }.get(category, "特定任务流程的复用执行")


def translate_english_summary(name, desc, category, tools, workflows):
    text = (desc or "").strip()
    lowered = text.lower()
    name_l = (name or "").lower()
    tokens = set(re.findall(r"[a-z0-9]+", lowered))
    tool_text = "、".join(tools[:6]) if tools else ""
    workflow_text = "、".join(workflows[:5]) if workflows else ""

    if not text:
        return f"「{name}」用于{category_focus(category)}。"

    if category == "celebrity":
        person = (
            name.replace("-perspective", "")
            .replace("-mentor", "")
            .replace("-", " ")
            .strip()
            .title()
        )
        base = f"把「{person}」的公开思考方式整理成可调用的判断框架，用来分析问题、生成观点、改写表达或校准决策角度。"
    elif "frontend-design" in name_l or ("distinctive" in lowered and "visual design" in lowered):
        base = "用于重塑前端视觉和交互气质，重点判断页面主题、配色、字体、布局层级和那个最值得被记住的设计特征。"
    elif "webapp-testing" in name_l or ("browser validation" in lowered and "page" in lowered):
        base = "用于验证网页应用是否真的可用，重点检查页面渲染、交互路径、控制台错误、响应式布局和关键用户流程。"
    elif "handoff" in name_l:
        base = "用于把当前工作压缩成可继续执行的交接文档，记录目标、已做事项、未完成风险和下一步入口。"
    elif "verification" in name_l or "before completion" in name_l:
        base = "用于完成前做最后核验，避免只凭主观感觉交付，重点确认命令、页面、文件和用户目标是否对齐。"
    elif "skill-creator" in name_l or "create new skills" in lowered:
        base = "用于创建或改造 Codex skill，把重复工作沉淀成可复用的本地能力说明、脚本和模板。"
    elif "skill-installer" in name_l or "install codex skills" in lowered:
        base = "用于安装 Codex skill，处理来源、目标目录、重复项和安装后的可用性检查。"
    elif "local-defaults" in name_l:
        base = "用于记录这台机器上的默认约束，例如技能目录、编码习惯、语言偏好和本地工作边界。"
    elif "openai-docs" in name_l:
        base = "用于查询 OpenAI 官方文档，回答接口、模型、参数和产品行为相关问题时优先核对一手资料。"
    elif "generate ai images" in lowered or "text-to-image" in lowered or "image generation" in lowered:
        base = "生成和编辑 AI 图片，通常覆盖文生图、图像编辑、风格控制和模型选择。"
    elif "generate ai videos" in lowered or "text-to-video" in lowered or "image-to-video" in lowered:
        base = "生成 AI 视频，通常覆盖文生视频、图生视频、镜头提示词和模型选择。"
    elif "voice" in lowered or "text-to-speech" in lowered or "speech" in lowered:
        base = "处理语音任务，通常覆盖文字转语音、语音合成、转写或说话人相关流程。"
    elif "browser" in lowered or "playwright" in lowered or "chrome" in lowered:
        base = "控制浏览器执行网页访问、点击、表单操作、截图、日志检查和页面验证。"
    elif "deploy" in lowered or "deployment" in lowered:
        base = "处理应用部署流程，包括构建、平台配置、环境变量、预览发布和上线检查。"
    elif "security" in lowered or "vulner" in lowered or "threat" in lowered or "semgrep" in lowered or "codeql" in lowered:
        base = "分析安全风险，关注攻击面、漏洞证据、可达路径、误报排除和修复验证。"
    elif "stock" in lowered or "market data" in lowered or "finance" in lowered or "quant" in lowered:
        base = "处理金融和行情数据，用于查询、分析、筛选、回测或组合管理。"
    elif "pdf" in lowered:
        base = "处理 PDF 文件，包括读取、提取文本或表格、合并、拆分、旋转、加水印和生成文件。"
    elif "spreadsheet" in lowered or "xlsx" in lowered or "csv" in lowered:
        base = "处理电子表格数据，包括读取、清洗、公式、格式、图表和导出。"
    elif "document" in lowered or "docx" in lowered:
        base = "处理文档类任务，包括读取、编辑、改写、整理结构和生成交付文件。"
    elif "research" in lowered or "paper" in lowered or "academic" in lowered:
        base = "处理研究和论文任务，包括资料整理、写作、审阅、引用检查和修订。"
    elif "figma" in lowered or "design" in lowered or "ui" in tokens or "ux" in tokens:
        base = "处理界面和视觉设计任务，包括布局、组件、配色、字体、交互状态和体验检查。"
    elif "interface" in lowered or "controls" in lowered or "outcomes" in lowered or "workflows" in lowered:
        base = "设计或组织面向用户的交互流程，强调清晰结果、最少控制项和可执行的任务路径。"
    elif "debug" in lowered or "test" in lowered or "review" in lowered or "refactor" in lowered or "build" in lowered:
        base = "处理工程任务，包括构建、审查、重构、调试、测试和交付检查。"
    else:
        base = f"处理{category_focus(category)}相关任务，把零散要求整理成可执行、可检查的步骤。"

    details = []
    if tool_text:
        details.append(f"涉及工具/库/平台：{tool_text}")
    if workflow_text:
        details.append(f"主要动作：{workflow_text}")
    if details:
        return base.rstrip("。.!?") + "。" + "。".join(details) + "。"
    return base


def categorize_skill(info):
    haystack = " ".join(
        [
            info.get("name", ""),
            info.get("dir", ""),
            info.get("desc", ""),
            info.get("path", ""),
            info.get("source", ""),
        ]
    ).lower()
    tokens = set(re.findall(r"[a-z0-9]+", haystack))
    for category, needles in CATEGORY_RULES:
        for needle in needles:
            if len(needle) <= 3:
                if needle in tokens:
                    return category
            elif needle in haystack:
                return category
    return "other"


def has_signal(text, *needles):
    lowered = text.lower()
    tokens = set(re.findall(r"[a-z0-9]+", lowered))
    for needle in needles:
        if len(needle) <= 3:
            if needle in tokens:
                return True
        elif needle in lowered:
            return True
    return False


def build_chinese_lines(info):
    name = info.get("name") or info.get("dir") or "skill"
    desc = (info.get("desc") or "").strip()
    category = info.get("category", "other")
    category_label = CATEGORIES.get(category, CATEGORIES["other"])["label"]
    body_excerpt = info.get("body_excerpt", "")
    tools = info.get("tools", [])
    workflows = info.get("workflows", [])
    tool_text = "、".join(tools[:6]) if tools else "未显式声明具体工具，主要依赖技能说明中的操作流程"
    workflow_text = "、".join(workflows[:5]) if workflows else "读取任务意图、执行步骤、校验结果"

    if desc and any("\u4e00" <= ch <= "\u9fff" for ch in desc):
        professional = desc.rstrip("。") + f"。工具/库/平台：{tool_text}。主要动作：{workflow_text}。"
    else:
        professional = translate_english_summary(name, desc or body_excerpt, category, tools, workflows)

    if tools:
        plain = f"把它理解成「{name}」的专用工作台：它会调用 {tool_text} 这类工具，把请求拆成可执行步骤。"
    else:
        plain = f"把它理解成「{name}」的操作说明书：遇到相关任务时，它规定先看什么、怎么做、做到什么程度才算完成。"

    if len(professional) > 260:
        professional = professional[:257].rstrip("，。； ") + "。"
    if len(plain) > 180:
        plain = plain[:177].rstrip("，。； ") + "。"

    return {
        "name_cn": name,
        "professional": professional,
        "plain": plain,
        "tools": tools,
        "workflows": workflows,
    }


def parse_skill(dirpath):
    md = os.path.join(dirpath, "SKILL.md")
    if not os.path.exists(md):
        return None
    try:
        with open(md, "r", encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None

    frontmatter = read_frontmatter(text)
    body = strip_frontmatter(text)
    stat = os.stat(md)
    updated = _dt.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
    info = {
        "dir": os.path.basename(dirpath),
        "path": dirpath,
        "source": "",
        "desc": (frontmatter.get("description") or "")[:260],
        "name": frontmatter.get("name") or os.path.basename(dirpath),
        "license": frontmatter.get("license") or "",
        "updated": updated,
        "updated_ts": stat.st_mtime,
        "body_excerpt": compact_text(body),
        "tools": extract_tools(text),
        "workflows": extract_workflows(text),
    }
    info["category"] = categorize_skill(info)
    info["category_label"] = CATEGORIES[info["category"]]["label"]
    info["zh"] = build_chinese_lines(info)
    return info


def scan_all(cfg):
    skills = {}
    for folder in cfg.get("folders", []):
        if not os.path.isdir(folder):
            continue
        for item in sorted(os.listdir(folder)):
            path = os.path.join(folder, item)
            if not os.path.isdir(path):
                continue
            info = parse_skill(path)
            if not info:
                continue
            info["source"] = folder
            info["category"] = categorize_skill(info)
            info["category_label"] = CATEGORIES[info["category"]]["label"]
            info["zh"] = build_chinese_lines(info)
            name = info["name"]
            if name not in skills or len(info.get("desc", "")) > len(skills[name].get("desc", "")):
                skills[name] = info
    return sorted(skills.values(), key=lambda x: x["name"].lower())


def build_stats(skills, cfg):
    categories = {}
    for skill in skills:
        category = skill.get("category", "other")
        categories[category] = categories.get(category, 0) + 1
    recent = max((s.get("updated_ts", 0) for s in skills), default=0)
    recent_text = _dt.datetime.fromtimestamp(recent).strftime("%Y-%m-%d %H:%M") if recent else "暂无"
    return {
        "total": len(skills),
        "folders": len(cfg.get("folders", [])),
        "recent": recent_text,
        "categories": categories,
        "category_meta": CATEGORIES,
    }


def export_markdown(skills, cfg):
    stats = build_stats(skills, cfg)
    lines = [
        "# SkillVoyager Index",
        "",
        f"- 技能总数: {stats['total']}",
        f"- 扫描文件夹: {stats['folders']}",
        f"- 最近更新: {stats['recent']}",
        "",
    ]
    grouped = {}
    for skill in skills:
        grouped.setdefault(skill.get("category", "other"), []).append(skill)
    for category, meta in CATEGORIES.items():
        items = grouped.get(category, [])
        if not items:
            continue
        lines.append(f"## {meta['label']}")
        lines.append("")
        for skill in items:
            zh = skill.get("zh", {})
            lines.extend(
                [
                    f"### {skill.get('name', '')}",
                    f"- 专业解释: {zh.get('professional', '')}",
                    f"- 工具/库/平台: {', '.join(skill.get('tools', [])) or '未显式声明'}",
                    f"- 主要动作: {', '.join(skill.get('workflows', [])) or '未显式声明'}",
                    f"- 通俗解释: {zh.get('plain', '')}",
                    f"- 原始描述: {skill.get('desc', '')}",
                    f"- 路径: `{skill.get('path', '')}`",
                    "",
                ]
            )
    return "\n".join(lines)


def safe_json_for_script(value):
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def build_html(skills, cfg):
    skills_json = safe_json_for_script(skills)
    folders_json = safe_json_for_script(cfg.get("folders", []))
    stats_json = safe_json_for_script(build_stats(skills, cfg))
    categories_json = safe_json_for_script(CATEGORIES)

    template = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SkillVoyager | __COUNT__ skills</title>
<style>
:root {
  color-scheme: dark;
  --bg: #06110f;
  --bg-2: #11151c;
  --panel: rgba(13, 20, 18, .78);
  --panel-strong: rgba(17, 25, 23, .94);
  --line: rgba(137, 178, 145, .22);
  --line-strong: rgba(120, 214, 118, .48);
  --text: #eef3ea;
  --muted: #8ea095;
  --soft: #c0cbbc;
  --accent: #78d676;
  --accent-2: #d08a54;
  --accent-3: #70d7c7;
  --danger: #ff7a88;
  --shadow: 0 24px 90px rgba(0, 0, 0, .45);
  --radius: 8px;
  --mono: "SFMono-Regular", Consolas, "Liberation Mono", monospace;
  --font: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
}
[data-theme="light"] {
  color-scheme: light;
  --bg: #eff4ed;
  --bg-2: #fbfaf4;
  --panel: rgba(255, 255, 255, .78);
  --panel-strong: rgba(255, 255, 255, .94);
  --line: rgba(68, 112, 76, .18);
  --line-strong: rgba(62, 143, 73, .38);
  --text: #162018;
  --muted: #667261;
  --soft: #334131;
  --shadow: 0 24px 70px rgba(64, 90, 64, .18);
}
* { box-sizing: border-box; }
html { min-height: 100%; }
body {
  margin: 0;
  min-height: 100vh;
  font: 14px/1.65 var(--font);
  color: var(--text);
  background:
    linear-gradient(90deg, rgba(120, 214, 118, .055) 1px, transparent 1px),
    linear-gradient(0deg, rgba(120, 214, 118, .04) 1px, transparent 1px),
    linear-gradient(135deg, var(--bg), var(--bg-2) 58%, #080d0b);
  background-size: 54px 54px, 54px 54px, auto;
  overflow-x: hidden;
}
button, input, select { font: inherit; }
button { border: 0; }
.shell {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  min-height: 100vh;
}
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  padding: 24px 18px;
  border-right: 1px solid var(--line);
  background: linear-gradient(180deg, rgba(7, 10, 18, .78), rgba(13, 20, 38, .62));
  backdrop-filter: blur(22px);
  overflow: auto;
}
.map-column { display: none; }
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 24px;
}
.brand-mark {
  width: 42px;
  height: 42px;
  border: 1px solid rgba(80, 230, 255, .54);
  border-radius: var(--radius);
  display: grid;
  place-items: center;
  color: var(--accent);
  background: linear-gradient(135deg, rgba(80, 230, 255, .14), rgba(139, 125, 255, .16));
  box-shadow: inset 0 0 24px rgba(80, 230, 255, .08), 0 0 28px rgba(80, 230, 255, .12);
  font: 700 15px/1 var(--mono);
}
.brand h1 {
  margin: 0;
  font-size: 20px;
  line-height: 1.1;
  letter-spacing: 0;
}
.brand p {
  margin: 4px 0 0;
  color: var(--muted);
  font-size: 12px;
}
.panel {
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--panel);
  box-shadow: var(--shadow);
}
.side-title {
  margin: 18px 6px 8px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: .12em;
  text-transform: uppercase;
}
.category-list {
  display: grid;
  gap: 6px;
}
.category-btn {
  width: 100%;
  min-height: 42px;
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: var(--radius);
  color: var(--soft);
  background: transparent;
  cursor: pointer;
  text-align: left;
}
.category-btn:hover,
.category-btn.active {
  color: var(--text);
  background: linear-gradient(90deg, rgba(80, 230, 255, .12), rgba(139, 125, 255, .08));
  outline: 1px solid rgba(80, 230, 255, .22);
}
.category-btn small {
  display: block;
  color: var(--muted);
  font-size: 11px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.category-count {
  min-width: 30px;
  height: 24px;
  display: grid;
  place-items: center;
  border-radius: 999px;
  color: var(--accent);
  background: rgba(80, 230, 255, .1);
  font: 700 11px/1 var(--mono);
}
.favorite-count {
  color: #ffd27a;
  background: rgba(255, 210, 122, .12);
}
.folder-panel {
  padding: 12px;
}
.folder-list {
  display: grid;
  gap: 8px;
  max-height: 160px;
  overflow: auto;
  padding-right: 2px;
}
.folder-chip {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 24px;
  align-items: center;
  gap: 8px;
  padding: 7px 7px 7px 10px;
  border: 1px solid var(--line);
  border-radius: 7px;
  color: var(--muted);
  background: rgba(255, 255, 255, .03);
  font: 11px/1.35 var(--mono);
}
.folder-chip span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.icon-btn,
.text-btn {
  min-height: 36px;
  border-radius: var(--radius);
  border: 1px solid var(--line);
  color: var(--text);
  background: rgba(255, 255, 255, .05);
  cursor: pointer;
}
.icon-btn {
  width: 36px;
  display: grid;
  place-items: center;
}
.icon-btn:hover,
.text-btn:hover {
  border-color: var(--line-strong);
  color: #ffffff;
  background: rgba(80, 230, 255, .1);
}
[data-theme="light"] .icon-btn:hover,
[data-theme="light"] .text-btn:hover { color: var(--text); }
.favorite-btn {
  color: var(--muted);
}
.favorite-btn.active {
  color: #ffd27a;
  border-color: rgba(255, 210, 122, .48);
  background: rgba(255, 210, 122, .12);
}
.favorite-btn.active:hover {
  background: rgba(255, 210, 122, .18);
}
.folder-actions {
  display: grid;
  gap: 8px;
  margin-top: 10px;
}
.folder-actions input,
.search input {
  width: 100%;
  min-height: 40px;
  border-radius: var(--radius);
  border: 1px solid var(--line);
  color: var(--text);
  background: rgba(255, 255, 255, .06);
  outline: none;
  padding: 0 12px;
}
.folder-actions input:focus,
.search input:focus {
  border-color: var(--line-strong);
  box-shadow: 0 0 0 3px rgba(80, 230, 255, .1);
}
.text-btn {
  padding: 0 12px;
  font-size: 12px;
}
.main {
  min-width: 0;
  padding: 24px;
}
.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  display: grid;
  grid-template-columns: minmax(240px, 1fr) auto;
  gap: 12px;
  padding: 0 0 18px;
  background: linear-gradient(180deg, var(--bg) 0%, rgba(7, 10, 18, .76) 72%, transparent);
  backdrop-filter: blur(10px);
}
.search {
  position: relative;
}
.search input {
  min-height: 48px;
  padding-left: 44px;
  font-size: 14px;
}
.search::before {
  content: "⌕";
  position: absolute;
  left: 16px;
  top: 9px;
  color: var(--accent);
  font: 20px/1 var(--mono);
  z-index: 1;
}
.actions {
  display: flex;
  gap: 8px;
  align-items: center;
}
.lang-switch {
  display: inline-flex;
  align-items: center;
  min-height: 40px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: rgba(255,255,255,.045);
}
.lang-switch button {
  min-height: 32px;
  padding: 0 10px;
  border-radius: 6px;
  color: var(--muted);
  background: transparent;
  cursor: pointer;
  font-size: 12px;
}
.lang-switch button.active {
  color: var(--text);
  background: rgba(80,230,255,.12);
  box-shadow: inset 0 0 0 1px rgba(80,230,255,.18);
}
.hero {
  position: relative;
  overflow: hidden;
  min-height: 168px;
  padding: 18px;
  margin-bottom: 18px;
}
.hero::before {
  content: "";
  position: absolute;
  inset: 0;
  background:
    linear-gradient(115deg, rgba(80, 230, 255, .14), transparent 38%),
    repeating-linear-gradient(90deg, rgba(255,255,255,.045) 0 1px, transparent 1px 54px),
    repeating-linear-gradient(0deg, rgba(255,255,255,.035) 0 1px, transparent 1px 54px);
  mask-image: linear-gradient(90deg, black, transparent 88%);
  pointer-events: none;
}
.hero-content {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(240px, 360px);
  gap: 20px;
  align-items: end;
}
.kicker {
  color: var(--accent);
  font: 700 11px/1.2 var(--mono);
  letter-spacing: .18em;
  text-transform: uppercase;
  margin-bottom: 12px;
}
.hero h2 {
  max-width: 760px;
  margin: 0;
  font-size: clamp(26px, 3vw, 42px);
  line-height: 1.05;
  letter-spacing: 0;
}
.hero p {
  max-width: 620px;
  margin: 16px 0 0;
  color: var(--soft);
  font-size: 15px;
}
.map-panel {
  position: relative;
  height: calc(100vh - 112px);
  min-height: 680px;
  margin-bottom: 18px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background:
    linear-gradient(135deg, rgba(120, 214, 118, .09), transparent 36%),
    linear-gradient(225deg, rgba(208, 138, 84, .08), transparent 44%),
    var(--panel);
}
.map-panel::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(238,243,234,.045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(238,243,234,.035) 1px, transparent 1px);
  background-size: 48px 48px;
  pointer-events: none;
}
.map-head {
  position: absolute;
  left: 22px;
  top: 20px;
  z-index: 2;
  display: block;
  width: min(520px, calc(100% - 44px));
  padding: 0;
}
.map-head h3 {
  margin: 0;
  font-size: clamp(30px, 4vw, 64px);
  line-height: 1.15;
}
.map-head p {
  max-width: 560px;
  margin: 8px 0 0;
  color: var(--muted);
}
.map-stage {
  position: relative;
  height: 100%;
  flex: 1 1 auto;
  min-height: 560px;
  padding: 84px 24px 24px;
}
.map-lines {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.map-lines line {
  stroke: rgba(120, 214, 118, .36);
  stroke-width: 1.4;
  stroke-dasharray: 9 12;
  animation: dash 8s linear infinite;
}
.map-lines path {
  fill: none;
  stroke: rgba(208, 138, 84, .34);
  stroke-width: 2.2;
}
.map-root {
  position: absolute;
  left: 50%;
  top: 86%;
  width: 160px;
  min-height: 74px;
  transform: translate(-50%, -50%);
  border: 1px solid rgba(208, 138, 84, .58);
  border-radius: var(--radius);
  color: var(--text);
  background: linear-gradient(180deg, rgba(208, 138, 84, .18), rgba(13, 20, 18, .9));
  box-shadow: 0 18px 50px rgba(0,0,0,.26), inset 0 0 28px rgba(208, 138, 84, .08);
  display: grid;
  place-items: center;
  text-align: center;
  font-weight: 700;
}
.map-root small {
  display: block;
  margin-top: 3px;
  color: var(--muted);
  font: 11px/1.2 var(--mono);
}
.map-node {
  position: absolute;
  width: var(--node-size);
  height: var(--node-size);
  transform: translate(-50%, -50%);
  border-radius: 999px;
  border: 1px solid rgba(120, 214, 118, .48);
  color: var(--text);
  background:
    linear-gradient(145deg, rgba(238,243,234,.18), transparent 24%),
    linear-gradient(160deg, rgba(120, 214, 118, .26), rgba(112, 215, 199, .08) 62%, rgba(255,255,255,.04));
  box-shadow: 0 0 32px rgba(120,214,118,.15), inset 0 0 22px rgba(120,214,118,.08);
  cursor: pointer;
  display: grid;
  place-items: center;
  animation: floatNode 7s ease-in-out infinite;
}
.map-node.active {
  border-color: var(--accent-2);
  box-shadow: 0 0 38px rgba(208,138,84,.26), inset 0 0 26px rgba(208,138,84,.12);
}
.map-node span {
  display: block;
  text-align: center;
  font-size: 12px;
  line-height: 1.2;
  padding: 0 6px;
}
.map-node b {
  display: block;
  margin-top: 3px;
  font: 700 13px/1 var(--mono);
  color: var(--accent);
}
.map-node.core { left: 50%; top: 56%; }
.map-node.engineering { left: 31%; top: 36%; animation-delay: -.8s; }
.map-node.design { left: 69%; top: 34%; animation-delay: -1.6s; }
.map-node.media { left: 84%; top: 54%; animation-delay: -2.4s; }
.map-node.security { left: 60%; top: 70%; animation-delay: -3.2s; }
.map-node.data { left: 39%; top: 70%; animation-delay: -4s; }
.map-node.docs { left: 16%; top: 56%; animation-delay: -4.8s; }
.map-node.celebrity { left: 50%; top: 16%; animation-delay: -5.6s; }
.map-node.browser { left: 19%; top: 20%; animation-delay: -6.4s; }
.map-node.deploy { left: 82%; top: 19%; animation-delay: -7.2s; }
.map-node.other { left: 50%; top: 8%; animation-delay: -8s; }
.map-node.dimmed {
  opacity: .28;
  transform: translate(-50%, -50%) scale(.82);
}
.map-focus-head {
  position: absolute;
  left: 22px;
  bottom: 18px;
  z-index: 4;
  width: min(330px, calc(100% - 44px));
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: rgba(8, 13, 25, .72);
  backdrop-filter: blur(16px);
}
.map-focus-head strong {
  display: block;
  font-size: 15px;
}
.map-focus-head span {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 11px;
}
.branch-lines {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.branch-lines line {
  stroke: rgba(120, 214, 118, .28);
  stroke-width: 1;
  stroke-dasharray: 5 8;
  animation: dash 7s linear infinite;
}
.branch-origin {
  position: absolute;
  left: var(--x);
  top: var(--y);
  width: 88px;
  height: 88px;
  transform: translate(-50%, -50%);
  border-radius: 999px;
  display: grid;
  place-items: center;
  text-align: center;
  color: var(--text);
  border: 1px solid rgba(208, 138, 84, .46);
  background: linear-gradient(160deg, rgba(208, 138, 84, .2), rgba(120, 214, 118, .08));
  box-shadow: 0 0 28px rgba(208, 138, 84, .16);
  font-size: 12px;
}
.branch-skill {
  position: absolute;
  left: var(--x);
  top: var(--y);
  width: 148px;
  min-height: 54px;
  transform: translate(-50%, -50%) scale(.92);
  opacity: 0;
  padding: 7px 9px;
  border-radius: 999px;
  border: 1px solid rgba(120, 214, 118, .28);
  color: var(--soft);
  background: rgba(15, 24, 42, .88);
  box-shadow: 0 10px 32px rgba(0,0,0,.25);
  cursor: pointer;
  text-align: center;
  animation: branchIn .38s ease forwards;
  animation-delay: var(--delay);
}
.branch-skill.ring-2 {
  width: 132px;
}
.branch-skill.ring-3 {
  width: 118px;
  min-height: 46px;
  padding: 6px 7px;
}
.branch-skill:hover,
.branch-skill.active {
  color: var(--text);
  border-color: var(--accent-2);
  background: rgba(208, 138, 84, .12);
}
.branch-skill span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
  font-weight: 700;
}
.branch-skill small {
  display: block;
  margin-top: 4px;
  color: var(--accent);
  font: 10px/1.25 var(--font);
  white-space: normal;
}
.branch-depth {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 26px;
  margin-top: 8px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(255,255,255,.035);
}
.branch-depth button {
  min-height: 22px;
  padding: 0 8px;
  border-radius: 999px;
  color: var(--muted);
  background: transparent;
  cursor: pointer;
  font-size: 11px;
}
.branch-depth button.active,
.branch-depth button:hover {
  color: var(--text);
  background: rgba(120, 214, 118, .12);
}
.branch-more {
  position: absolute;
  right: 24px;
  bottom: 24px;
  z-index: 5;
  min-height: 32px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  color: var(--text);
  background: rgba(120, 214, 118, .1);
  cursor: pointer;
  font-size: 12px;
}
.branch-more:hover {
  background: rgba(54, 242, 163, .12);
}
@keyframes dash { to { stroke-dashoffset: -120; } }
@keyframes floatNode {
  0%, 100% { margin-top: 0; }
  50% { margin-top: -8px; }
}
@keyframes branchIn {
  to {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
  }
}
.stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}
.stat {
  min-height: 92px;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: rgba(255,255,255,.045);
}
.stat b {
  display: block;
  color: var(--text);
  font: 700 28px/1.1 var(--mono);
}
.stat span {
  display: block;
  margin-top: 8px;
  color: var(--muted);
  font-size: 12px;
}
.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 16px 0;
}
.filter-pill {
  min-height: 32px;
  padding: 0 12px;
  border-radius: 999px;
  border: 1px solid var(--line);
  color: var(--soft);
  background: rgba(255,255,255,.045);
  cursor: pointer;
}
.filter-pill.active,
.filter-pill:hover {
  color: var(--text);
  border-color: var(--line-strong);
  background: rgba(80, 230, 255, .1);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 14px;
}
.card {
  position: relative;
  min-height: 244px;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: linear-gradient(180deg, rgba(255, 255, 255, .075), rgba(255, 255, 255, .035));
  box-shadow: 0 16px 48px rgba(0,0,0,.2);
  cursor: pointer;
  overflow: hidden;
  transition: transform .18s ease, border-color .18s ease, background .18s ease;
}
.card::before {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(80, 230, 255, .18), transparent 34%, rgba(139, 125, 255, .12));
  opacity: 0;
  transition: opacity .18s ease;
  pointer-events: none;
}
.card:hover {
  transform: translateY(-3px);
  border-color: var(--line-strong);
}
.card.favorite {
  border-color: rgba(255, 210, 122, .38);
  box-shadow: 0 16px 48px rgba(0,0,0,.2), inset 0 0 0 1px rgba(255, 210, 122, .08);
}
.card:hover::before { opacity: 1; }
.card-top,
.card-body,
.card-foot {
  position: relative;
}
.card-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.skill-name {
  margin: 0;
  color: var(--text);
  font-size: 18px;
  line-height: 1.2;
  word-break: break-word;
}
.category-tag {
  flex: 0 0 auto;
  border-radius: 999px;
  padding: 4px 9px;
  color: var(--accent);
  background: rgba(80, 230, 255, .1);
  font-size: 11px;
}
.line-label {
  margin: 14px 0 4px;
  color: var(--muted);
  font-size: 11px;
}
.line-text {
  margin: 0;
  color: var(--soft);
  font-size: 13px;
}
.original-text {
  color: #d6e1f2;
}
.translation-text {
  color: var(--soft);
}
.tool-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}
.tool-chip {
  max-width: 100%;
  padding: 3px 7px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--accent-3);
  background: rgba(54, 242, 163, .08);
  font: 11px/1.35 var(--mono);
  overflow: hidden;
  text-overflow: ellipsis;
}
.card-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}
.path {
  min-width: 0;
  color: var(--muted);
  font: 11px/1.3 var(--mono);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.mini-actions {
  display: flex;
  gap: 6px;
}
.empty {
  display: none;
  padding: 46px 20px;
  text-align: center;
  color: var(--muted);
}
.drawer {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: none;
}
.drawer.open { display: block; }
.drawer-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0,0,0,.55);
}
.drawer-panel {
  position: absolute;
  top: 14px;
  right: 14px;
  bottom: 14px;
  width: min(560px, calc(100vw - 28px));
  padding: 20px;
  overflow: auto;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  background: var(--panel-strong);
  backdrop-filter: blur(24px);
  box-shadow: var(--shadow);
}
.detail-head {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 12px;
  align-items: start;
}
.detail-head h3 {
  margin: 0;
  font-size: 28px;
  line-height: 1.1;
  word-break: break-word;
}
.detail-section {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}
.detail-section h4 {
  margin: 0 0 8px;
  color: var(--accent);
  font-size: 12px;
  letter-spacing: .12em;
  text-transform: uppercase;
}
.meta-grid {
  display: grid;
  gap: 8px;
}
.meta-row {
  display: grid;
  grid-template-columns: 86px minmax(0, 1fr);
  gap: 10px;
  color: var(--soft);
  font-size: 13px;
}
.meta-row span:first-child {
  color: var(--muted);
}
.mono {
  font-family: var(--mono);
  word-break: break-all;
}
.toast {
  position: fixed;
  left: 50%;
  bottom: 24px;
  z-index: 200;
  transform: translateX(-50%) translateY(12px);
  opacity: 0;
  pointer-events: none;
  padding: 9px 16px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius);
  color: var(--text);
  background: var(--panel-strong);
  box-shadow: var(--shadow);
  transition: opacity .18s ease, transform .18s ease;
}
.toast.show {
  opacity: 1;
  transform: translateX(-50%) translateY(0);
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition-duration: .01ms !important;
    animation-duration: .01ms !important;
    scroll-behavior: auto !important;
  }
}
@media (max-width: 980px) {
  .shell { grid-template-columns: 1fr; }
  .sidebar {
    position: static;
    height: auto;
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }
  .map-panel {
    height: auto;
    min-height: 740px;
  }
  .map-head {
    position: relative;
    left: auto;
    top: auto;
    width: auto;
    padding: 18px 18px 0;
  }
  .map-stage {
    min-height: 520px;
    padding-top: 18px;
  }
  .hero-content { grid-template-columns: 1fr; }
}
@media (max-width: 640px) {
  .main, .sidebar { padding: 14px; }
  .topbar { grid-template-columns: 1fr; }
  .actions { overflow-x: auto; padding-bottom: 2px; }
  .hero { padding: 18px; }
  .stats { grid-template-columns: 1fr; }
  .map-panel { min-height: auto; }
  .map-head { display: block; padding: 16px; }
  .map-stage {
    height: auto;
    min-height: auto;
    flex: none;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    padding: 16px;
  }
  .map-lines { display: none; }
  .map-root { display: none; }
  .map-node,
  .map-node.core,
  .map-node.engineering,
  .map-node.design,
  .map-node.media,
  .map-node.security,
  .map-node.data,
  .map-node.docs,
  .map-node.celebrity,
  .map-node.browser,
  .map-node.deploy,
  .map-node.other {
    position: static;
    width: 100%;
    height: 72px;
    transform: none;
    border-radius: var(--radius);
    animation: none;
  }
  .branch-lines,
  .branch-origin { display: none; }
  .branch-skill {
    position: static;
    width: 100%;
    transform: none;
    opacity: 1;
    animation: none;
    border-radius: var(--radius);
  }
  .branch-more {
    position: static;
    grid-column: 1 / -1;
  }
  .grid { grid-template-columns: 1fr; }
  .card { min-height: auto; }
}
</style>
</head>
<body data-theme="dark">
<div class="shell">
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-mark">SV</div>
      <div>
        <h1>SkillVoyager</h1>
        <p>Agent skills navigator</p>
      </div>
    </div>

    <div class="side-title">Categories</div>
    <nav class="category-list" id="categoryList"></nav>

    <div class="side-title">Scan folders</div>
    <section class="folder-panel panel">
      <div class="folder-list" id="folderList"></div>
      <div class="folder-actions">
        <input id="addFolder" placeholder="输入 skill 文件夹路径">
        <div style="display:flex;gap:8px">
          <button class="text-btn" onclick="addFolder()">添加</button>
          <button class="text-btn" onclick="addPreset()">预设</button>
        </div>
      </div>
    </section>
  </aside>

  <main class="main">
    <div class="topbar">
      <label class="search">
        <input id="search" placeholder="搜索技能、说明、路径或分类" autocomplete="off">
      </label>
      <div class="actions">
        <div class="lang-switch" aria-label="说明语言">
          <button data-lang="zh" onclick="setLanguageMode('zh')">中文</button>
          <button data-lang="en" onclick="setLanguageMode('en')">English</button>
          <button data-lang="both" onclick="setLanguageMode('both')">双语</button>
        </div>
        <button class="icon-btn" title="重新扫描" onclick="refresh()">↻</button>
        <button class="icon-btn" title="切换深浅主题" onclick="toggleTheme()">◐</button>
        <button class="text-btn" onclick="exportIndex('md')">导出 Markdown</button>
        <button class="text-btn" onclick="exportIndex('json')">导出 JSON</button>
      </div>
    </div>

    <section class="map-panel panel" aria-label="技能树导航">
      <div class="map-head">
        <div>
          <div class="kicker">Capability tree</div>
          <h3>技能树</h3>
          <p>节点大小代表技能数量。点击树冠节点切换分类，点击叶节点打开具体 skill。</p>
        </div>
      </div>
      <div class="map-stage" id="mapStage"></div>
    </section>

    <section class="hero panel">
      <div class="hero-content">
        <div>
          <div class="kicker">Skill index</div>
          <h2>索引结果</h2>
          <p>树图负责判断能力结构，下面的卡片负责精确检索、复制名称、查看路径和元数据。</p>
        </div>
        <div class="stats">
          <div class="stat"><b id="statTotal">0</b><span>技能总数</span></div>
          <div class="stat"><b id="statFolders">0</b><span>扫描文件夹</span></div>
          <div class="stat"><b id="statVisible">0</b><span>当前显示</span></div>
        </div>
      </div>
    </section>

    <div class="filters" id="quickFilters"></div>
    <div class="grid" id="grid"></div>
    <div class="empty" id="noresults">没有匹配的技能</div>
  </main>
</div>

<div class="drawer" id="drawer" aria-hidden="true">
  <div class="drawer-backdrop" onclick="closeDrawer()"></div>
  <aside class="drawer-panel" role="dialog" aria-modal="true" aria-labelledby="detailTitle">
    <div id="detailContent"></div>
  </aside>
</div>
<div class="toast" id="toast">已复制</div>

<script>
let skills = __SKILLS_JSON__;
let folders = __FOLDERS_JSON__;
let stats = __STATS_JSON__;
const categoryMeta = __CATEGORIES_JSON__;
let activeCategory = "all";
let languageMode = localStorage.getItem("skillvoyager-language") || "zh";
let expandedCategory = localStorage.getItem("skillvoyager-expanded-category") || "";
let selectedSkillName = "";
let favoriteSkills = new Set(JSON.parse(localStorage.getItem("skillvoyager-favorites") || "[]"));
const branchLayers = {};
const mapOrder = ["core", "engineering", "design", "media", "security", "data", "docs", "celebrity", "browser", "deploy", "other"];
const branchLayerSizes = [8, 14, 20];

const $ = (id) => document.getElementById(id);

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  }[ch]));
}

function shortPath(path, size = 46) {
  if (!path) return "";
  return path.length > size ? "..." + path.slice(-size) : path;
}

function skillKey(skill) {
  return skill ? (skill.name || skill.dir || skill.path || "") : "";
}

function isFavoriteSkill(skill) {
  return favoriteSkills.has(skillKey(skill));
}

function persistFavorites() {
  localStorage.setItem("skillvoyager-favorites", JSON.stringify([...favoriteSkills]));
}

function toggleFavorite(name) {
  if (!name) return;
  if (favoriteSkills.has(name)) {
    favoriteSkills.delete(name);
    showToast("已取消收藏");
  } else {
    favoriteSkills.add(name);
    showToast("已加入收藏");
  }
  persistFavorites();
  render();
  if ($("drawer").classList.contains("open")) {
    const index = getFilteredSkills().findIndex((item) => skillKey(item) === selectedSkillName);
    if (index >= 0) openDetail(index);
    else closeDrawer();
  }
}

function setLanguageMode(mode) {
  languageMode = mode;
  localStorage.setItem("skillvoyager-language", mode);
  render();
}

function updateLanguageButtons() {
  document.querySelectorAll("[data-lang]").forEach((button) => {
    button.classList.toggle("active", button.dataset.lang === languageMode);
  });
}

function originalDescription(skill) {
  return skill.desc || skill.body_excerpt || "No original description in SKILL.md.";
}

function sourceExcerpt(skill) {
  return skill.body_excerpt || skill.desc || "No source excerpt available.";
}

function renderCardCopy(skill) {
  const zh = skill.zh || {};
  const original = originalDescription(skill);
  const translation = zh.professional || "暂无中文解释";
  const plain = zh.plain || "";
  if (languageMode === "en") {
    return `
      <div class="line-label">Original</div>
      <p class="line-text original-text">${esc(original)}</p>
      <div class="line-label">Source excerpt</div>
      <p class="line-text">${esc(sourceExcerpt(skill))}</p>`;
  }
  if (languageMode === "both") {
    return `
      <div class="line-label">Original</div>
      <p class="line-text original-text">${esc(original)}</p>
      <div class="line-label">中文译文</div>
      <p class="line-text translation-text">${esc(translation)}</p>
      <div class="line-label">通俗解释</div>
      <p class="line-text">${esc(plain || "暂无说明")}</p>`;
  }
  return `
    <div class="line-label">专业解释</div>
    <p class="line-text translation-text">${esc(translation)}</p>
    <div class="line-label">通俗解释</div>
    <p class="line-text">${esc(plain || "暂无说明")}</p>`;
}

function renderDetailCopy(skill) {
  const zh = skill.zh || {};
  const original = originalDescription(skill);
  const source = sourceExcerpt(skill);
  const translation = zh.professional || "暂无中文解释";
  const plain = zh.plain || "暂无说明";
  if (languageMode === "en") {
    return `
      <p><strong>Name:</strong> ${esc(skill.name || skill.dir)}</p>
      <p><strong>Original description:</strong> ${esc(original)}</p>
      <p><strong>Source excerpt:</strong> ${esc(source)}</p>`;
  }
  if (languageMode === "both") {
    return `
      <p><strong>英文名：</strong>${esc(skill.name || skill.dir)}</p>
      <p><strong>英文原文：</strong>${esc(original)}</p>
      <p><strong>中文译文：</strong>${esc(translation)}</p>
      <p><strong>通俗解释：</strong>${esc(plain)}</p>`;
  }
  return `
    <p><strong>英文名：</strong>${esc(skill.name || skill.dir)}</p>
    <p><strong>专业解释：</strong>${esc(translation)}</p>
    <p><strong>通俗解释：</strong>${esc(plain)}</p>`;
}

function categoryCount(key) {
  if (key === "all") return skills.length;
  if (key === "favorites") return skills.filter((skill) => isFavoriteSkill(skill)).length;
  return skills.filter((skill) => (skill.category || "other") === key).length;
}

function skillsForCategory(key) {
  if (key === "all") return skills;
  if (key === "favorites") return skills.filter((skill) => isFavoriteSkill(skill));
  return skills.filter((skill) => (skill.category || "other") === key);
}

function branchSkillScore(skill) {
  const tools = (skill.tools || []).length;
  const workflows = (skill.workflows || []).length;
  const desc = skill.desc ? 1 : 0;
  const excerpt = skill.body_excerpt ? 1 : 0;
  return tools * 3 + workflows * 4 + desc + excerpt;
}

function compareBranchSkills(a, b) {
  const score = branchSkillScore(b) - branchSkillScore(a);
  if (score) return score;
  return (a.name || "").localeCompare(b.name || "");
}

function branchPrimaryLabel(skill, index) {
  const name = (skill.name || skill.dir || "").toLowerCase();
  const category = skill.category || "";
  const desc = `${skill.desc || ""} ${skill.body_excerpt || ""}`.toLowerCase();
  if (category === "celebrity" || name.includes("perspective")) {
    if (name.includes("feynman")) return "解释复杂概念";
    if (name.includes("munger")) return "多模型判断";
    if (name.includes("naval")) return "财富与杠杆";
    if (name.includes("paul-graham")) return "创业与写作";
    if (name.includes("steve-jobs")) return "产品取舍";
    if (name.includes("elon")) return "第一性原理";
    if (name.includes("taleb")) return "风险与反脆弱";
    if (name.includes("zhang-yiming")) return "长期系统判断";
    return "模拟思维方式";
  }
  if (category === "design") return "做视觉与体验判断";
  if (category === "security") return "找风险与验证漏洞";
  if (category === "media") {
    if (desc.includes("video")) return "生成或处理视频";
    if (desc.includes("voice") || desc.includes("speech")) return "处理语音音频";
    return "生成或编辑媒体";
  }
  if (category === "data") {
    if (desc.includes("stock") || desc.includes("finance") || desc.includes("quant")) return "分析行情数据";
    if (desc.includes("paper") || desc.includes("research")) return "做研究整理";
    return "处理数据分析";
  }
  if (category === "docs") return "读写整理文档";
  if (category === "browser") return "控制浏览器验证";
  if (category === "deploy") return "部署上线检查";
  if (category === "engineering") return "编码测试调试";
  if (category === "core") return "调度代理流程";
  const workflows = skill.workflows || [];
  const tools = skill.tools || [];
  if (workflows.length) return workflows[0];
  if (tools.length) return tools[0].slice(0, 12);
  return `L${index + 1}`;
}

function branchDisplayName(skill) {
  const name = (skill.name || skill.dir || "").toLowerCase();
  if ((skill.category || "") === "celebrity" || name.includes("perspective")) {
    const people = [
      ["feynman", "费曼", "Feynman"],
      ["munger", "芒格", "Munger"],
      ["naval", "纳瓦尔", "Naval"],
      ["paul-graham", "保罗·格雷厄姆", "Paul Graham"],
      ["steve-jobs", "乔布斯", "Steve Jobs"],
      ["elon", "马斯克", "Elon Musk"],
      ["taleb", "塔勒布", "Taleb"],
      ["zhang-yiming", "张一鸣", "Zhang Yiming"],
    ];
    const person = people.find(([needle]) => name.includes(needle));
    if (person) {
      const zh = person[1];
      const en = person[2];
      if (languageMode === "en") return en;
      if (languageMode === "both" && zh !== en) return `${zh} / ${en}`;
      return zh;
    }
  }
  return skill.name || skill.dir || "skill";
}

function branchLayerFor(key) {
  return branchLayers[key] || 0;
}

function branchLimitFor(key) {
  return branchLayerSizes[branchLayerFor(key)] || branchLayerSizes[0];
}

function renderMap() {
  const stage = $("mapStage");
  if (!stage) return;
  if (expandedCategory) {
    renderFocusedMap(stage, expandedCategory);
    return;
  }
  const counts = mapOrder.map((key) => categoryCount(key));
  const maxCount = Math.max(1, ...counts);
  const lines = mapOrder
    .map((key) => {
      const pos = nodePosition(key);
      const midY = Math.max(58, pos.y + 12);
      return `<path d="M 50 86 C 50 ${midY}, ${pos.x} ${midY}, ${pos.x} ${pos.y}"></path>`;
    })
    .join("");
  const nodes = mapOrder.map((key) => {
    const meta = categoryMeta[key] || {label: key};
    const count = categoryCount(key);
    const size = Math.round(70 + (count / maxCount) * 46);
    return `
      <button class="map-node ${key} ${expandedCategory === key ? "active" : ""}"
        style="--node-size:${size}px"
        onclick="expandCategory('${key}')"
        title="${esc(meta.desc || "")}">
        <span>${esc(meta.label)}<b>${count}</b></span>
      </button>`;
  }).join("");
  stage.innerHTML = `<svg class="map-lines" viewBox="0 0 100 100" preserveAspectRatio="none">${lines}</svg><div class="map-root">SkillVoyager<small>${skills.length} skills</small></div>${nodes}`;
}

function renderFocusedMap(stage, key) {
  const meta = categoryMeta[key] || {label: "全部", desc: "完整技能索引"};
  const items = skillsForCategory(key).slice().sort(compareBranchSkills);
  const layer = branchLayerFor(key);
  const limit = branchLimitFor(key);
  const visible = items.slice(0, limit);
  const origin = {x: 52, y: 50};
  const positions = visible.map((_, index) => branchPosition(index, visible.length, origin));
  const skillLines = positions.map((pos) => `<line x1="${origin.x}" y1="${origin.y}" x2="${pos.x}" y2="${pos.y}"></line>`).join("");
  const contextNodes = mapOrder
    .filter((item) => item !== key)
    .map((item) => {
      const pos = focusContextPosition(item);
      const metaItem = categoryMeta[item] || {label: item};
      return `
        <button class="map-node ${item} dimmed"
          style="left:${pos.x}%;top:${pos.y}%;--node-size:70px"
          onclick="expandCategory('${item}')"
          title="${esc(metaItem.desc || "")}">
          <span>${esc(metaItem.label)}<b>${categoryCount(item)}</b></span>
        </button>`;
    }).join("");
  stage.innerHTML = `
    <svg class="branch-lines" viewBox="0 0 100 100" preserveAspectRatio="none">${skillLines}</svg>
    ${contextNodes}
    <div class="branch-origin" style="--x:${origin.x}%;--y:${origin.y}%">${esc(meta.label)}<br>${items.length}</div>
    <div class="map-focus-head">
      <strong>${esc(meta.label)}关系图</strong>
      <span>${esc(meta.desc || "")} · 第 ${layer + 1} 层 · ${visible.length}/${items.length}</span>
      <div class="branch-depth" aria-label="展开层级">
        ${branchLayerSizes.map((size, index) => `
          <button class="${layer === index ? "active" : ""}"
            onclick="setBranchLayer('${esc(key)}', ${index})"
            title="显示前 ${Math.min(size, items.length)} 个节点">${index + 1}</button>`).join("")}
      </div>
      <button class="text-btn" onclick="collapseMap()" style="margin-top:10px">返回全树</button>
    </div>
      ${visible.map((skill, index) => {
        const pos = positions[index];
        return `
        <button class="branch-skill ring-${pos.ring} ${selectedSkillName === skill.name ? "active" : ""}"
          style="--x:${pos.x}%;--y:${pos.y}%;--delay:${Math.min(index * 38, 520)}ms"
          data-map-skill="${esc(skill.name || skill.dir)}"
          title="${esc((skill.zh && skill.zh.plain) || skill.desc || skill.name || skill.dir)}">
          <span>${esc(branchDisplayName(skill))}</span>
          <small>${esc(branchPrimaryLabel(skill, index))}</small>
        </button>`;
      }).join("")}
      ${visible.length < items.length && layer < branchLayerSizes.length - 1 ? `<button class="branch-more" data-branch-more="${esc(key)}">展开下一层</button>` : ""}
      ${visible.length < items.length && layer >= branchLayerSizes.length - 1 ? `<button class="branch-more" onclick="setCategory('${esc(key)}')">索引查看全部 ${items.length}</button>` : ""}
    `;
}

function branchPosition(index, total, origin = {x: 50, y: 50}) {
  const rings = [
    {start: 0, size: Math.min(total, 8), radius: 30, offset: -110},
    {start: 8, size: Math.min(Math.max(total - 8, 0), 6), radius: 42, offset: -80},
    {start: 14, size: Math.min(Math.max(total - 14, 0), 6), radius: 49, offset: -48},
  ];
  const ringIndex = index < 8 ? 0 : index < 14 ? 1 : 2;
  const ringInfo = rings[ringIndex];
  const local = index - ringInfo.start;
  const ringSize = Math.max(1, ringInfo.size);
  const angle = (ringInfo.offset + (360 / ringSize) * local) * Math.PI / 180;
  return {
    x: Math.round((origin.x + Math.cos(angle) * ringInfo.radius) * 10) / 10,
    y: Math.round((origin.y + Math.sin(angle) * ringInfo.radius * .62) * 10) / 10,
    ring: ringIndex + 1,
  };
}

function focusContextPosition(key) {
  return {
    core: {x: 13, y: 20},
    engineering: {x: 24, y: 12},
    design: {x: 84, y: 18},
    media: {x: 89, y: 48},
    security: {x: 78, y: 78},
    data: {x: 30, y: 82},
    docs: {x: 12, y: 60},
    celebrity: {x: 52, y: 13},
    browser: {x: 11, y: 36},
    deploy: {x: 88, y: 32},
    other: {x: 45, y: 8}
  }[key] || {x: 12, y: 18};
}

function expandCategory(key) {
  expandedCategory = key;
  activeCategory = key;
  selectedSkillName = "";
  branchLayers[key] = branchLayers[key] || 0;
  localStorage.setItem("skillvoyager-expanded-category", key);
  render();
}

function setBranchLayer(key, layer) {
  branchLayers[key] = Math.max(0, Math.min(layer, branchLayerSizes.length - 1));
  renderMap();
}

function expandMoreBranch(key) {
  branchLayers[key] = Math.min(branchLayerFor(key) + 1, branchLayerSizes.length - 1);
  renderMap();
}

function collapseMap() {
  expandedCategory = "";
  localStorage.removeItem("skillvoyager-expanded-category");
  renderMap();
}

function openSkillFromMap(name) {
  selectedSkillName = name;
  const skill = skills.find((item) => (item.name || item.dir) === name);
  if (!skill) return;
  activeCategory = skill.category || "other";
  expandedCategory = activeCategory;
  localStorage.setItem("skillvoyager-expanded-category", expandedCategory);
  render();
  const visibleIndex = getFilteredSkills().findIndex((item) => (item.name || item.dir) === name);
  if (visibleIndex >= 0) {
    const card = document.querySelector(`[data-skill-name="${CSS.escape(name)}"]`);
    if (card) card.scrollIntoView({behavior: "smooth", block: "center"});
    openDetail(visibleIndex);
  }
}

function nodePosition(key) {
  return {
    core: {x: 50, y: 56},
    engineering: {x: 31, y: 36},
    design: {x: 69, y: 34},
    media: {x: 84, y: 54},
    security: {x: 60, y: 70},
    data: {x: 39, y: 70},
    docs: {x: 16, y: 56},
    celebrity: {x: 50, y: 16},
    browser: {x: 19, y: 20},
    deploy: {x: 82, y: 19},
    other: {x: 50, y: 8}
  }[key] || {x: 50, y: 50};
}

function renderCategories() {
  const order = ["all", "favorites", "core", "engineering", "design", "media", "security", "data", "docs", "celebrity", "browser", "deploy", "other"];
  const list = $("categoryList");
  list.innerHTML = order.map((key) => {
    const meta = key === "all" ? {label: "全部", desc: "完整技能索引"} :
      key === "favorites" ? {label: "收藏", desc: "你常用或想保留的技能"} : categoryMeta[key];
    const count = categoryCount(key);
    return `
      <button class="category-btn ${activeCategory === key ? "active" : ""}" onclick="setCategory('${key}')">
        <span>${esc(meta.label)}<small>${esc(meta.desc)}</small></span>
        <span class="category-count ${key === "favorites" ? "favorite-count" : ""}">${count}</span>
      </button>`;
  }).join("");

  $("quickFilters").innerHTML = order.slice(0, 10).map((key) => {
    const label = key === "all" ? "全部" : key === "favorites" ? "收藏" : categoryMeta[key].label;
    return `<button class="filter-pill ${activeCategory === key ? "active" : ""}" onclick="setCategory('${key}')">${esc(label)} ${categoryCount(key)}</button>`;
  }).join("");
}

function setCategory(key) {
  activeCategory = key;
  if (key !== "all" && key !== "favorites") {
    expandedCategory = key;
    localStorage.setItem("skillvoyager-expanded-category", key);
  }
  selectedSkillName = "";
  render();
}

function renderStats(visible) {
  $("statTotal").textContent = skills.length;
  $("statFolders").textContent = folders.length;
  $("statVisible").textContent = visible;
}

function getFilteredSkills() {
  const q = $("search").value.trim().toLowerCase();
  return skills.filter((skill) => {
    const category = skill.category || "other";
    if (activeCategory === "favorites" && !isFavoriteSkill(skill)) return false;
    if (activeCategory !== "all" && activeCategory !== "favorites" && category !== activeCategory) return false;
    if (!q) return true;
    const zh = skill.zh || {};
    const haystack = [
      skill.name, skill.dir, skill.desc, skill.path, skill.source, skill.category_label,
      zh.professional, zh.plain, skill.body_excerpt,
      ...(skill.tools || []), ...(skill.workflows || [])
    ].join(" ").toLowerCase();
    return haystack.includes(q);
  });
}

function render() {
  updateLanguageButtons();
  renderCategories();
  renderMap();
  renderFolders();
  const visible = getFilteredSkills();
  renderStats(visible.length);
  const grid = $("grid");
  grid.innerHTML = visible.map((skill, index) => {
    const zh = skill.zh || {};
    const tools = (skill.tools || []).slice(0, 5);
    const favorite = isFavoriteSkill(skill);
    const key = skillKey(skill);
    return `
      <article class="card ${favorite ? "favorite" : ""}" onclick="openDetail(${index})" data-skill-name="${esc(skill.name)}">
        <div class="card-top">
          <h3 class="skill-name">${esc(skill.name || skill.dir)}</h3>
          <span class="category-tag">${esc(skill.category_label || "其他")}</span>
        </div>
        <div class="card-body">
          ${renderCardCopy(skill)}
          <div class="line-label">工具 / 库 / 平台</div>
          <div class="tool-row">${tools.length ? tools.map((tool) => `<span class="tool-chip">${esc(tool)}</span>`).join("") : `<span class="tool-chip">未显式声明</span>`}</div>
        </div>
        <div class="card-foot">
          <span class="path" title="${esc(skill.path)}">${esc(shortPath(skill.path))}</span>
          <span class="mini-actions">
            <button class="icon-btn favorite-btn ${favorite ? "active" : ""}" title="${favorite ? "取消收藏" : "加入收藏"}" data-favorite="${esc(key)}">★</button>
            <button class="icon-btn" title="复制名称" data-copy="${esc(skill.name || skill.dir)}">⧉</button>
          </span>
        </div>
      </article>`;
  }).join("");
  $("noresults").style.display = visible.length ? "none" : "block";
}

function currentSkillByVisibleIndex(index) {
  return getFilteredSkills()[index];
}

function openDetail(index) {
  const skill = currentSkillByVisibleIndex(index);
  if (!skill) return;
  selectedSkillName = skill.name || skill.dir || "";
  renderMap();
  const zh = skill.zh || {};
  const tools = skill.tools || [];
  const workflows = skill.workflows || [];
  const favorite = isFavoriteSkill(skill);
  const key = skillKey(skill);
  $("detailContent").innerHTML = `
    <div class="detail-head">
      <div>
        <span class="category-tag">${esc(skill.category_label || "其他")}</span>
        <h3 id="detailTitle">${esc(skill.name || skill.dir)}</h3>
      </div>
      <div style="display:flex;gap:8px">
        <button class="icon-btn favorite-btn ${favorite ? "active" : ""}" title="${favorite ? "取消收藏" : "加入收藏"}" data-favorite="${esc(key)}">★</button>
        <button class="icon-btn" title="关闭" onclick="closeDrawer()">×</button>
      </div>
    </div>
    <div class="detail-section">
      <h4>${languageMode === "en" ? "Description" : "说明"}</h4>
      ${renderDetailCopy(skill)}
      <p><strong>工具/库/平台：</strong>${esc(tools.join("、") || "未显式声明")}</p>
      <p><strong>主要动作：</strong>${esc(workflows.join("、") || "未显式声明")}</p>
    </div>
    <div class="detail-section">
      <h4>原始描述</h4>
      <p>${esc(skill.desc || "SKILL.md 未提供 description。")}</p>
    </div>
    <div class="detail-section">
      <h4>正文摘要</h4>
      <p>${esc(skill.body_excerpt || "未读取到正文摘要。")}</p>
    </div>
    <div class="detail-section">
      <h4>元数据</h4>
      <div class="meta-grid">
        <div class="meta-row"><span>分类</span><strong>${esc(skill.category_label || "其他")}</strong></div>
        <div class="meta-row"><span>目录</span><span class="mono">${esc(skill.dir)}</span></div>
        <div class="meta-row"><span>License</span><span>${esc(skill.license || "未声明")}</span></div>
        <div class="meta-row"><span>更新</span><span>${esc(skill.updated || "未知")}</span></div>
        <div class="meta-row"><span>来源</span><span class="mono">${esc(skill.source)}</span></div>
        <div class="meta-row"><span>路径</span><span class="mono">${esc(skill.path)}</span></div>
      </div>
    </div>
    <div class="detail-section" style="display:flex;gap:8px;flex-wrap:wrap">
      <button class="text-btn" data-copy="${esc(skill.name || skill.dir)}">复制名称</button>
      <button class="text-btn" data-copy="${esc(skill.path)}">复制路径</button>
    </div>`;
  $("drawer").classList.add("open");
  $("drawer").setAttribute("aria-hidden", "false");
}

function closeDrawer() {
  $("drawer").classList.remove("open");
  $("drawer").setAttribute("aria-hidden", "true");
}

function renderFolders() {
  const el = $("folderList");
  el.innerHTML = folders.length ? folders.map((folder) => `
    <div class="folder-chip">
      <span title="${esc(folder)}">${esc(shortPath(folder, 42))}</span>
      <button class="icon-btn" title="移除" data-remove="${esc(folder)}">×</button>
    </div>`).join("") : `<div class="folder-chip"><span>没有扫描文件夹</span></div>`;
}

async function refresh() {
  const response = await fetch("/api/scan");
  const data = await response.json();
  skills = data.skills || [];
  folders = data.folders || [];
  stats = data.stats || {};
  render();
  showToast("已重新扫描");
}

async function addFolder() {
  const input = $("addFolder");
  const path = input.value.trim();
  if (!path) return;
  const response = await fetch("/api/folders", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action: "add", path})
  });
  const data = await response.json();
  folders = data.folders || [];
  input.value = "";
  await refresh();
}

async function removeFolder(path) {
  const response = await fetch("/api/folders", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action: "remove", path})
  });
  const data = await response.json();
  folders = data.folders || [];
  await refresh();
}

async function addPreset() {
  const response = await fetch("/api/folders", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({action: "presets"})
  });
  const data = await response.json();
  folders = data.folders || [];
  await refresh();
}

async function exportIndex(format) {
  const response = await fetch(`/api/export?format=${format}`);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = format === "json" ? "skillvoyager-index.json" : "skillvoyager-index.md";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  showToast("导出已开始");
}

function copyText(text) {
  navigator.clipboard.writeText(text).then(() => showToast("已复制"));
}

function showToast(text) {
  const toast = $("toast");
  toast.textContent = text;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 1400);
}

function toggleTheme() {
  const next = document.body.dataset.theme === "dark" ? "light" : "dark";
  document.body.dataset.theme = next;
  localStorage.setItem("skillvoyager-theme", next);
}

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeDrawer();
});

document.addEventListener("click", (event) => {
  const favoriteButton = event.target.closest("[data-favorite]");
  if (favoriteButton) {
    event.stopPropagation();
    toggleFavorite(favoriteButton.dataset.favorite || "");
    return;
  }
  const copyButton = event.target.closest("[data-copy]");
  if (copyButton) {
    event.stopPropagation();
    copyText(copyButton.dataset.copy || "");
    return;
  }
  const removeButton = event.target.closest("[data-remove]");
  if (removeButton) {
    event.stopPropagation();
    removeFolder(removeButton.dataset.remove || "");
    return;
  }
  const mapSkillButton = event.target.closest("[data-map-skill]");
  if (mapSkillButton) {
    event.stopPropagation();
    openSkillFromMap(mapSkillButton.dataset.mapSkill || "");
    return;
  }
  const branchMore = event.target.closest("[data-branch-more]");
  if (branchMore) {
    event.stopPropagation();
    expandMoreBranch(branchMore.dataset.branchMore || "");
  }
}, true);

$("search").addEventListener("input", render);
document.body.dataset.theme = localStorage.getItem("skillvoyager-theme") || "dark";
render();
</script>
</body>
</html>"""
    return (
        template.replace("__COUNT__", str(len(skills)))
        .replace("__SKILLS_JSON__", skills_json)
        .replace("__FOLDERS_JSON__", folders_json)
        .replace("__STATS_JSON__", stats_json)
        .replace("__CATEGORIES_JSON__", categories_json)
    )


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.dirname(os.path.abspath(__file__)), **kwargs)

    def send_json(self, payload):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        parsed = self.path.split("?", 1)[0]
        if parsed == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        elif parsed == "/api/scan":
            cfg = load_config()
            skills = scan_all(cfg)
            self.send_json({"skills": skills, "folders": cfg.get("folders", []), "stats": build_stats(skills, cfg)})
        elif parsed == "/api/export":
            cfg = load_config()
            skills = scan_all(cfg)
            query = self.path.split("?", 1)[1] if "?" in self.path else ""
            fmt = "json"
            for part in query.split("&"):
                if part.startswith("format="):
                    fmt = part.split("=", 1)[1].lower()
            if fmt in ("md", "markdown"):
                body = export_markdown(skills, cfg).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="skillvoyager-index.md"')
                self.end_headers()
                self.wfile.write(body)
            else:
                payload = {"skills": skills, "folders": cfg.get("folders", []), "stats": build_stats(skills, cfg)}
                body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="skillvoyager-index.json"')
                self.end_headers()
                self.wfile.write(body)
        elif parsed == "/":
            cfg = load_config()
            skills = scan_all(cfg)
            html = build_html(skills, cfg)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == "/api/folders":
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length)) if length > 0 else {}
            action = data.get("action", "")
            cfg = load_config()
            cfg.setdefault("folders", [])
            if action == "add":
                path = os.path.expandvars(os.path.expanduser(data.get("path", "").strip()))
                if path and path not in cfg["folders"]:
                    cfg["folders"].append(path)
            elif action == "remove":
                path = data.get("path", "").strip()
                if path in cfg["folders"]:
                    cfg["folders"].remove(path)
            elif action == "presets":
                for folder in default_folders():
                    if os.path.isdir(folder) and folder not in cfg["folders"]:
                        cfg["folders"].append(folder)
            save_config(cfg)
            self.send_json({"folders": cfg.get("folders", [])})
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"SkillVoyager -> http://127.0.0.1:{PORT}")
    print("Press Ctrl+C to stop")
    print(f"Config: {os.path.abspath(CONFIG_FILE)}")
    threading.Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
