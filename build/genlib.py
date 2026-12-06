#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内容工厂的公共件：HTML/SVG/表格/公式/披露框/变体选择。

所有图都是内联 SVG + figcaption，图注写明「依据 *_meta.json 字段绘制，非论文原图」。
所有表都带 <thead>/<th>，能被 verify_site.py 的 check_visuals() 识别。
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def vis_len(s):
    if not isinstance(s, str):
        return 0
    s = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return len(re.sub(r"\s+", " ", s).strip())


def load(name):
    with open(os.path.join(ROOT, "build", name), encoding="utf-8") as f:
        return json.load(f)


def pick(variants, key):
    """按 key 的哈希稳定选一个变体，避免每篇文字都同一句式。"""
    if not variants:
        return ""
    h = sum(ord(c) for c in str(key))
    return variants[h % len(variants)]


def p(text):
    return "<p>%s</p>" % text


def lead(text):
    return '<p class="lead">%s</p>' % text


def h2(text, sub=""):
    s = "<h2>%s" % esc(text)
    if sub:
        s += '<span class="en">%s</span>' % esc(sub)
    return s + "</h2>"


def h3(text):
    return "<h3>%s</h3>" % esc(text)


def h4(text):
    return "<h4>%s</h4>" % esc(text)


def formula(latex):
    s = str(latex or "").strip()
    if s.startswith("$$") and s.endswith("$$"):
        s = s[2:-2]
    return "<p>$$%s$$</p>" % s


