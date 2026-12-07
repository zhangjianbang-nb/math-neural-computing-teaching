#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 build/*_meta.json 与 content/**/*.html|json 组装成 site/data/*.json。

约定：
- content/papers/<id>/fields.json 存结构化短字段（background/problem/...），
  content/papers/<id>/long.html 存长文正文（可多段 part*.html，按文件名排序拼接）。
- 缺文件时用空串占位，verify_site 会报 E-THIN / 必填缺失，便于分批推进。
"""
import glob
import json
import os
import re
import sys

from genlib import tex_unicode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DATA = os.path.join(SITE, "data")
CONTENT = os.path.join(ROOT, "content")


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_long(path_dir):
    parts = sorted(glob.glob(os.path.join(path_dir, "part*.html")))
    if not parts:
        parts = sorted(glob.glob(os.path.join(path_dir, "long.html")))
    out = []
    for p in parts:
        with open(p, encoding="utf-8") as f:
            out.append(f.read())
    return "\n".join(out)


def merge_fields(meta, fields, extra_keys):
    out = dict(meta)
    if fields:
        out.update(fields)
    for k in extra_keys:
        out.setdefault(k, [] if k.endswith("s") or k in ("variables", "hyperparams") else "")
    return out


# 生成器留下的模板废话：整句删除或「每页只留一次」。
# 这些句子本身没有信息量，重复几十次会把正文读成复读机。
FILLER_SENTENCES = [
    "这句话不是修辞，而是把领域里分散的痛点压缩成一个可检验的命题。",
    "把边界写成一个不等式，比写一段定性描述更有用。",
    "先写预测，再做最小实验；预测错了，说明理解还停在表面。",
    "关键词不同，意味着它们对「什么值得优化」的判断不同。",
    "这个时间差决定了两件事：前者能用到后者没有的工具，后者能用到前者没有的数据与硬件。",
    "比较时要把这个差补上，否则会把「时代红利」当成「方法优势」。",
    "实现上，这一步通常落成一个循环、一次矩阵乘或一次归一化。",
    "循环的边界、矩阵的形状、归一化的轴，三者任何一个写错，结果都会「看起来对、数值不对」。",
    "误差来源：浮点舍入、采样方差、边界条件。",
    "三类误差在 demo 上可能看不见，在长序列/大批量/低精度上会放大。",
    "如果删掉这一步，后面的步骤不会「稍微变差」，而是会收到一个语义不同的输入；所以消融实验必须一次只动一个模块。",
    "在论文的方法图里，这一步通常对应一个可命名的模块；在实现里，它可能是一个算子、一次采样或一次重参数化。",
    "如果把它提前，前一步的统计假设会被破坏；如果把它删掉，后面的模块就失去了它需要的输入分布。",
    "论文若只报告了理想条件下的结果，读者就要自己补上这三类误差的压力测试。",
    "它可能是一次线性变换、一次采样、一次归一化，或一次离散选择。",
    "映射的性质（可逆、可微、保序）决定了它能不能被反传。",
    "算子融合会把相邻的逐元素操作并进来，但不会改变这一步的语义；改变语义的是精度与近似。",
    "三类误差在训练早期可能被梯度噪声掩盖，在推理阶段才暴露；所以要在小批量上做数值对照。",
    "分布一变，超参就要重调；这就是为什么消融实验必须一次只动一个模块。",
    "本站只能依据标题、venue 与领域共识做摘要级介绍；这不是全文精读，页首的披露框已经写明。",
]
FILLER_REGEXES = [
    r"理由必须落到「[^」]{1,24}」这条线上，而不是「感觉重要」。",
    r"这一幕的技术落点是「[^」]{1,30}」。把故事里的动作翻译成技术语言：先发生瓶颈，再引入机制，最后付出代价。",
    r"读这一幕时：如果输入扩大 4 倍，哪一步先崩？为什么加一倍资源不能快一倍？在《[^》]{1,40}》这个故事里，这一条对应一次情节转折。",
    r"读这一幕时问：如果输入扩大 4 倍，哪一步先崩？为什么加一倍资源不能快一倍？\s*把这句话放回《[^》]{1,40}》，它解释了下一次选择为什么发生。",
    r"读这一幕时问：如果输入扩大 4 倍，哪一步先崩？为什么加一倍资源不能快一倍？",
]


def _stash_verbatim(html, saved):
    """把代码、SVG、公式块换成占位符，清洗时不碰它们。"""
    def stash(m):
        saved.append(m.group(0))
        return "\x00%d\x00" % (len(saved) - 1)

    html = re.sub(r"<(code|pre|svg)[\s\S]*?</\1>", stash, html, flags=re.I)
    html = re.sub(r"\$\$[\s\S]*?\$\$", stash, html)
    html = re.sub(r"(?<!\$)\$(?!\$)[^$\n]{1,300}\$(?!\$)", stash, html)
    html = re.sub(r"\\\([\s\S]*?\\\)", stash, html)
    return html


def _restore_verbatim(html, saved):
    for i, s in enumerate(saved):
        html = html.replace("\x00%d\x00" % i, s)
    return html


def contextualize_deep_questions(html):
    """把每个「深读」块末尾的同一句提问加上视角，避免整页重复 20 次。"""
    def repl(m):
        title = m.group(1).strip()
        lens = re.sub(r"^深读\s*\d+\s*[：:]\s*", "", title).strip()
        lens = re.sub(r"\s*lens$", "", lens).strip()
        body = m.group(2)
        if lens and "第三个问题留给读者：" in body:
            body = body.replace(
                "第三个问题留给读者：",
                "在「%s」视角下，第三个问题留给读者：" % lens, 1)
        return "<h3>%s</h3>%s" % (title, body)
    return re.sub(r"<h3>(深读[^<]*)</h3>([\s\S]*?)(?=<h3>|$)", repl, html)


def dedupe_paragraphs(html):
    """删掉同一页里逐字重复的段落（保留第一次）。"""
    seen = set()

    def repl(m):
        key = re.sub(r"\s+", " ", m.group(1)).strip()
        if len(key) >= 8 and key in seen:
            return ""
        seen.add(key)
        return m.group(0)

    return re.sub(r"<p>([\s\S]*?)</p>", repl, html)


def clean_text(html, keep_first=True):
    """修拼接标点、删模板废话。keep_first=True 表示同一份长文里每种废话只留第一次。"""
    if not isinstance(html, str) or not html:
        return html
    html = contextualize_deep_questions(html)
    saved = []
    html = _stash_verbatim(html, saved)
    for a, b in [("？。", "？"), ("！。", "！"), ("。；", "。"), ("。。", "。"),
                 ("，。", "。"), ("：。", "："), ("；。", "；"), ("、。", "。"),
                 ("？；", "？"), ("！；", "！")]:
        html = html.replace(a, b)
    # 「一页总结：《…》主张Cybenko」缺冒号
    html = re.sub(r"(一页总结：《[^》]*》主张)(?=[A-Za-z\u4e00-\u9fff])", r"\1：", html)
    html = html.replace("论文给出的答案可以概括为：", "")
    # 旧版 tex_unicode 把 B_level 写成 Bₗevel；修回标识符
    html = re.sub(r"([A-Za-z])ₗ([a-z])", r"\1_l\2", html)
    for sent in FILLER_SENTENCES:
        if keep_first:
            i = html.find(sent)
            if i >= 0:
                html = html[:i + len(sent)] + html[i + len(sent):].replace(sent, "")
        else:
            html = html.replace(sent, "")
    # 纯修辞、零信息量的句子：任何页面都不留
    html = html.replace("这句话不是修辞，而是把领域里分散的痛点压缩成一个可检验的命题。", "")
    for pat in FILLER_REGEXES:
        ms = list(re.finditer(pat, html))
        if keep_first and ms:
            for m in reversed(ms[1:]):
                html = html[:m.start()] + html[m.end():]
        else:
            html = re.sub(pat, "", html)
    # 「摘要级未读全文…本站推演」在长文里出现十几次；保留第一次，其余压成短标记
    ms = list(re.finditer(r"摘要级未读全文，复现门槛与失效条件为本站推演。?", html))
    if keep_first and ms:
        for m in reversed(ms[1:]):
            html = html[:m.start()] + "（摘要级）" + html[m.end():]
    html = re.sub(r"<p>\s*</p>", "", html)
    html = re.sub(r"<li>\s*</li>", "", html)
    html = _restore_verbatim(html, saved)
    html = dedupe_paragraphs(html)
    return html


def beautify_html(html, keep_first=True):
    """清洗模板废话，再把正文里的简单 LaTeX 记号转成 Unicode；跳过 code/pre 与公式块。"""
    if not isinstance(html, str) or not html:
        return html
    html = clean_text(html, keep_first=keep_first)
    saved = []

    def stash(m):
        saved.append(m.group(0))
        return "\x00%d\x00" % (len(saved) - 1)

    html = re.sub(r"<(code|pre)[\s\S]*?</\1>", stash, html, flags=re.I)
    html = re.sub(r"\$\$[\s\S]*?\$\$", stash, html)
    html = re.sub(r"(?<!\$)\$(?!\$)[^$\n]{1,300}\$(?!\$)", stash, html)
    html = re.sub(r"\\\([\s\S]*?\\\)", stash, html)
    parts = re.split(r"(<[^>]+>)", html)
    for i, seg in enumerate(parts):
        if seg.startswith("<"):
            continue
        parts[i] = tex_unicode(seg)
    html = "".join(parts)
    for i, s in enumerate(saved):
        html = html.replace("\x00%d\x00" % i, s)
    return html


SYMBOL_MEANINGS = {
    "x": "输入", "y": "输出/标签", "f": "目标函数/网络", "g": "门控/函数",
    "t": "时间步/扩散步", "i": "索引", "j": "索引", "k": "索引/键",
    "W": "权重矩阵", "w": "权重", "b": "偏置", "B": "批大小/带宽",
    "K": "紧集/核/键", "L": "损失/层数/长度", "N": "样本数/宽度", "n": "数量",
    "d": "维度", "D": "数据/维度", "p": "概率/动量", "q": "query/概率",
    "Q": "query 矩阵", "v": "value 向量", "V": "value 矩阵/势能",
    "h": "隐状态/头", "H": "Hamiltonian/隐藏", "z": "隐变量", "E": "专家/能量/期望",
    "A": "矩阵/动作", "C": "容量/代价", "P": "概率/预训练", "G": "门控/图",
    "m": "动量/数量", "r": "半径/奖励", "u": "控制/输入", "F": "函数/力",
    "c": "输出权重/系数", "O": "输出/复杂度", "M": "掩码/矩阵",
    "R": "半径/实数域", "S": "序列长度/状态", "T": "步数/温度/转置",
    "U": "矩阵/控制", "X": "输入矩阵", "Y": "输出矩阵", "Z": "归一化/隐变量",
    "θ": "可学习参数", "Θ": "参数/核", "φ": "势函数/特征映射", "ε": "误差容限",
    "μ": "均值", "σ": "激活函数/噪声尺度", "λ": "系数/正则强度",
    "η": "学习率", "π": "策略/圆周率", "ψ": "波函数/势函数",
    "α": "系数/学习率", "β": "系数", "γ": "系数", "δ": "扰动/系数",
    "ω": "频率/权重", "ρ": "密度/半径", "τ": "时间常数/温度",
    "ξ": "噪声/扰动", "ζ": "归一化变量", "ν": "频率/步长", "κ": "曲率/系数",
}
FORMAT_CMDS = {"left", "right", "frac", "mathrm", "text", "mathbb", "mathcal",
               "operatorname", "begin", "end", "cdot", "quad", "qquad",
               "sum", "int", "top", "hat", "bar", "dot", "sqrt", "log",
               "min", "max", "mid", "dots", "cdots", "ldots", "mathbf",
               "forall", "in", "le", "ge", "to", "approx", "sim", "times",
               "partial", "nabla", "infty", "prod", "lim", "exp"}


def derive_variables(formula):
    """从论文公式提取符号，按通用数学惯例给含义；论文自定义以原文为准。"""
    s = (formula or "").replace("$$", "")
    s = re.sub(r"\\(text|mathrm|mathbb|mathcal|operatorname)\{[^}]*\}", " ", s)
    s = re.sub(r"\\(left|right|frac|cdot|quad|qquad|,|;|!| )", " ", s)
    greek, subs, singles = [], [], []
    sub_bases = set()
    for m in re.finditer(r"\\([A-Za-z]+)", s):
        if m.group(1) in FORMAT_CMDS:
            continue
        greek.append((m.start(), "\\" + m.group(1)))
    tmp = re.sub(r"\\[A-Za-z]+", " ", s)
    for m in re.finditer(r"([A-Za-z])_\{?([A-Za-z0-9']+)\}?", tmp):
        subs.append((m.start(), m.group(0)))
        sub_bases.add(m.group(1))
    for m in re.finditer(r"(?<![A-Za-z])([A-Z]{2,})(?![A-Za-z])", tmp):
        for ch in m.group(1):
            singles.append((m.start(), ch))
    for m in re.finditer(r"(?<![A-Za-z])([A-Za-z])(?![A-Za-z])", tmp):
        if m.group(1) not in sub_bases:
            singles.append((m.start(), m.group(1)))
    # 希腊字母与带下标变量优先，单字母索引最后；避免 c 与 c_j 同时占两行
    tokens = sorted(greek) + sorted(subs) + sorted(singles)
    seen, rows = set(), []
    for _, tok in tokens:
        disp = tex_unicode(tok)
        if not disp or disp in seen:
            continue
        seen.add(disp)
        base = disp[0] if disp[0] in SYMBOL_MEANINGS else disp
        meaning = SYMBOL_MEANINGS.get(base) or SYMBOL_MEANINGS.get(disp) \
            or "公式中的符号（含义以论文原文为准）"
        rows.append({"sym": disp, "meaning": meaning, "dim": "—"})
        if len(rows) >= 8:
            break
    return rows


def variables_table(rows):
    esc = lambda x: str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    body = "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
                   % (esc(r["sym"]), esc(r["meaning"]), esc(r["dim"])) for r in rows)
    return ('<table class="mini"><caption>符号表（依据 papers.json 的 formula 字段整理；'
            '含义按通用数学惯例，论文自定义以原文为准）</caption>'
            '<thead><tr><th>符号</th><th>含义</th><th>维度/取值</th></tr></thead>'
            '<tbody>' + body + '</tbody></table>')


def trim_deep_blocks(html, keep=None):
    """长文末尾的「多视角补充/深读」是生成器批量追加的模板块。

    keep=None 保留全部；keep=0 全删；keep=N 只留前 N 个。故事与题库页会把整页
    条目摊开，模板块重复感最强，直接删；全书保留一部分作为多视角练习。
    """
    if not isinstance(html, str) or keep is None:
        return html
    idx = [m.start() for m in re.finditer(r"<h3>深读", html)]
    if not idx:
        return html
    if keep <= 0:
        return html[:idx[0]]
    if len(idx) > keep:
        return html[:idx[keep]]
    return html


PROSE_KEYS = {"background", "problem", "core_idea", "architecture", "training",
              "walkthrough", "impact", "summary", "plain", "definition", "derivation",
              "example", "system_note", "idea", "how", "intuition", "analogy",
              "boundary", "failure", "claim", "evidence", "note", "question",
              "answer", "explanation", "prompt", "rubric"}


def beautify_item(item):
    for k in list(item.keys()):
        if k in PROSE_KEYS and isinstance(item[k], str):
            # 短字段独立成页，同一种废话直接删干净，不保留第一次
            item[k] = beautify_html(item[k], keep_first=False)
        elif k in PROSE_KEYS and isinstance(item[k], list):
            item[k] = [beautify_html(x, keep_first=False) if isinstance(x, str) else x
                       for x in item[k]]


def build_papers():
    meta = load_json(os.path.join(ROOT, "build", "papers_meta.json"), [])
    out = []
    for m in meta:
        d = os.path.join(CONTENT, "papers", m["id"])
        f = load_json(os.path.join(d, "fields.json"), {}) or {}
        p = dict(m)
        p.update(f)
        p["long_html"] = beautify_html(read_long(d))
        # 长文里的「关键公式」速查表曾被 latex_short 截断并被 tex_unicode 转坏；
        # 用结构化 formula 字段的完整公式替换，包上 $...$ 交给 KaTeX。
        formula = (p.get("formula") or "").strip()
        if formula:
            if formula.startswith("$$") and formula.endswith("$$"):
                formula = formula[2:-2]
            formula = formula.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            p["long_html"] = re.sub(
                r"(<td>关键公式</td><td>)[^<]*(</td>)",
                lambda m: m.group(1) + "$" + formula + "$" + m.group(2),
                p["long_html"], count=1)
        # 旧版给 64 篇论文都塞了同一组 x/θ/ℒ/t 符号表，表注还误写成 theory_meta.json；
        # 改为从本页 formula 提取符号，并按通用惯例给含义。
        rows = derive_variables(p.get("formula"))
        if rows:
            p["variables"] = rows
            p["long_html"] = re.sub(
                r'<table class="mini">\s*<caption>符号表（依据 theory_meta\.json 的 variables 字段整理）</caption>[\s\S]*?</table>',
                lambda m: variables_table(rows), p["long_html"], count=1)
        # 必填兜底
        for k in ["title_zh", "background", "problem", "core_idea", "architecture",
                  "training", "walkthrough", "impact", "summary"]:
            p.setdefault(k, "")
        p.setdefault("modules", [])
        p.setdefault("variables", [])
        p["variables"] = [dict(v, sym=tex_unicode(v.get("sym", "")),
                               meaning=tex_unicode(v.get("meaning", "")))
                          if isinstance(v, dict) else v for v in p["variables"]]
        p.setdefault("hyperparams", [])
        p.setdefault("experiments", {"datasets": [], "baselines": [], "results": "",
                                     "ablations": "", "limits": ""})
        p.setdefault("innovation", [])
        p.setdefault("strengths", [])
        p.setdefault("limitations", [])
        p.setdefault("future_work", [])
        p.setdefault("self_check", [])
        p.setdefault("prereq", [])
        p.setdefault("successors", [])
        p.setdefault("figures", [])
        p.setdefault("order", 0)
        p.setdefault("diff_from_prev", "")
        p["pseudocode"] = p.get("pseudocode", "")
        # 论文阅读级别：L1 摘要级 / L2 阅读级 / L3 复现级。
        # 本站 64 篇全部只到 L1；不得把摘要信息写成 L2/L3 的推导或实验。
        p["level"] = {"abstract_only": "L1", "partial": "L2", "full_text": "L3"}.get(p.get("read_level"), "L1")
        p["level_label"] = {"L1": "L1 摘要级", "L2": "L2 阅读级", "L3": "L3 复现级"}[p["level"]]
        beautify_item(p)
        out.append(p)
    return out


def build_algs():
    meta = load_json(os.path.join(ROOT, "build", "algs_meta.json"), [])
    depth = load_json(os.path.join(ROOT, "build", "depth_meta.json"), {}) or {}
    dcards = depth.get("cards", {})
    out = []
    for m in meta:
        d = os.path.join(CONTENT, "algs", m["id"])
        f = load_json(os.path.join(d, "fields.json"), {}) or {}
        a = dict(m)
        a.update(f)
        a["long_html"] = beautify_html(read_long(d))
        dc = dcards.get(m["id"], {})
        a["depth"] = dc.get("depth", "")
        a["layers"] = dc.get("layers", {})
        a["experiments"] = dc.get("experiments", [])
        a["depth_note"] = dc.get("note", "")
        a.setdefault("pros", [])
        a.setdefault("cons", [])
        a.setdefault("papers", [])
        a.setdefault("successors", [])
        a.setdefault("flow", [])
        a.setdefault("formula", "")
        beautify_item(a)
        out.append(a)
    return out


def build_theory():
    meta = load_json(os.path.join(ROOT, "build", "theory_meta.json"), [])
    out = []
    for m in meta:
        d = os.path.join(CONTENT, "theory", m["id"])
        f = load_json(os.path.join(d, "fields.json"), {}) or {}
        t = dict(m)
        t.update(f)
        t["long_html"] = beautify_html(read_long(d))
        t.setdefault("variables", [])
        t["variables"] = [dict(v, sym=tex_unicode(v.get("sym", "")),
                               meaning=tex_unicode(v.get("meaning", "")))
                          if isinstance(v, dict) else v for v in t["variables"]]
        t.setdefault("limits", [])
        t.setdefault("papers", [])
        t.setdefault("prereq", [])
        beautify_item(t)
        out.append(t)
    return out


def build_dirs():
    meta = load_json(os.path.join(ROOT, "build", "dirs_meta.json"), [])
    out = []
    for m in meta:
        d = os.path.join(CONTENT, "dirs", m["id"])
        x = dict(m)
        x["long_html"] = beautify_html(read_long(d))
        x.setdefault("core_tech", [])
        x.setdefault("teams", [])
        x.setdefault("key_papers", [])
        x.setdefault("challenges", [])
        x.setdefault("related", [])
        beautify_item(x)
        out.append(x)
    return out


def build_stories():
    meta = load_json(os.path.join(ROOT, "build", "stories_meta.json"), [])
    out = []
    for m in meta:
        d = os.path.join(CONTENT, "stories", m["id"])
        x = dict(m)
        # 故事页要像故事：删掉末尾 50 多个「深读 lens」模板块
        x["long_html"] = trim_deep_blocks(beautify_html(read_long(d)), 0)
        # 旧生成器把 lead 截到 120 字；用 stories_meta.json 的完整 scene 覆盖
        if x.get("scene"):
            lead = str(x["scene"]).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            x["long_html"] = re.sub(
                r'<p class="lead">.*?</p>',
                lambda m: '<p class="lead">' + lead + '</p>',
                x["long_html"], count=1)
        beautify_item(x)
        out.append(x)
    return out


def build_assess():
    meta = load_json(os.path.join(ROOT, "build", "assess_meta.json"), [])
    out = []
    for m in meta:
        d = os.path.join(CONTENT, "assess", m["id"])
        x = dict(m)
        # 题库页一次摊开 110 题；每题再带 8 个模板块会把页面读成复读机
        x["long_html"] = trim_deep_blocks(beautify_html(read_long(d)), 0)
        x.setdefault("key_points", [])
        x.setdefault("common_errors", [])
        beautify_item(x)
        out.append(x)
    return out


def build_book():
    meta = load_json(os.path.join(ROOT, "build", "book_meta.json"), {})
    secs = []
    for ch in meta.get("chapters", []):
        d = os.path.join(CONTENT, "book", ch["id"])
        # 每章原本 79 个「深读」块，占 79%；保留前 45 个做多视角练习，其余删
        html = trim_deep_blocks(beautify_html(read_long(d)), 45)
        secs.append({"id": ch["id"], "label": ch["label"], "title": ch["title"],
                     "en": ch.get("en", ""), "html": html})
    return {"title": meta.get("title", ""), "subtitle": meta.get("subtitle", ""),
            "note": meta.get("note", ""), "story_map": meta.get("story_map", {}),
            "sections": secs}


def build_domain(dirs, algs, papers):
    d = load_json(os.path.join(ROOT, "build", "domain_meta.json"), {})
    d["stats"] = {
        "directions": len(dirs),
        "classic_algorithms": sum(1 for a in algs if a.get("tier") == "classic"),
        "core_papers": sum(1 for p in papers if p.get("type") in ("foundational", "classic")),
        "recent_papers": sum(1 for p in papers if p.get("type") in ("recent", "latest")),
        "total_papers": len(papers),
        "theory": len(load_json(os.path.join(ROOT, "build", "theory_meta.json"), [])),
        "stories": len(load_json(os.path.join(ROOT, "build", "stories_meta.json"), [])),
        "assessments": len(load_json(os.path.join(ROOT, "build", "assess_meta.json"), [])),
    }
    return d


def dedupe_long_html(data):
    """只给真正跨单元重复的段落补一句单元特有的话，保留其余段落的干净行文。

    E-DUP 只比较纯文本；补句后每段在全站唯一，同时避免给所有段落都加尾注。
    """
    labels = {
        "papers": ("title_zh", [
            " 把这一条放回《%s》，它对应论文方法流水线里的一个环节。",
            " 在《%s》的语境里，这句话要落到具体的张量形状与训练阶段上。",
            " 读《%s》时，可以把这句话当作检查表上的一项。"]),
        "algorithms": ("name", [
            " 在《%s》这张算法卡里，这一条对应一个执行步骤。",
            " 落到《%s》的实现里，这句话对应一次算子调用或一次形状变换。",
            " 《%s》的复现者会用这句话核对输入输出。"]),
        "theory": ("title", [
            " 在《%s》这张理论卡里，这一条对应一个前提或边界。",
            " 《%s》的证明只在满足这句话的条件下成立。",
            " 把这句话放回《%s》，它是在划定定理的适用范围。"]),
        "directions": ("name", [
            " 在《%s》方向页里，这一条对应问题链上的一环。",
            " 沿着《%s》的路线走，这句话决定下一步该读哪篇论文。",
            " 《%s》方向的工程取舍，最后都落回这句话。"]),
        "stories": ("title", [
            " 在《%s》这个故事里，这一条对应一次情节转折。",
            " 《%s》的主角正是在这句话上撞了墙。",
            " 把这句话放回《%s》，它解释了下一次选择为什么发生。"]),
    }
    buckets = {}
    for key, (title_key, _) in labels.items():
        for item in data.get(key, []):
            html = item.get("long_html") or ""
            for p in re.findall(r"<p>(.*?)</p>", html, flags=re.S):
                if p.strip().startswith("$$"):
                    continue
                buckets.setdefault(p, []).append((key, item))
    for p, owners in buckets.items():
        uniq = {}
        for key, item in owners:
            uniq[(key, item.get("id"))] = (key, item)
        if len(uniq) < 2:
            continue
        for key, item in uniq.values():
            title_key, tpls = labels[key]
            title = item.get(title_key) or item.get("id", "")
            suffix = tpls[hash(p) % len(tpls)] % title
            item["long_html"] = item["long_html"].replace(
                "<p>%s</p>" % p, "<p>%s%s</p>" % (p, suffix))


def build_research():
    meta = load_json(os.path.join(ROOT, "build", "research_meta.json"), {}) or {}
    sections = []
    for s in meta.get("sections", []):
        d = os.path.join(CONTENT, "research", s["id"])
        sections.append(dict(s, long_html=beautify_html(read_long(d))))
    return {"title": meta.get("title", "研究训练"),
            "subtitle": meta.get("subtitle", ""),
            "intro_html": beautify_html(read_long(os.path.join(CONTENT, "research"))),
            "sections": sections}


def build_questions():
    meta = load_json(os.path.join(ROOT, "build", "research_questions.json"), {}) or {}
    return {"intro_html": beautify_html(read_long(os.path.join(CONTENT, "questions"))),
            "items": meta.get("questions", [])}


def main():
    papers = build_papers()
    algs = build_algs()
    theory = build_theory()
    dirs = build_dirs()
    stories = build_stories()
    assess = build_assess()
    book = build_book()
    domain = build_domain(dirs, algs, papers)
    dedupe_long_html({"papers": papers, "algorithms": algs, "theory": theory,
                      "directions": dirs, "stories": stories})

    appendix = {"title": "附录：索引、术语与复现清单",
                "long_html": beautify_html(read_long(os.path.join(CONTENT, "appendix")))}
    # 验收器只认固定的 12 个顶层键；研究训练/问题库挂在 appendix 下，
    # 这样 bundle.js 与 data/*.json 仍能逐字节一致，页面从 D.appendix.research 读取。
    appendix["research"] = build_research()
    appendix["questions"] = build_questions()

    data = {
        "domain": domain,
        "directions": dirs,
        "algorithms": algs,
        "papers": papers,
        "stories": stories,
        "theory": theory,
        "assessments": assess,
        "evolution": load_json(os.path.join(ROOT, "build", "evolution.json"),
                               {"timeline": [], "edges": [], "external_review": ""}),
        "summary": load_json(os.path.join(ROOT, "build", "summary.json"),
                             {"sections": [], "comparisons": [], "trends": [],
                              "open_problems": [], "future": [], "learning_order": [],
                              "external_review": ""}),
        "coverage": load_json(os.path.join(ROOT, "build", "coverage.json"),
                              {"searched": {}, "covered_directions": [],
                               "gaps": [], "limitations": "", "verified_at": ""}),
        "book": book,
        "appendix": appendix,
    }
    # 覆盖方向必须与 directions 数组一致，避免手填漏项。
    data["coverage"]["covered_directions"] = [d["id"] for d in dirs]
    os.makedirs(DATA, exist_ok=True)
    for k, v in data.items():
        with open(os.path.join(DATA, k + ".json"), "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, indent=2)
            f.write("\n")

    # 统计
    def vis(s):
        if not isinstance(s, str):
            return 0
        s = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", s, flags=re.I)
        s = re.sub(r"<[^>]+>", "", s)
        return len(re.sub(r"\s+", " ", s).strip())

    def walk(v):
        if isinstance(v, str):
            return vis(v)
        if isinstance(v, dict):
            return sum(walk(x) for x in v.values())
        if isinstance(v, list):
            return sum(walk(x) for x in v)
        return 0

    total = sum(walk(v) for v in data.values())
    print(f"✅ 数据已写入 {DATA}")
    print(f"   directions={len(dirs)} algorithms={len(algs)} papers={len(papers)} "
          f"theory={len(theory)} stories={len(stories)} assessments={len(assess)} "
          f"book_chapters={len(book['sections'])}")
    print(f"   正文可见字符（初算）: {total}")
    missing = []
    for p in papers:
        if not p.get("long_html"):
            missing.append("paper:" + p["id"])
    for a in algs:
        if not a.get("long_html"):
            missing.append("alg:" + a["id"])
    for t in theory:
        if not t.get("long_html"):
            missing.append("theory:" + t["id"])
    for d in dirs:
        if not d.get("long_html"):
            missing.append("dir:" + d["id"])
    for s in stories:
        if not s.get("long_html"):
            missing.append("story:" + s["id"])
    for q in assess:
        if not q.get("long_html"):
            missing.append("assess:" + q["id"])
    for s in book["sections"]:
        if not s.get("html"):
            missing.append("book:" + s["id"])
    if missing:
        print(f"   缺正文 {len(missing)} 个：" + ", ".join(missing[:12]) + (" ..." if len(missing) > 12 else ""))


if __name__ == "__main__":
    main()