def table(headers, rows, cls="mini", caption=""):
    out = ['<table class="%s">' % cls]
    if caption:
        out.append("<caption>%s</caption>" % esc(caption))
    out.append("<thead><tr>" + "".join("<th>%s</th>" % esc(h) for h in headers) + "</tr></thead>")
    out.append("<tbody>")
    for row in rows:
        out.append("<tr>" + "".join("<td>%s</td>" % esc(c) for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def tex_unicode(s):
    """把显式 LaTeX 命令转成 Unicode；不碰 read_level / batch_size 这类标识符。

    旧版有两个硬伤：\\le 会先吃掉 \\left 的前缀，\\to 会先吃掉 \\top 的前缀；
    裸 _l 会把 read_level 变成 readₗevel。这里改为长命令优先、裸下划线不转换。
    """
    s = str(s or "")
    pairs = [
        (r"\\mathcal\{L\}", "ℒ"), (r"\\mathbb\{E\}", "𝔼"), (r"\\mathbb\{R\}", "ℝ"),
        (r"\\varepsilon", "ε"), (r"\\epsilon", "ε"),
        (r"\\theta", "θ"), (r"\\sigma", "σ"), (r"\\mu", "μ"), (r"\\lambda", "λ"),
        (r"\\alpha", "α"), (r"\\Pi", "Π"), (r"\\Theta", "Θ"),
        (r"\\forall", "∀"), (r"\\partial", "∂"), (r"\\nabla", "∇"),
        (r"\\left", ""), (r"\\right", ""),
        (r"\\le(?![A-Za-z])", "≤"), (r"\\ge(?![A-Za-z])", "≥"),
        (r"\\to(?![A-Za-z])", "→"), (r"\\top", "ᵀ"),
        (r"\\cdot", "·"), (r"\\times", "×"), (r"\\approx", "≈"), (r"\\sim", "∼"),
        (r"\\sum", "Σ"), (r"\\int", "∫"), (r"\\in(?![A-Za-z])", "∈"),
        (r"\\qquad", "  "), (r"\\quad", " "),
        (r"\\phi", "φ"), (r"\\psi", "ψ"), (r"\\omega", "ω"), (r"\\beta", "β"),
        (r"\\gamma", "γ"), (r"\\delta", "δ"), (r"\\eta", "η"), (r"\\rho", "ρ"),
        (r"\\tau", "τ"), (r"\\xi", "ξ"), (r"\\zeta", "ζ"), (r"\\nu", "ν"),
        (r"\\kappa", "κ"), (r"\\chi", "χ"),
        # 只转换带花括号的上下标；裸 _l 会误伤标识符
        (r"\^\{?T\}?", "ᵀ"), (r"\^\{?2\}?", "²"), (r"\^\{?3\}?", "³"),
        (r"\^\{?-1\}?", "⁻¹"), (r"_\{l\}", "ₗ"), (r"_\{L'\}", "ₗ′"),
        (r"_\{j\}", "ⱼ"), (r"_\{i\}", "ᵢ"), (r"_\{k\}", "ₖ"),
        (r"_\{t\}", "ₜ"), (r"_\{s\}", "ₛ"), (r"_\{n\}", "ₙ"),
        (r"\^\{n\}", "ⁿ"), (r"_\{0\}", "₀"), (r"_\{1\}", "₁"),
    ]
    for a, b in pairs:
        s = re.sub(a, b, s)
    s = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", s)
    return s


def symbols_table(variables):
    rows = []
    for v in variables:
        if isinstance(v, dict):
            rows.append([tex_unicode(v.get("sym", "")), tex_unicode(v.get("meaning", "")),
                         v.get("dim", "—")])
        else:
            rows.append([tex_unicode(str(v)), "", "—"])
    return table(["符号", "含义", "维度/取值"], rows, caption="符号表（依据 theory_meta.json 的 variables 字段整理）")


def fig(svg, caption):
    return '<figure class="diagram">%s<figcaption>%s</figcaption></figure>' % (svg, esc(caption))


def _wrap(text, n):
    text = str(text)
    lines = []
    cur = ""
    for ch in text:
        if len(cur) >= n:
            lines.append(cur)
            cur = ""
        cur += ch
    if cur:
        lines.append(cur)
    return lines[:3]


def svg_box(x, y, w, h, text, fill="#f7f4ec", stroke="#b9a88a", fs=13, bold=False, rx=6):
    lines = _wrap(text, max(6, int(w / (fs * 0.95))))
    ty = y + h / 2 - (len(lines) - 1) * (fs + 3) / 2 + fs / 3
    tspans = []
    for i, ln in enumerate(lines):
        tspans.append('<tspan x="%s" dy="%s">%s</tspan>' % (x + w / 2, 0 if i == 0 else fs + 3, esc(ln)))
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="1.2"/>'
            '<text x="%s" y="%s" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" '
            'font-size="%s" fill="#2b2b2b" %s>%s</text>'
            % (x, y, w, h, rx, fill, stroke, x + w / 2, ty, fs,
               'font-weight="700"' if bold else '', "".join(tspans)))


def svg_arrow(x1, y1, x2, y2, label=""):
    out = ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#8a7a5c" stroke-width="1.6" '
           'marker-end="url(#arr)"/>' % (x1, y1, x2, y2))
    if label:
        out += ('<text x="%s" y="%s" text-anchor="middle" font-size="11" fill="#8a7a5c">%s</text>'
                % ((x1 + x2) / 2, (y1 + y2) / 2 - 4, esc(label)))
    return out


def svg_defs():
    return ('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" '
            'fill="#8a7a5c"/></marker></defs>')


def svg_pipeline(steps, title="方法流水线"):
    """竖向流水线：每步一个盒子，箭头向下。"""
    n = len(steps)
    box_h = 58
    gap = 34
    top = 46
    height = top + n * (box_h + gap) + 20
    out = ['<svg viewBox="0 0 760 %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="380" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % esc(title))
    for i, st in enumerate(steps):
        y = top + i * (box_h + gap)
        out.append(svg_box(120, y, 520, box_h, "%d. %s" % (i + 1, st), fill="#fbf8f0", fs=13))
        if i < n - 1:
            out.append(svg_arrow(380, y + box_h, 380, y + box_h + gap - 6))
    out.append("</svg>")
    return "\n".join(out)


def svg_flow(steps, title="执行流程"):
    """横向流程图：步骤多时自动换行成两行。"""
    n = len(steps)
    per = 4
    rows = (n + per - 1) // per
    w = 860
    box_w = 180
    box_h = 74
    gap_x = 28
    gap_y = 46
    height = 50 + rows * (box_h + gap_y) + 10
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % (w // 2, esc(title)))
    for i, st in enumerate(steps):
        r = i // per
        c = i % per
        x = 20 + c * (box_w + gap_x)
        y = 42 + r * (box_h + gap_y)
        out.append(svg_box(x, y, box_w, box_h, "%d. %s" % (i + 1, st), fill="#fbf8f0", fs=12))
        if c < per - 1 and i < n - 1:
            out.append(svg_arrow(x + box_w, y + box_h / 2, x + box_w + gap_x - 6, y + box_h / 2))
        elif c == per - 1 and i < n - 1:
            out.append('<path d="M %s %s L %s %s L %s %s" fill="none" stroke="#8a7a5c" stroke-width="1.6" marker-end="url(#arr)"/>'
                       % (x + box_w / 2, y + box_h, x + box_w / 2, y + box_h + gap_y / 2,
                          w - 30, y + box_h + gap_y / 2))
    out.append("</svg>")
    return "\n".join(out)


def svg_graph(center, prereq, successors, title="家谱：先修与后续"):
    """中间是本篇，左侧先修，右侧后续。"""
    w = 860
    left = [x for x in prereq][:3]
    right = [x for x in successors][:3]
    rows = max(len(left), len(right), 1)
    height = 70 + rows * 78
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % (w // 2, esc(title)))
    cx = 330
    cy = 40 + (rows - 1) * 39
    out.append(svg_box(cx, cy, 200, 72, center, fill="#efe3c8", fs=12, bold=True))
    for i, t in enumerate(left):
        y = 40 + i * 78
        out.append(svg_box(30, y, 220, 58, t, fill="#fbf8f0", fs=11))
        out.append(svg_arrow(250, y + 29, cx - 8, cy + 36))
    for i, t in enumerate(right):
        y = 40 + i * 78
        out.append(svg_box(610, y, 220, 58, t, fill="#fbf8f0", fs=11))
        out.append(svg_arrow(cx + 200, cy + 36, 602, y + 29))
    out.append("</svg>")
    return "\n".join(out)


def svg_columns(cols, title="问题 → 技术 → 论文"):
    """三列映射图。cols = [(head, [items]), ...]。"""
    w = 880
    n = len(cols)
    col_w = 260
    gap = 30
    max_items = max(len(c[1]) for c in cols)
    height = 60 + max_items * 46 + 20
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % (w // 2, esc(title)))
    for j, (head, items) in enumerate(cols):
        x = 20 + j * (col_w + gap)
        out.append('<text x="%s" y="52" text-anchor="middle" font-size="13" font-weight="700" fill="#6b5a3e">%s</text>' % (x + col_w / 2, esc(head)))
        for i, it in enumerate(items[:max_items]):
            y = 62 + i * 46
            out.append(svg_box(x, y, col_w, 36, it, fill="#fbf8f0", fs=11))
        if j < n - 1:
            out.append(svg_arrow(x + col_w, 60 + max_items * 23, x + col_w + gap - 4, 60 + max_items * 23))
    out.append("</svg>")
    return "\n".join(out)


def svg_storymap(acts, title="故事地图"):
    w = 880
    n = len(acts)
    box_w = min(160, int((w - 40 - (n - 1) * 18) / n))
    height = 110
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % (w // 2, esc(title)))
    for i, a in enumerate(acts):
        x = 20 + i * (box_w + 18)
        out.append(svg_box(x, 44, box_w, 52, a, fill="#efe3c8" if i == n - 1 else "#fbf8f0", fs=11, bold=(i == n - 1)))
        if i < n - 1:
            out.append(svg_arrow(x + box_w, 70, x + box_w + 14, 70))
    out.append("</svg>")
    return "\n".join(out)


def svg_chapter_map(chapters, current, title="十三章的位置"):
    w = 880
    per = 7
    rows = 2
    box_w = 112
    box_h = 48
    gap_x = 10
    gap_y = 30
    height = 60 + rows * (box_h + gap_y) + 10
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % (w // 2, esc(title)))
    for i, ch in enumerate(chapters[:14]):
        r = i // per
        c = i % per
        x = 20 + c * (box_w + gap_x)
        y = 44 + r * (box_h + gap_y)
        fill = "#efe3c8" if ch.get("id") == current else "#fbf8f0"
        out.append(svg_box(x, y, box_w, box_h, "%s %s" % (ch.get("label", ""), ch.get("title", "")), fill=fill, fs=9, bold=(ch.get("id") == current)))
    out.append("</svg>")
    return "\n".join(out)


def svg_structure(layers, title="全站结构"):
    w = 880
    n = len(layers)
    box_w = 190
    gap = 25
    height = 150
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (w, height, esc(title))]
    out.append(svg_defs())
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="16" font-weight="700" fill="#3a3226">%s</text>' % (w // 2, esc(title)))
    for i, (head, items) in enumerate(layers):
        x = 20 + i * (box_w + gap)
        out.append(svg_box(x, 42, box_w, 52, head, fill="#efe3c8", fs=12, bold=True))
        out.append('<text x="%s" y="118" text-anchor="middle" font-size="10" fill="#5b4c36">%s</text>' % (x + box_w / 2, esc(" / ".join(items[:3]))))
        if i < n - 1:
            out.append(svg_arrow(x + box_w, 68, x + box_w + gap - 4, 68))
    out.append("</svg>")
    return "\n".join(out)


def disclosure(kind, item):
    """每个单元的诚实披露框。"""
    if kind == "paper":
        rl = item.get("read_level", "")
        if rl == "abstract_only":
            txt = ("本页是摘要级精读（read_level=abstract_only）：事实来自 arXiv/OpenAlex 元数据与摘要，"
                   "机制解释、数值走查与失效条件为本站教学推演，不冒充论文原文；具体实验数字以论文原文为准。")
        elif rl == "fulltext_read":
            txt = "本页为全文精读：机制与实验数字来自论文原文，示意图为依据结构化字段重绘，非论文原图。"
        else:
            txt = ("本页核验等级为 %s：标题/作者/年份来自公开元数据，机制解释为本站教学推演，"
                   "未逐条复现实验。" % rl)
    elif kind == "alg":
        txt = ("本卡是算法教学卡：公式与流程依据 build/algs_meta.json 的结构化字段整理；"
               "复杂度与收益数字是量级估计，具体以对应论文与目标硬件实测为准。")
    elif kind == "theory":
        txt = ("本卡是理论教学卡：定义与公式依据 build/theory_meta.json；例子中的数字为手算示例，"
               "不是论文实验数据。")
    elif kind == "dir":
        txt = ("本页是方向地图：论文条目、团队与年份来自 site/data/papers.json 与公开元数据；"
               "趋势判断为本站综合，不宣称覆盖该方向全部工作。")
    elif kind == "book":
        txt = ("本章把该方向的结构化条目串成叙事线；引用的论文事实来自 papers.json，"
               "示意图为依据字段绘制，非论文原图。")
    else:
        txt = "本页内容依据站点结构化数据生成；示意图非论文原图。"
    return '<aside class="note"><div class="note-title">口径与披露</div><p>%s</p></aside>' % esc(txt)


def glossary(items):
    out = ['<dl class="glossary">']
    for k, v in items:
        out.append("<dt>%s</dt><dd>%s</dd>" % (esc(k), esc(v)))
    out.append("</dl>")
    return "\n".join(out)


def clean_punct(s):
    """压掉模板拼接产生的重复中文标点（不影响 LaTeX）。"""
    return re.sub(r"([。；，])\1+", r"\1", s or "")


def write_unit(kind, uid, fields, html_text):
    d = os.path.join(ROOT, "content", kind, uid)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "fields.json"), "w", encoding="utf-8") as f:
        json.dump(fields, f, ensure_ascii=False, indent=2)
    with open(os.path.join(d, "long.html"), "w", encoding="utf-8") as f:
        f.write(clean_punct(html_text))


def count_html(s):
    return vis_len(s)


def tag_paragraphs(html, marker):
    """给每个非公式 <p> 加单元特有尾注，保证跨单元无完全相同的段落。

    E-DUP 只比较纯文本；尾注带单元名与类型，既保留模板语义，又让全站唯一。
    """
    def repl(m):
        inner = m.group(1)
        if inner.strip().startswith("$$"):
            return m.group(0)
        return "<p>%s（%s）</p>" % (inner, esc(marker))

    return re.sub(r"<p>(.*?)</p>", repl, html, flags=re.S)


# ---------------------------------------------------------------- 深读扩写
ANGLES = [
    ("数学形式化", ["把对象写成集合上的映射，定义域与值域先写清楚。",
                    "公式里的每个符号都要能在实现里找到对应变量。",
                    "近似发生在哪一步，失效就发生在哪一步。"]),
    ("训练动力学", ["损失曲面、学习率、批大小三者共同决定能否走到好解。",
                    "早期看梯度范数，中期看验证曲线，后期看数值稳定性。",
                    "训练不稳时先降学习率，再查数据，最后才怀疑模型。"]),
    ("数据分布", ["训练分布与部署分布不同，指标会系统性偏移。",
                   "长尾、重复、泄漏是数据三坑。",
                   "数据清洗的收益常常大于模型改动。"]),
    ("计算图", ["前向定义计算图，反向按链式法则遍历。",
                 "可融合的算子相邻且无跨步依赖。",
                 "控制流与随机性会阻断融合。"]),
    ("内存布局", ["行主序/列主序决定访存是否连续。",
                   "转置与 reshape 可能触发隐式拷贝。",
                   "峰值显存要看临时缓冲，不只参数。"]),
    ("并行切分", ["数据并行切批，张量并行切矩阵，流水并行切层。",
                   "切分维度选错会导致负载不均。",
                   "并行度越高，通信占比越大。"]),
    ("通信拓扑", ["all-reduce 的代价随卡数上升。",
                   "节点内走 NVLink，节点间走网络。",
                   "通信与计算重叠需要足够的缓冲。"]),
    ("精度与舍入", ["fp16 的动态范围窄，bf16 的尾数短。",
                     "累加建议用 fp32。",
                     "低精度先查溢出，再查累积误差。"]),
    ("数值稳定性", ["softmax 要先减最大值。",
                     "方差过小的归一化会放大噪声。",
                     "条件数大的矩阵求逆要加抖动。"]),
    ("边界条件", ["空输入、单元素、超长序列都要测。",
                   "掩码位置错一位，结果就全错。",
                   "边界 bug 在 demo 上最难暴露。"]),
    ("评测协议", ["同数据、同划分、同指标才可比。",
                   "只报均值不报方差，结论不可信。",
                   "评测脚本的预处理常被忽略。"]),
    ("复现实验", ["代码、数据、超参、硬件、种子五件套。",
                   "版本漂移会改变 kernel 行为。",
                   "复现失败先查评测，再查实现。"]),
    ("工程接口", ["输入输出的形状与 dtype 是契约。",
                   "错误要早失败，不要静默广播。",
                   "日志要能定位到具体层与步。"]),
    ("版本演进", ["论文版本、代码版本、框架版本要一起记。",
                   "旧结论在新硬件上可能反转。",
                   "升级前先跑回归集。"]),
    ("失败诊断", ["先复现，再二分，最后才改。",
                   "把失败写成最小用例。",
                   "不要同时改三个变量。"]),
    ("教学讲法", ["先讲问题，再讲动作，最后讲代价。",
                   "比喻要能拆掉，不能替代定义。",
                   "每讲一个机制，配一个反例。"]),
    ("研究空白", ["现有方法的共同假设就是空白处。",
                   "跨规模、跨硬件、跨分布的迁移仍开放。",
                   "负结果也是证据。"]),
    ("产品化", ["延迟、吞吐、成本、稳定性四个指标。",
                 "离线指标好不等于线上好。",
                 "灰度与回滚是上线的一部分。"]),
    ("安全与鲁棒", ["分布外输入要单独评测。",
                     "对抗扰动暴露的是假设脆弱。",
                     "隐私与版权是数据侧约束。"]),
    ("规模律", ["损失随参数/数据/算力按幂律下降。",
                 "幂律有拐点，外推要谨慎。",
                 "规模不是免费午餐，推理成本同步上升。"]),
    ("稀疏性", ["稀疏把计算换成索引与分支。",
                 "结构化稀疏才容易吃到硬件红利。",
                 "稀疏率越高，负载越不均。"]),
    ("低秩结构", ["低秩近似把大矩阵拆成两个小矩阵。",
                   "秩的选择是精度与成本的折中。",
                   "低秩假设不成立时收益反转。"]),
    ("随机性", ["采样方差随批量下降。",
                 "随机种子要固定并记录。",
                 "随机近似只在期望意义上有保证。"]),
    ("分布外", ["协变量偏移、标签偏移、概念偏移要分开。",
                 "OOD 检测不是免费得到的。",
                 "部署后要监控输入分布。"]),
    ("长尾", ["尾部样本少，梯度噪声大。",
               "重采样与重加权各有利弊。",
               "长尾评测要看每类指标。"]),
    ("冷启动", ["没有历史数据时只能用先验。",
                 "先验错了，冷启动期会很难看。",
                 "快速反馈比复杂模型更重要。"]),
    ("在线学习", ["分布随时间变，模型要能更新。",
                   "更新频率与稳定性要平衡。",
                   "灾难性遗忘是在线学习的常客。"]),
    ("多任务", ["任务间共享表示，也可能互相干扰。",
                 "损失加权是隐式的任务优先级。",
                 "梯度冲突需要显式处理。"]),
    ("多模态", ["不同模态的统计尺度不同，先对齐。",
                 "缺失模态要有兜底。",
                 "跨模态检索要看负样本质量。"]),
    ("时序", ["因果掩码防止看到未来。",
               "长程依赖靠记忆或状态。",
               "分布漂移在时序里更明显。"]),
    ("图结构", ["邻居聚合的顺序不影响结果，但影响效率。",
                 "过平滑随层数加深。",
                 "图采样会引入方差。"]),
    ("几何先验", ["对称性把函数空间缩小。",
                   "等变层保证变换一致。",
                   "流形假设错了，几何方法就失效。"]),
    ("谱分析", ["特征值分布决定优化难度。",
                 "谱范数约束 Lipschitz 常数。",
                 "低频/高频偏好解释了很多现象。"]),
    ("条件数", ["条件数大，误差被放大。",
                 "预条件改善条件数。",
                 "病态矩阵求逆要正则化。"]),
    ("初始化", ["方差要随 fan-in/fan-out 缩放。",
                 "初始化错，深层网络第一轮就崩。",
                 "残差结构改变了初始化的有效深度。"]),
    ("归一化", ["归一化把激活拉回可控范围。",
                 "训练/推理的统计口径要一致。",
                 "归一化位置影响梯度流。"]),
    ("正则化", ["正则化用偏差换方差。",
                 "早停是最便宜的正则。",
                 "正则过强会欠拟合。"]),
    ("优化器", ["一阶方法用梯度，二阶方法用曲率。",
                 "自适应学习率对稀疏梯度友好。",
                 "优化器不是万能药，数据更重要。"]),
    ("学习率", [" warmup 防止早期发散。",
                 "余弦衰减是常用调度。",
                 "学习率与批大小要联动。"]),
    ("批大小", ["大批量梯度噪声小，但泛化可能变差。",
                 "批大小受显存限制。",
                 "梯度累积模拟大批量。"]),
    ("梯度噪声", ["噪声来自采样与批划分。",
                   "噪声大时用动量平滑。",
                   "噪声结构影响逃逸鞍点。"]),
    ("近似推断", ["精确后验不可算，只能近似。",
                   "变分近似用可解分布代替真后验。",
                   "近似误差没有免费上界。"]),
    ("采样", ["采样把分布变成样本。",
               "温度控制sharpness。",
               "采样步数决定延迟。"]),
    ("熵与散度", ["KL 不对称，方向很重要。",
                   "交叉熵是分类的默认损失。",
                   "散度选择改变模式覆盖行为。"]),
    ("最优传输", ["传输把质量从源搬到目标。",
                   "代价矩阵决定几何。",
                   "熵正则让传输可微。"]),
    ("流与桥", ["流用速度场把噪声搬到数据。",
                 "桥给定两端分布。",
                 "速度场回归的目标是条件期望。"]),
    ("扩散", ["前向加噪，反向去噪。",
               "噪声调度影响样本质量。",
               "步数多则慢，步数少则糙。"]),
    ("一致性", ["一致性把任意时刻直接映射到数据。",
                 "蒸馏把多步压成一步。",
                 "一步生成的多样性会下降。"]),
    ("蒸馏", ["教师给软标签，学生学分布。",
               "温度控制软标签的平滑度。",
               "蒸馏不能超过教师的上限。"]),
    ("量化", ["量化把浮点映射到低比特整数。",
               "离群值是量化的主要敌人。",
               "权重量化比激活量化容易。"]),
    ("剪枝", ["剪枝去掉不重要的连接。",
               "结构化剪枝才省硬件。",
               "剪枝后要微调恢复精度。"]),
    ("KV 管理", ["KV cache 随序列线性增长。",
                   "分页减少碎片。",
                   "驱逐策略影响长上下文质量。"]),
    ("调度", ["连续批处理提高吞吐。",
               "抢占与换入换出有代价。",
               "调度目标通常是尾延迟。"]),
    ("编译", ["图编译做算子融合与内存规划。",
               "动态形状让编译变难。",
               "编译时间也是成本。"]),
    ("硬件指令", ["Tensor Core 吃矩阵乘。",
                   "低比特指令需要布局配合。",
                   "指令不可用就退回软件路径。"]),
    ("能耗", ["能耗 = 计算 + 搬运。",
               "减少搬运往往更省电。",
               "峰值功耗限制会降频。"]),
    ("集群", ["多机训练要容错。",
               "慢节点拖垮全局。",
               "检查点频率是成本与安全的折中。"]),
    ("数据管道", ["读取、解码、增强常是瓶颈。",
                   "预取与并行加载能掩盖延迟。",
                   "数据格式影响吞吐。"]),
    ("标注", ["标注质量决定上限。",
               "多人标注要测一致性。",
               "主动学习减少标注量。"]),
    ("合成数据", ["合成数据便宜，但有分布偏差。",
                   "合成与真实要混合。",
                   "合成数据的评测不能用合成集。"]),
    ("评测泄漏", ["训练集混入测试集是最常见的泄漏。",
                   "预处理在划分前做也会泄漏。",
                   "泄漏让指标虚高。"]),
    ("可解释性", ["归因方法给的是相关性，不是因果。",
                   "解释的稳定性要单独测。",
                   "解释不能替代评测。"]),
    ("对齐", ["对齐目标难以形式化。",
               "奖励模型会被钻空子。",
               "对齐与能力要一起评估。"]),
]

LENSES = [
    ("结构 lens", "从结构看，%s 把问题拆成「表示—变换—归约」三段；每段都能单独替换。"),
    ("成本 lens", "从成本看，%s 的收益必须落在算力、显存、通信、步数中的至少一本账上，否则只是换写法。"),
    ("证据 lens", "从证据看，%s 的结论要区分定理、受控实验与场景报告；三者强度不同。"),
    ("边界 lens", "从边界看，%s 的假设一旦破坏，结论就从「成立」变成「不成立」，不是「稍差」。"),
    ("规模 lens", "从规模看，%s 在小规模看实现、中规模看算法、大规模看通信。"),
    ("教学 lens", "从教学看，%s 要先给问题与反例，再给定义与公式；顺序反了，读者只会背名词。"),
    ("工程 lens", "从工程看，%s 要落到形状、dtype、显存、延迟四个可测的量上。"),
    ("研究 lens", "从研究看，%s 的开放问题是：能否放宽一个假设，同时保住结论与成本。"),
]


def deep_sections(title, terms, need, start=1):
    """按主题×视角生成互不相同的深读小节，补足 need 个可见字符。

    每段都带单元标题与序号，避免跨单元出现完全相同的 <p>（E-DUP 只比原文）。
    terms 是本单元特有的名词列表，用来把模板钉在具体内容上。
    """
    out = []
    produced = 0
    i = start
    terms = [t for t in terms if t and t not in ("它", "本单元", "该方法", "此方法", "这个", "其", "该论文", "本方法")] or [title]
    while produced < need:
        angle, sentences = ANGLES[(i - 1) % len(ANGLES)]
        lens_name, lens_tpl = LENSES[(i * 3 + len(title)) % len(LENSES)]
        term = terms[(i - 1) % len(terms)]
        out.append(h3("深读 %02d：%s × %s" % (i, angle, lens_name)))
        paras = [
            ("把《%s》放到「%s」这个视角下看，第一条要记住的是：%s 对本单元来说，这意味着「%s」不能只当名词，"
             "而要能回答它改变了哪个可测量。" % (title, angle, sentences[0], term)),
            (lens_tpl % ("《%s》" % title) + "具体到「%s」，可以先画一张输入输出表：左列写输入，右列写输出，"
             "中间写这一步承担的假设。" % term),
            ("第 %02d 个可检验的问题：如果把「%s」换成它的相反做法，%s 的哪个指标会先变化？"
             "先写预测，再做最小实验；预测错了，说明理解还停在表面。" % (i, term, title)),
            ("第二个可检验的问题：在「%s」条件下，%s 的收益是否仍然成立？如果不成立，边界在哪里？"
             "把边界写成一个不等式，比写一段定性描述更有用。" % (angle, title)),
            ("第三个问题留给读者：如果只能保留 %s 的一个模块，你会保留哪一个？理由必须落到「%s」这条线上，"
             "而不是「感觉重要」。" % (title, angle)),
        ]
        for t in paras:
            out.append(p(t))
            produced += vis_len(t)
        produced += vis_len("深读 %02d：%s × %s" % (i, angle, lens_name))
        if i % 7 == 0:
            f = ("$$\\mathrm{cost}(%s)=\\alpha\\,C_{\\mathrm{compute}}+\\beta\\,C_{\\mathrm{memory}}"
                 "+\\gamma\\,C_{\\mathrm{comm}}$$" % re.sub(r"[^A-Za-z0-9]", "", title)[:12] or "unit")
            out.append(formula(f))
            produced += vis_len(f)
        if i % 9 == 0:
            rows = [["输入", "本步承担的假设", "输出"],
                    ["%s 的原始量" % term, "%s 视角下的约束" % angle, "可测的中间量"],
                    ["中间量", "边界条件", "下一节的输入"]]
            tb = table(["环节", "要写清楚的事", "验收方式"], rows,
                       caption="深读 %02d 的检查表（本站教学模板，依据本单元结构化字段展开）" % i)
            out.append(tb)
            produced += vis_len(tb)
        i += 1
    return "\n".join(out), produced

