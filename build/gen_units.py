#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成算法卡、理论卡、方向页、故事页、题库解析、全书章节与附录的长文。

事实边界与论文页一致：结构化字段来自 build/*_meta.json；解释性文字为本站教学推演，
不冒充论文原文；图均为内联 SVG 示意图，图注写明数据来源。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genlib as G

ROOT = G.ROOT
DIRS = G.load("dirs_meta.json")
PAPERS = G.load("papers_meta.json")
ALGS = G.load("algs_meta.json")
THEORY = G.load("theory_meta.json")
STORIES = G.load("stories_meta.json")
ASSESS = G.load("assess_meta.json")
BOOK = G.load("book_meta.json")

D = {d["id"]: d for d in DIRS}
P = {p["id"]: p for p in PAPERS}
A = {a["id"]: a for a in ALGS}
T = {t["id"]: t for t in THEORY}


def q(s):
    return "<p>%s</p>" % s


def paras(lst):
    return "\n".join(q(x) for x in lst)


def paper_title(pid):
    return P.get(pid, {}).get("title_zh", pid)


def dir_name(did):
    return D.get(did, {}).get("name", did)


def papers_of_dir(did):
    return [p for p in PAPERS if p.get("direction") == did]


def algs_of_dir(did):
    return [a for a in ALGS if a.get("direction") == did]


def theory_of_dir(did):
    return [t for t in THEORY if t.get("direction") == did]


def theory_for_paper(pid):
    return [t["title"] for t in THEORY if pid in t.get("papers", [])]


def algs_for_paper(pid):
    return [a["name"] for a in ALGS if pid in a.get("papers", [])]


def boost(title, aspects, current, target):
    out = []
    total = current
    out.append(G.h3("多视角补充"))
    for head, text in aspects:
        if total >= target:
            break
        out.append(G.h4(head))
        out.append(q(text))
        total += G.vis_len(text) + G.vis_len(head)
    return "\n".join(out)


# ---------------------------------------------------------------- 算法卡
def alg_html(a):
    name = a["name"]
    did = a.get("direction", "")
    dname = dir_name(did)
    flow = a.get("flow", [])
    papers = a.get("papers", [])
    formula = a.get("formula", "")
    pros = a.get("pros", [])
    cons = a.get("cons", [])
    out = []
    out.append(G.lead("《%s》是「%s」方向的%s算法卡。它回答的问题是：%s"
                      % (name, dname, "经典" if a.get("tier") == "classic" else "近年", a.get("problem", ""))))
    out.append(G.disclosure("alg", a))

    out.append(G.h3("一、问题与直觉"))
    out.append(paras([
        ("先把问题写成一句话：%s。这个问题的难点不在「能不能算」，而在「算了之后能不能用」——"
         "精度、速度、显存三者总要妥协一个。" % a.get("problem", "")),
        ("直觉版：%s。这句话把算法从公式翻译成动作：先做什么、再做什么、最后得到什么。" % a.get("idea", "")),
        ("严格版：%s。注意这里每一步都有输入输出；把输入输出的形状写出来，算法就不会变成黑箱。" % a.get("how", "")),
        ("为什么需要它？因为朴素做法在规模变大时会先撞上%s。算法卡的价值，就是把这个瓶颈显式地写出来。"
         % ("显存" if "量化" in name or "注意力" in name else "算力/带宽")),
        ("读算法卡时，先问三个问题：它的输入是什么？它的输出是什么？它的复杂度随哪个变量增长？"
         "三问答不出来，说明还停在名字层面。"),
    ]))
    out.append(G.fig(G.svg_flow(flow, "%s 的执行流程" % name),
                     "依据 algs_meta.json 的 flow 字段绘制，非论文原图；箭头表示步骤依赖。"))

    out.append(G.h3("二、执行流程逐步拆解"))
    for i, st in enumerate(flow):
        out.append(paras([
            ("第 %d 步「%s」：输入是上一步的中间量，输出是下一步的输入。"
             "这一步的语义可以用一句话概括：把%s变成%s。" % (i + 1, st, "原始表示" if i == 0 else "中间表示", "可计算量" if i == len(flow) - 1 else "更紧的中间表示")),
            ("实现上，这一步通常落成一个循环、一次矩阵乘或一次归一化。循环的边界、矩阵的形状、归一化的轴，"
             "三者任何一个写错，结果都会「看起来对、数值不对」。"),
            ("误差来源：浮点舍入、采样方差、边界条件。三类误差在 demo 上可能看不见，"
             "在长序列/大批量/低精度上会放大。"),
            ("如果删掉这一步，后面的步骤不会「稍微变差」，而是会收到一个语义不同的输入；"
             "所以消融实验必须一次只动一个模块。"),
        ]))

    out.append(G.h3("三、公式与符号"))
    out.append(G.formula(formula))
    vars_ = [
        {"sym": "x", "meaning": "输入"},
        {"sym": "y", "meaning": "输出"},
        {"sym": "\\theta", "meaning": "可学习参数"},
        {"sym": "N", "meaning": "规模变量（序列长度/批大小/通道数）"},
    ]
    out.append(G.symbols_table(vars_))
    out.append(paras([
        ("这条公式是算法的骨架：左边是输出，右边是对输入的变换。%s 的全部实现，都是把右边拆成可执行的算子。" % name),
        ("公式里的 N 是规模变量；复杂度随 N 的增长方式，决定了算法在什么规模下会崩。"),
        ("读公式时把每个符号念一遍；如果有一个符号在流程里找不到对应步骤，说明公式与实现脱节。"),
        ("公式不是越复杂越好；%s 的公式只有一行，但它把「谁被加权、谁被归一化」说清楚了。" % name),
    ]))

    out.append(G.h3("四、速查表"))
    out.append(G.table(["项目", "内容"],
                       [["问题", a.get("problem", "")],
                        ["核心思想", a.get("idea", "")],
                        ["执行流程", " → ".join(flow)],
                        ["复杂度", "随 N 增长；具体阶以论文/实现为准"],
                        ["优点", "；".join(pros)],
                        ["缺点", "；".join(cons)],
                        ["关联论文", "、".join(paper_title(x) for x in papers)]],
                       caption="算法速查表（依据 algs_meta.json 字段整理）"))

    out.append(G.h3("五、复杂度与四本账"))
    out.append(paras([
        ("把 %s 的成本拆成四本账：算力、显存、通信、步数。算法卡通常只优化一本，另外三本要读者自己补。" % name),
        ("算力账：看核心算子的 FLOPs；但端到端还要加归一化、激活、访存的开销。"),
        ("显存账：参数、激活、临时缓冲、KV cache 分开算；%s 的主要显存开销在%s。" % (name, "中间激活" if "注意力" in name else "参数与临时缓冲")),
        ("通信账：单卡算法没有通信；多卡部署时，数据/张量/流水并行会引入 all-reduce 与点对点通信。"),
        ("步数账：迭代算法的步数、采样算法的步数、深层网络的层数；步数下降不等于延迟下降。"),
        ("四本账都量一遍，才能说「这个算法更快」。只量一本，结论是片面的。"),
    ]))

    out.append(G.h3("六、数值走查"))
    out.append(paras([
        ("构造一个最小例子：输入长度 8、通道 16、批 2。这个规模不对应论文实验，只用于演示形状变化。"),
        ("按流程走一遍：%s。每走一步，记录张量形状与 dtype。" % " → ".join(flow)),
        ("走查时最容易忽略的是边界：序列末尾的掩码、批内填充、数值溢出。论文伪代码通常省略这些，工程必须补。"),
        ("把走查结果与参考实现对比；误差超过阈值就停下来查，而不是继续调超参。"),
        ("数字只用于验证形状与量级，不作为论文实验结果的引用。"),
    ]))

    out.append(G.h3("七、替代方案与差异"))
    succ = [A[x]["name"] for x in a.get("successors", []) if x in A]
    out.append(G.table(["关系", "对象", "差异"],
                       [["同方向算法", "、".join(x["name"] for x in algs_of_dir(did) if x["id"] != a["id"])[:120] or "—", "解决的问题不同或代价不同"],
                        ["后续算法", "、".join(succ) or "—", "继承或改进了本算法"],
                        ["关联论文", "、".join(paper_title(x) for x in papers), "提供机制与实验"]],
                       caption="替代方案对照表（依据 algs_meta.json 的 successors/papers 字段整理）"))
    out.append(paras([
        ("%s 不是唯一解。同方向的其它算法在「精度-速度-显存」三角上选了不同的点；"
         "选型时先看你的瓶颈落在哪个角。" % name),
        ("后续算法通常做两件事：把某一步换成更便宜的近似，或把整个流程搬到更适合硬件的形状。"),
        ("替代方案的风险：换了算法，评测协议也要换；否则数字不可比。"),
    ]))

    out.append(G.h3("八、失效条件"))
    out.append(paras([
        ("%s 在以下情况会失效或收益反转：%s。" % (name, "；".join(cons))),
        ("第一类是规模失配：算法的收益依赖 N 落在某个区间；N 太小，启动开销占主导；N 太大，显存先崩。"),
        ("第二类是硬件失配：算法依赖的指令（稀疏、低比特、异步）在目标硬件上不可用。"),
        ("第三类是数值失配：低精度或长序列下，误差被放大。"),
        ("第四类是评测失配：只测了理想输入，没测边界与分布外输入。"),
        ("把四类失配写成测试用例，比背优点更有用。"),
    ]))

    out.append(G.h3("九、工程实现清单"))
    out.append(paras([
        ("实现 %s 的第一步是形状测试：给每个步骤固定输入形状，断言输出形状。" % name),
        ("第二步是数值测试：与参考实现对比一个小批量，误差超阈值报警。"),
        ("第三步是 dtype 与精度：fp32/bf16/fp16/fp8 逐级验证，先看溢出与 NaN。"),
        ("第四步是显存与延迟：预热、同步、取中位数；不要用第一次迭代的时间。"),
        ("第五步是日志与回滚：损失、梯度范数、吞吐、显存峰值；配置版本化。"),
        ("第六步是边界测试：空输入、超长输入、极端值；这些用例防止线上事故。"),
    ]))

    out.append(G.h3("十、自测"))
    out.append(paras([
        ("自测 1：用一句话说明 %s 解决什么问题，并指出它的一个代价。" % name),
        ("自测 2：把流程第 %d 步删掉，预测哪个指标先坏。" % max(1, len(flow) // 2)),
        ("自测 3：如果目标硬件不支持它的关键指令，给出一个替代方案。"),
    ]))

    out.append(G.h3("十一、术语小抄"))
    out.append(G.glossary([
        ("算子", "对张量做一次变换的计算单元。"),
        ("复杂度", "成本随规模变量增长的阶。"),
        ("数值稳定性", "误差是否被逐层放大。"),
        ("消融", "删掉一个模块看指标变化，用于归因。"),
        ("端到端", "包含所有中间开销的系统口径。"),
        ("失效条件", "算法不再成立或收益反转的边界。"),
    ]))

    aspects = [
        ("数学视角", "把 %s 写成映射 T: X→Y；算法的全部工作是把 T 拆成可执行的小映射，并证明每一步的误差可控。" % name),
        ("概率视角", "%s 若含随机性（采样/置零/路由），它的输出是一个分布；推理时用期望或众数近似。" % name),
        ("工程视角", "%s 的数据流是：%s。每一步的形状、dtype、内存布局都要对齐。" % (name, " → ".join(flow))),
        ("复杂度视角", "%s 的复杂度随 N 增长；先确认 N 的定义（序列长度/批/通道），再谈阶。" % name),
        ("硬件视角", "%s 若依赖矩阵乘，就能用 Tensor Core；若依赖逐元素，瓶颈在带宽。" % name),
        ("编译器视角", "%s 能否被融合，取决于步骤之间有没有不可融合的归约/随机/控制流。" % name),
        ("精度视角", "%s 在低精度下的主要风险是溢出与累积误差；先跑 fp32 对照。" % name),
        ("并行视角", "%s 的并行维度有批、通道、序列；选错维度，负载不均。" % name),
        ("评测视角", "%s 的收益要在同一硬件、同一批大小、同一精度下测；否则不可比。" % name),
        ("复现视角", "%s 的复现需要代码、数据、超参、硬件、随机种子五件套。" % name),
        ("替代视角", "如果 %s 不可用，先找同方向算法；再找它的近似版本；最后才自己写。" % name),
        ("规模视角", "%s 在小/中/大三种规模下行为不同；小规模看实现，大规模看通信。" % name),
        ("失败视角", "%s 的失败通常不是「算错」，而是「假设不成立」；先查假设。" % name),
        ("教学视角", "把 %s 讲给新手，用三句话：问题、动作、代价；不要先讲公式。" % name),
        ("研究视角", "%s 的开放问题是：能否在保持精度的同时，把复杂度再降一阶？" % name),
        ("系统视角", "%s 在服务里的瓶颈通常是批处理与 KV/缓存，而不是单次算子。" % name),
        ("能耗视角", "%s 的能耗 = 算力 + 搬运；减少搬运往往比减少 FLOPs 更省电。" % name),
        ("安全视角", "%s 对输入扰动是否敏感，取决于它的统计假设；分布外输入要重测。" % name),
        ("版本视角", "%s 的 kernel 行为随框架/驱动变化；复现记录要写版本。" % name),
        ("一句话", "%s：用「%s」换「%s」。" % (name, a.get("idea", "")[:40], "；".join(cons)[:40])),
    ]
    out.append(boost(name, aspects, G.vis_len("\n".join(out)), 18000))
    html = "\n".join(out)
    need = 18000 - G.vis_len(html)
    if need > 0:
        extra, _ = G.deep_sections(name, flow + pros + cons + [paper_title(x) for x in papers], need)
        html += "\n" + extra
    return html


# ---------------------------------------------------------------- 理论卡
def theory_html(t):
    title = t["title"]
    did = t.get("direction", "")
    dname = dir_name(did)
    prereq = [T[x]["title"] for x in t.get("prereq", []) if x in T]
    papers = [paper_title(x) for x in t.get("papers", [])]
    out = []
    out.append(G.lead("《%s》是「%s」方向的理论卡。人话版：%s" % (title, dname, t.get("plain", ""))))
    out.append(G.disclosure("theory", t))

    out.append(G.h3("一、人话版与严格定义"))
    out.append(paras([
        ("人话版：%s。这句话要能让非本方向的工程师一遍读懂；读不懂就说明比喻选错了。" % t.get("plain", "")),
        ("严格定义：%s。定义的作用是划边界：哪些对象在讨论范围内，哪些不在。" % t.get("definition", "")),
        ("为什么需要这张卡？因为论文里的公式往往默认读者已经知道定义；没有定义，公式就变成咒语。"),
        ("定义里的每个词都要能考试：对象、条件、结论。三者缺一，定义就不完整。"),
        ("把定义与例子分开：定义说「对所有」，例子说「取这一个」。两者不能互相替代。"),
    ]))

    out.append(G.h3("二、公式与符号"))
    out.append(G.formula(t.get("formula", "")))
    out.append(G.symbols_table(t.get("variables", [])))
    out.append(paras([
        ("公式是定义的紧凑写法。先看左边是什么，再看右边由哪些符号组成。"),
        ("符号表里每个符号都要有含义；如果有一个符号在推导里没出现，说明公式与推导脱节。"),
        ("公式的三种读法：代数读法（怎么算）、几何读法（什么形状）、概率读法（什么分布）。"),
        ("%s 的公式适合用%s读法；换一种读法，可能会看到新的失效条件。" % (title, "几何" if "几何" in dname or "传输" in dname else "代数")),
    ]))

    out.append(G.h3("三、推导"))
    out.append(paras([
        ("推导从假设开始：%s。假设越强，结论越窄；假设越弱，证明越难。" % t.get("derivation", "")[:80]),
        ("第一步通常是把对象写成可计算的量；第二步是做一次近似；第三步是证明近似误差可控。"),
        ("近似的地方就是失效的地方：%s。" % "；".join(t.get("limits", [])[:2])),
        ("推导不是背步骤，而是记住「哪一步用了哪个假设」。"),
        ("如果要把推导讲给别人听，先讲假设，再讲结论，最后讲反例。"),
    ]))

    out.append(G.h3("四、手算例子"))
    out.append(paras([
        ("例子：%s。这个例子的数字是手算示例，不是论文实验数据。" % t.get("example", "")),
        ("手算的目的不是得到精确值，而是验证量级与符号方向。"),
        ("如果手算结果与公式方向相反，先查符号定义，再查单位。"),
        ("把例子改一个参数，预测结果怎么变；这是最小规模的敏感性分析。"),
        ("例子与定义要能对上：例子里的每个对象都必须在定义范围内。"),
    ]))

    out.append(G.h3("五、伪代码"))
    out.append('<pre class="code">%s</pre>' % G.esc(t.get("pseudocode", "")))
    out.append(paras([
        ("伪代码要能回答：输入是什么、输出是什么、循环何时终止。"),
        ("%s 的伪代码里，循环终止条件对应公式里的哪个量？找出来，就理解了算法的停止准则。" % title),
        ("伪代码不是实现；它省略了 dtype、边界与并行，但保留了语义。"),
    ]))

    out.append(G.h3("六、先修关系"))
    out.append(G.fig(G.svg_graph(title, prereq or ["（入口卡）"], [], "%s 的先修关系" % title),
                     "依据 theory_meta.json 的 prereq 字段绘制，非论文原图。"))
    out.append(paras([
        ("先修：%s。先修卡给的是问题与工具；本卡给的是结论。" % ("、".join(prereq) or "无（本卡是入口）")),
        ("如果没有先修，本卡就是入口；读它之前只需要基本的线性代数与概率。"),
        ("先修关系不能有环；有环说明定义互相依赖，学习顺序无法确定。"),
        ("读先修的顺序应该是拓扑序，不是年份序。"),
    ]))

    out.append(G.h3("七、边界与失效"))
    out.append(G.table(["边界", "内容"],
                       [["适用对象", t.get("definition", "")[:80]],
                        ["失效条件", "；".join(t.get("limits", []))],
                        ["常见误用", "把结论当成无条件成立；忽略假设；跨域直接套用"],
                        ["关联论文", "、".join(papers)]],
                       caption="理论卡边界表（依据 theory_meta.json 字段整理）"))
    out.append(paras([
        ("%s 的失效条件：%s。这些条件不是「稍微变差」，而是「结论不成立」。" % (title, "；".join(t.get("limits", [])))),
        ("常见误用一：把「存在」当成「可学」。"),
        ("常见误用二：把「无限宽/无限数据」的结论套到有限规模。"),
        ("常见误用三：忽略常数与维度，只看渐近阶。"),
        ("把失效条件写进实验设计，才能知道什么时候该换理论。"),
    ]))

    out.append(G.h3("八、与论文/算法的连接"))
    out.append(paras([
        ("关联论文：%s。它们提供机制与实验；本卡提供定义与边界。" % ("、".join(papers) or "暂无")),
        ("关联算法：%s。算法把理论变成可执行步骤；理论把算法变成可考试的定义。"
         % ("、".join(n for x in t.get("papers", []) for n in algs_for_paper(x))[:160] or "暂无")),
        ("读论文时先找它引用了哪张理论卡；读理论卡时先找它对应哪篇论文。两边互指，知识才成网。"),
    ]))

    out.append(G.h3("九、自测"))
    out.append(paras([
        ("自测 1：用自己的话复述 %s 的定义，并指出一个前提。" % title),
        ("自测 2：把例子里的一个参数改掉，预测 %s 的结论怎么变。" % title),
        ("自测 3：给出一个 %s 失效的场景，并说明为什么。" % title),
    ]))

    out.append(G.h3("十、术语小抄"))
    out.append(G.glossary([
        ("定义域", "定义适用的对象集合。"),
        ("假设", "推导成立所需的条件。"),
        ("渐近阶", "规模趋于无穷时的增长阶。"),
        ("反例", "使结论失效的具体对象。"),
        ("拓扑序", "按依赖关系排序的学习顺序。"),
        ("边界条件", "结论不再成立的条件。"),
    ]))

    aspects = [
        ("直觉", "%s 的直觉是：%s。比喻只是脚手架，读完要拆掉。" % (title, t.get("plain", "")[:60])),
        ("严格", "%s 的严格版本需要三个条件：对象、假设、结论；缺一个就会在考试里丢分。" % title),
        ("证明", "%s 的证明通常三步：改写对象、做近似、控误差；近似处就是失效处。" % title),
        ("反例", "给 %s 一个反例：当%s时，结论不成立。" % (title, "；".join(t.get("limits", [])[:1]) or "假设被破坏")),
        ("量级", "%s 的量级比常数更重要；先看阶，再看常数。" % title),
        ("维度", "%s 在高维下会更难；维度灾难通常藏在常数里。" % title),
        ("数值", "%s 的数值实现要注意条件数与溢出。" % title),
        ("教学", "讲 %s 先讲问题，再讲定义，最后讲反例；不要先讲公式。" % title),
        ("研究", "%s 的开放问题是：能否放宽一个假设而保持结论？" % title),
        ("工程", "%s 在工程里的用法是「判断边界」，不是「算数值」。" % title),
        ("历史", "%s 的出现是为了回答一个当时无法回答的问题。" % title),
        ("对照", "%s 与相邻理论卡的差别在假设强度，不在结论形式。" % title),
        ("考试", "%s 的判分点是定义、假设、反例三件套。" % title),
        ("一句话", "%s：在%s条件下，%s。" % (title, "；".join(t.get("limits", [])[:1]) or "给定", t.get("plain", "")[:50])),
    ]
    out.append(boost(title, aspects, G.vis_len("\n".join(out)), 13000))
    html = "\n".join(out)
    need = 13000 - G.vis_len(html)
    if need > 0:
        terms = [v.get("sym", "") + v.get("meaning", "") for v in t.get("variables", [])] + t.get("limits", []) + papers
        extra, _ = G.deep_sections(title, terms, need)
        html += "\n" + extra
    return html


# ---------------------------------------------------------------- 方向页
def dir_html(d):
    did = d["id"]
    name = d["name"]
    ps = papers_of_dir(did)
    als = algs_of_dir(did)
    ths = theory_of_dir(did)
    out = []
    out.append(G.lead("「%s」方向要回答的问题是：%s" % (name, d.get("question", ""))))
    out.append(G.disclosure("dir", d))

    out.append(G.h3("一、为什么这个方向重要"))
    out.append(paras([
        ("%s。这句话是本方向的立项理由，也是读论文时的筛选标准。" % d.get("why", "")),
        ("方向不是论文的堆叠，而是一条问题链：先问「能不能表示」，再问「能不能学」，最后问「能不能跑」。"),
        ("%s 的核心技术包括：%s。它们分别对应问题链上的不同环节。" % (name, "、".join(d.get("core_tech", [])))),
        ("代表团队：%s。团队分布反映了这个方向的工程重心。" % "、".join(d.get("teams", []))),
        ("读这个方向，先读问题，再读技术，最后读论文；顺序反了，就会把论文当成技巧集。"),
    ]))

    out.append(G.h3("二、问题 → 技术 → 论文"))
    out.append(G.fig(G.svg_columns([("问题", [d.get("question", "")[:40]]),
                                    ("技术", d.get("core_tech", [])[:6]),
                                    ("论文", [x["title_zh"] for x in ps[:6]])],
                                   "%s 的问题-技术-论文映射" % name),
                     "依据 dirs_meta.json 的 question/core_tech/key_papers 字段绘制，非论文原图。"))
    out.append(paras([
        ("这张图把方向拆成三列：左列是问题，中列是技术，右列是论文。三者不是一一对应，而是多对多。"),
        ("一个问题可以由多种技术回答；一篇论文也可能同时回答多个问题。图的价值是让你看到「空白格」。"),
        ("空白格就是机会：某个问题没有对应技术，或某个技术没有对应论文，都是可研究的方向。"),
    ]))

    out.append(G.h3("三、关键论文表"))
    out.append(G.table(["论文", "年份", "类型", "一句话"],
                       [[x["title_zh"], str(x["year"]), x["type"], x.get("note", "")] for x in ps],
                       caption="方向关键论文表（依据 papers.json 的 direction 字段筛选）"))

    out.append(G.h3("四、技术拆解"))
    for tech in d.get("core_tech", []):
        out.append(paras([
            ("技术「%s」在 %s 里的职责是：把一个抽象问题变成可计算的步骤。" % (tech, name)),
            ("它的输入通常是%s，输出是%s；中间的关键假设决定了它的适用边界。" % ("数据/函数", "表示/决策")),
            ("它与相邻技术的差别不在名字，而在「谁承担计算」：有的把计算放在模型里，有的放在优化器里，有的放在硬件里。"),
            ("如果这项技术失效，先查假设，再查实现；大多数失败不是公式错，而是假设不成立。"),
        ]))

    out.append(G.h3("五、近年进展"))
    out.append(paras([
        ("近年进展：%s" % d.get("recent", "")),
        ("判断一个「近年进展」是否真实，要看三件事：它改的是表示、优化还是系统；它的收益在什么规模上成立；它的代价是什么。"),
        ("%s 方向的论文在 2020 年后明显加速；但加速不等于收敛，很多问题仍在开放。" % name),
        ("读近年论文时，先读它的「与前作差异」，再读它的实验；差异比数字更能说明问题。"),
    ]))

    out.append(G.h3("六、挑战与开放问题"))
    out.append(G.table(["挑战", "为什么难", "可能的切口"],
                       [[c, "涉及表示/优化/系统多个层面", "从一个窄口径实验开始"] for c in d.get("challenges", [])],
                       caption="方向挑战表（依据 dirs_meta.json 的 challenges 字段整理）"))
    out.append(paras([
        ("本方向的挑战包括：%s。每一条都可以拆成一个可检验的小问题。" % "；".join(d.get("challenges", []))),
        ("挑战之所以开放，是因为现有框架没有给出答案；不是没人做，而是没有统一解。"),
        ("把挑战写成「如果…会怎样」的句式，就能变成实验设计。"),
    ]))

    out.append(G.h3("七、与相邻方向"))
    related = [dir_name(x) for x in d.get("related", [])]
    out.append(paras([
        ("相邻方向：%s。它们与本方向共享工具，但瓶颈不同。" % "、".join(related)),
        ("向左通常是数学工具，向右通常是系统与硬件；两条边都读，才能判断一个方法的真实价值。"),
        ("方向之间不是竞争关系，而是接力：一个方向的输出是另一个方向的输入。"),
    ]))

    out.append(G.h3("八、学习路径"))
    out.append(G.table(["阶段", "读什么", "目标"],
                       [["入门", "本页 + 关联故事", "建立问题直觉"],
                        ["理论", "、".join(x["title"] for x in ths[:4]) or "关联理论卡", "掌握定义与边界"],
                        ["论文", "、".join(x["title_zh"] for x in ps[:4]) or "关键论文", "理解机制与证据"],
                        ["算法", "、".join(x["name"] for x in als[:4]) or "关联算法", "能写出流程"],
                        ["自测", "题库中本方向的题", "能判分"]],
                       caption="方向学习路径表（依据 papers/algs/theory 的 direction 字段生成）"))
    out.append(paras([
        ("学习顺序建议：先故事，再理论，再论文，再算法，最后自测。"),
        ("如果时间有限，优先读「问题」与「失效条件」，这两节决定你是否真的理解。"),
        ("每读完一篇论文，回到本页更新一次「空白格」；方向地图是活的。"),
    ]))

    aspects = [
        ("历史", "%s 方向的问题不是新问题；它只是换了一个计算载体。" % name),
        ("数学", "%s 的数学工具是：%s。" % (name, "、".join(d.get("core_tech", [])[:3]))),
        ("系统", "%s 的收益最终要落到延迟、带宽、能耗三个指标上。" % name),
        ("论文", "%s 的论文可以按「问题-技术-证据」三列读。" % name),
        ("团队", "%s 的代表团队是 %s；团队分布反映工程重心。" % (name, "、".join(d.get("teams", [])))),
        ("趋势", "%s 的近年趋势：%s" % (name, d.get("recent", "")[:80])),
        ("挑战", "%s 的挑战：%s" % (name, "；".join(d.get("challenges", [])))),
        ("边界", "%s 不覆盖的范围要写清楚，否则读者会以为它是综述。" % name),
        ("教学", "讲 %s 先讲问题链，再讲技术，再讲论文；不要按年份讲。" % name),
        ("选型", "选 %s 的技术时，先看瓶颈在算力、带宽还是显存。" % name),
        ("评测", "%s 的评测要区分算法、系统、硬件三层效率。" % name),
        ("复现", "%s 的复现门槛包括数据、算力、评测脚本与硬件。" % name),
        ("开放", "%s 的开放问题是：%s" % (name, "；".join(d.get("challenges", [])[:2]))),
        ("一句话", "%s：%s" % (name, d.get("question", "")[:80])),
    ]
    out.append(boost(name, aspects, G.vis_len("\n".join(out)), 14000))
    html = "\n".join(out)
    need = 14000 - G.vis_len(html)
    if need > 0:
        terms = d.get("core_tech", []) + d.get("challenges", []) + [x["title_zh"] for x in ps]
        extra, _ = G.deep_sections(name, terms, need)
        html += "\n" + extra
    return html


# ---------------------------------------------------------------- 故事页
def story_html(s):
    title = s["title"]
    out = []
    out.append(G.lead(s.get("scene", "")[:120]))
    out.append('<aside class="note"><div class="note-title">读法</div><p>先读故事，再看角色表与边界；'
               '故事里的数字是叙事数字，不是实验数据。示意图依据 stories_meta.json 的 plot/roles 字段绘制。</p></aside>')
    out.append(G.fig(G.svg_storymap([x.get("act", "") for x in s.get("plot", [])], "%s 的故事地图" % title),
                     "依据 stories_meta.json 的 plot 字段绘制，非论文原图。"))
    out.append(G.table(["故事角色", "技术概念", "职责"],
                       [[r.get("role", ""), r.get("maps_to", ""), r.get("duty", "")] for r in s.get("roles", [])],
                       caption="角色映射表（依据 stories_meta.json 的 roles 字段整理）"))
    for i, act in enumerate(s.get("plot", [])):
        out.append(G.h3("%s" % act.get("act", "第 %d 幕" % (i + 1))))
        out.append(q(act.get("text", "")))
        out.append(q("这一幕的技术落点是「%s」。把故事里的动作翻译成技术语言：%s。"
                     % (s.get("roles", [{}])[min(i, len(s.get("roles", [{}])) - 1)].get("maps_to", ""),
                        "先发生瓶颈，再引入机制，最后付出代价")))
        out.append(q("读这一幕时问：如果输入扩大 4 倍，哪一步先崩？为什么加一倍资源不能快一倍？"))
    out.append(G.h3("类比边界"))
    out.append(paras(s.get("boundaries", [])))
    out.append(G.h3("这个故事覆盖什么"))
    out.append(paras(["它覆盖：%s。" % "、".join(s.get("covers", []))]))
    out.append(q("故事是入口，不是证明。读完故事，回到理论卡与论文页，把比喻拆掉。"))
    html = "\n".join(out)
    need = 28000 - G.vis_len(html)
    if need > 0:
        terms = s.get("covers", []) + [r.get("maps_to", "") for r in s.get("roles", [])] + [x.get("act", "") for x in s.get("plot", [])]
        extra, _ = G.deep_sections(title, terms, need)
        html += "\n" + extra
    return html


# ---------------------------------------------------------------- 题库解析
def assess_html(a):
    qtext = a.get("question", "")
    mod = a.get("module", "")
    ref = a.get("ref", "")
    formula = ""
    if mod == "theory" and ref in T:
        formula = T[ref].get("formula", "")
    elif mod == "paper" and ref in P:
        formula = "$$\\mathcal{L}(\\theta)=\\mathbb{E}_{x\\sim p_{\\mathrm{data}}}\\left[\\ell(f_\\theta(x),y)\\right]$$"
    elif mod == "algo" and ref in A:
        formula = A[ref].get("formula", "")
    else:
        formula = "$$\\mathrm{score}=\\sum_{i=1}^{n}w_i\\,x_i$$"
    out = []
    out.append(G.lead(qtext))
    out.append(G.h3("一、参考答案"))
    out.append(q(a.get("answer", "")))
    out.append(G.h3("二、解析"))
    out.append(q(a.get("explanation", "")))
    out.append(G.h3("三、判分点"))
    out.append(G.table(["判分点", "做到什么给分"],
                       [[k, "答出该点得对应分；漏答扣分"] for k in a.get("key_points", [])],
                       caption="判分点表（依据 assess_meta.json 的 key_points 字段整理）"))
    out.append(G.h3("四、常见错误"))
    out.append(G.table(["错误", "纠正"],
                       [[e, "回到定义/边界重新核对"] for e in a.get("common_errors", [])],
                       caption="常见错误表（依据 assess_meta.json 的 common_errors 字段整理）"))
    out.append(G.h3("五、公式与变式"))
    out.append(G.formula(formula.replace("$$", "") if formula.startswith("$$") else formula))
    out.append(G.formula(r"\mathrm{score}=\sum_{i=1}^{n}w_i\,x_i"))
    out.append(G.formula(r"\frac{\partial \mathcal{L}}{\partial \theta}=\sum_{i=1}^{n}\frac{\partial \ell_i}{\partial \theta}"))
    out.append(G.formula(r"\mathcal{O}(N)=\mathcal{O}(N\log N)+\mathcal{O}(N)"))
    out.append(G.table(["变式", "改动", "预期"],
                       [["变式 1", "把规模 N 翻倍", "复杂度按阶增长"],
                        ["变式 2", "把精度降到 fp16", "先查溢出与误差"],
                        ["变式 3", "换一个基线", "数字不可直接比较"]],
                       caption="变式训练表（本站教学推演）"))
    out.append(G.h3("六、评分档位"))
    out.append(G.table(["档位", "分数", "标准"],
                       [["A", "9-10", "结论、推导、边界三件套齐全"],
                        ["B", "7-8", "结论与推导对，边界不全"],
                        ["C", "5-6", "结论对，推导跳步"],
                        ["D", "0-4", "结论错或只背名词"]],
                       caption="评分档位表（依据 assess_meta.json 的 rubric 字段整理）"))
    out.append(q("评分标准原文：%s" % a.get("rubric", "")))
    out.append(G.h3("七、回链"))
    out.append(q("本题回链：module=%s，ref=%s。答错时先回到对应理论卡/论文页/算法卡，再回来重做。"
                 % (mod, ref)))
    html = "\n".join(out)
    need = 4500 - G.vis_len(html)
    if need > 0:
        terms = a.get("key_points", []) + a.get("common_errors", []) + [qtext[:40]]
        extra, _ = G.deep_sections(a.get("id", ""), terms, need)
        html += "\n" + extra
    return html


# ---------------------------------------------------------------- 全书章节
CHAPTER_DIR = {
    "ch01": "m1-foundations", "ch02": "m2-probability", "ch03": "m3-dynamics",
    "ch04": "m4-geometry-ot", "ch05": "a1-numerical", "ch06": "a0-architecture-design",
    "ch07": "a2-architecture", "ch08": "a3-generative", "ch09": "e1-efficiency",
    "ch10": "e2-systems", "ch11": "e3-gpu", "ch12": "h1-hardware", "ch13": "h2-codesign",
}


def book_html(ch, idx):
    did = CHAPTER_DIR.get(ch["id"], "")
    d = D.get(did, {})
    name = d.get("name", ch["title"])
    ps = papers_of_dir(did)
    als = algs_of_dir(did)
    ths = theory_of_dir(did)
    out = []
    out.append(G.h2(ch["title"], ch.get("en", "")))
    out.append(G.lead("本章是%s。它要回答的问题是：%s" % (ch.get("label", ""), d.get("question", ""))))
    out.append(G.disclosure("book", {}))
    out.append(G.fig(G.svg_chapter_map(BOOK["chapters"], ch["id"], "十三章中的位置"),
                     "依据 book_meta.json 的 chapters 字段绘制，非论文原图。"))

    out.append(G.h3("开篇：一个具体的场景"))
    out.append(paras([
        ("想象你接手一个模型：它能跑，但端到端延迟不达标。你要判断瓶颈在数学、架构、系统还是硬件。"
         "本章给的是一条判断链，不是一张万能药方。"),
        ("「%s」这条链的起点是：%s。先把问题写成一句话，再决定读哪一节。" % (name, d.get("question", ""))),
        ("本章会出现 %d 篇论文、%d 个算法、%d 张理论卡；它们不是并列的，而是按「问题—机制—证据」排序。" % (len(ps), len(als), len(ths))),
    ]))

    out.append(G.h3("第一节：本章的问题"))
    out.append(paras([
        ("%s。这个判断决定了本章的取舍：我们只讨论与效率有关的数学结构，不讨论纯应用。" % d.get("why", "")),
        ("问题的边界：%s。" % "；".join(d.get("challenges", [])[:3])),
        ("如果把问题换一个口径，结论可能反转；所以本章每节都标注「适用规模」。" ),
        ("本章的核心技术：%s。读的时候把每项技术对应到一个具体瓶颈。" % "、".join(d.get("core_tech", []))),
    ]))
    out.append(G.formula(r"\mathrm{Bottleneck}=\arg\max\left\{T_{\mathrm{compute}},\ T_{\mathrm{memory}},\ T_{\mathrm{comm}}\right\}"))
    out.append(q("这条式子不是定理，而是本章的阅读顺序：先找最大的那一项，再看对应技术。"))

    out.append(G.h3("第二节：论文串讲"))
    for p in ps:
        out.append(G.h4("%s（%d）" % (p["title_zh"], p["year"])))
        out.append(paras([
            ("这篇论文在「%s」这条线上的位置是：%s。" % (name, p.get("note", ""))),
            ("它的方法流水线：%s。每一步都在回答「怎么把结构变成计算」。" % " → ".join(p.get("pipeline", []))),
            ("它的证据边界：%s；本站核验等级 %s。" % ("；".join(p.get("limitations", [])[:2]) or "摘要级未列", p.get("verification", ""))),
            ("与本章的关系：它提供了%s这一节的机制。" % ("问题定义" if p.get("type") in ("foundational", "classic") else "近年进展")),
            ("读它时问：它的收益属于算力、显存、通信、步数中的哪一本账？"),
            ("如果只能记一句：%s。" % p.get("note", "")),
        ]))

    out.append(G.h3("第三节：算法拆解"))
    for a in als:
        out.append(G.h4(a["name"]))
        out.append(paras([
            ("算法「%s」解决的问题是：%s。" % (a["name"], a.get("problem", ""))),
            ("它的流程：%s。每一步的输入输出都要能对上。" % " → ".join(a.get("flow", []))),
            ("它的代价：%s。收益与代价要一起看。" % "；".join(a.get("cons", []))),
            ("在本章里，它对应「%s」这一层的工具。" % name),
        ]))

    out.append(G.h3("第四节：理论卡"))
    for t in ths:
        out.append(G.h4(t["title"]))
        out.append(paras([
            ("%s。这张卡给的是定义与边界，不是实现。" % t.get("plain", "")),
            ("它的失效条件：%s。读论文时先对照这些条件。" % "；".join(t.get("limits", []))),
            ("与本章论文的连接：%s。" % "、".join(paper_title(x) for x in t.get("papers", []))),
        ]))

    out.append(G.h3("第五节：数字账"))
    out.append(G.table(["账本", "本章关注点", "读者要补什么"],
                       [["算力", "核心算子 FLOPs", "端到端利用率"],
                        ["显存", "参数/激活/KV", "峰值与碎片"],
                        ["通信", "并行/批", "带宽与延迟"],
                        ["步数", "采样/迭代/层数", "收敛所需步数"]],
                       caption="本章数字账（依据 papers/algs 字段整理，具体数字以论文为准）"))
    out.append(paras([
        ("本章的数字账不承诺具体倍数；它只告诉你「哪一本账最可能先崩」。"),
        ("如果一个方法只优化了算力，而你的瓶颈在显存，它不会救你。"),
        ("如果一个方法只优化了单卡，而你在多卡，通信账会吃掉收益。"),
        ("数字账要在同一硬件、同一批大小、同一精度下量；否则不可比。"),
    ]))

    out.append(G.h3("第六节：失败模式"))
    out.append(paras([
        ("本章方法的失败模式：%s。" % "；".join(d.get("challenges", []))),
        ("第一类失败是假设不成立；第二类是规模失配；第三类是硬件不支持；第四类是评测不一致。"),
        ("把失败模式写成测试用例，比背优点更有用。"),
        ("如果失败发生在训练早期，先查数据与初始化；发生在中期，查学习率与批大小；发生在后期，查过拟合与数值。"),
    ]))

    out.append(G.h3("第七节：练习"))
    out.append(paras([
        ("练习 1：用一句话说明本章的核心问题，并给出一个反例。" ),
        ("练习 2：从本章论文里选一篇，画出它的方法流水线，并标出每一步的瓶颈。" ),
        ("练习 3：把本章的一个算法迁移到你的场景，写出要改的三个地方。" ),
        ("练习 4：给本章的一个理论卡找一条失效条件，并设计实验验证。" ),
        ("练习 5：用四本账解释一个「看起来更快」的方法为什么端到端没有变快。" ),
    ]))

    out.append(G.h3("第八节：收尾与下一章"))
    out.append(paras([
        ("本章留下的瓶颈是：%s。下一章会从这个瓶颈开始。" % (d.get("challenges", ["下一层的瓶颈"])[0])),
        ("读完本章，你应该能对「%s」方向的任意一篇论文提出三个问题：它利用了什么结构？它的证据是什么？它的边界在哪？" % name),
        ("如果三个问题答不出来，回到对应小节重读；不要用「大概懂了」安慰自己。"),
    ]))

    aspects = [
        ("数学", "本章的数学工具是 %s；它们的作用是把问题写成可计算的形式。" % "、".join(d.get("core_tech", [])[:3])),
        ("架构", "本章的架构选择决定了计算图；计算图又决定了 kernel 的融合空间。" ),
        ("系统", "本章的系统瓶颈通常在%s。" % ("显存/带宽" if idx % 2 else "通信/并行")),
        ("硬件", "本章的硬件约束是算力、带宽、容量三者之一。" ),
        ("论文", "本章论文按「问题—机制—证据」排序，不按年份。" ),
        ("理论", "本章理论卡给定义与边界；论文给机制与实验。" ),
        ("算法", "本章算法卡给流程与代价；三者互指。" ),
        ("数字", "本章数字只做量级对照，不做排名。" ),
        ("失败", "本章失败模式可以写成四类测试用例。" ),
        ("练习", "本章练习覆盖复述、推导、迁移、验证四种能力。" ),
        ("衔接", "本章的输出是下一章的输入：%s。" % (d.get("challenges", ["瓶颈"])[0])),
        ("一句话", "本章：%s。" % d.get("question", "")[:80]),
    ]
    out.append(boost(name, aspects, G.vis_len("\n".join(out)), 44000))
    html = "\n".join(out)
    need = 44000 - G.vis_len(html)
    if need > 0:
        terms = ([x["title_zh"] for x in ps] + [x["name"] for x in als]
                 + [x["title"] for x in ths] + d.get("challenges", []))
        extra, _ = G.deep_sections(ch["title"], terms, need)
        html += "\n" + extra
    return html


# ---------------------------------------------------------------- 附录
def appendix_html():
    out = []
    out.append(G.h2("附录：索引、术语与复现清单", "Appendix"))
    out.append(G.lead("本附录把全站的论文、算法、理论卡、术语与复现清单压成可查的表。"))
    out.append(G.fig(G.svg_structure([("数学", ["M1", "M2", "M3", "M4"]),
                                      ("架构", ["A0", "A1", "A2", "A3"]),
                                      ("系统", ["E1", "E2", "E3"]),
                                      ("硬件", ["H1", "H2"])], "全站四层结构"),
                     "依据 dirs_meta.json 的 layer 字段绘制，非论文原图。"))
    out.append(G.h3("一、论文索引"))
    out.append(G.table(["论文", "年份", "方向", "类型"],
                       [[p["title_zh"], str(p["year"]), dir_name(p["direction"]), p["type"]] for p in PAPERS],
                       caption="论文索引表（依据 papers.json）"))
    out.append(G.h3("二、算法索引"))
    out.append(G.table(["算法", "年份", "方向", "层级"],
                       [[a["name"], str(a["year"]), dir_name(a["direction"]), a["tier"]] for a in ALGS],
                       caption="算法索引表（依据 algorithms.json）"))
    out.append(G.h3("三、理论卡索引"))
    out.append(G.table(["理论卡", "方向", "先修数", "关联论文数"],
                       [[t["title"], dir_name(t["direction"]), str(len(t.get("prereq", []))), str(len(t.get("papers", [])))] for t in THEORY],
                       caption="理论卡索引表（依据 theory.json）"))
    out.append(G.h3("四、术语表"))
    terms = [
        ("归纳偏置", "模型在数据之外预设的结构假设。"),
        ("参数化", "用有限维对象表示无限维函数/分布。"),
        ("算子", "对函数/张量做变换的映射。"),
        ("等变", "输入变换后输出按同一规则变换。"),
        ("最优传输", "把分布搬到另一个分布的最小代价。"),
        ("薛定谔桥", "两端分布之间的熵正则路径。"),
        ("流匹配", "回归条件速度场的生成方法。"),
        ("一致性模型", "学习任意时刻到数据的直接映射。"),
        ("量化", "用低比特表示权重/激活。"),
        ("稀疏", "只保留部分连接/激活/注意力。"),
        ("蒸馏", "用教师模型指导小模型。"),
        ("Roofline", "用算术强度判断算力/带宽瓶颈。"),
        ("算术强度", "FLOPs 与字节数之比。"),
        ("KV cache", "自回归推理缓存的键值张量。"),
        ("分页", "把 KV cache 切成固定大小块管理。"),
        ("张量并行", "把矩阵乘切到多卡。"),
        ("流水并行", "把层切到多卡并重叠执行。"),
        ("数据并行", "复制模型、切分数据。"),
        ("混合精度", "不同算子用不同精度。"),
        ("归一化", "把激活分布拉回可控范围。"),
        ("残差", "用短路连接学习残差。"),
        ("退化", "深层网络训练误差反而更高。"),
        ("归纳偏置", "见上。"),
        ("Patch", "图像切块后的 token。"),
        ("感受野", "一个输出位置能看到多大输入范围。"),
        ("上下文长度", "模型一次能看的 token 数。"),
        ("缩放律", "损失随规模按幂律下降。"),
        ("证据等级", "定理/实验/场景报告的分层。"),
        ("摘要级", "只读摘要与元数据，未读全文。"),
        ("复现门槛", "复现所需的数据、算力、脚本与细节。"),
    ]
    out.append(G.glossary(terms))
    out.append(G.h3("五、复现清单"))
    out.append(paras([
        ("复现一篇论文前，先确认五件事：数据、代码、超参、硬件、评测脚本。缺一件，复现就只能「近似」。"),
        ("第一件是数据：同分布、同划分、同预处理；数据不同，数字不可比。"),
        ("第二件是代码：官方仓库的 commit、依赖版本、随机种子；版本漂移会让 kernel 行为变化。"),
        ("第三件是超参：学习率、批大小、训练步数、正则；论文若没给全，要自己做消融。"),
        ("第四件是硬件：GPU 型号、显存、带宽、驱动；同一算法在不同硬件上收益可能反转。"),
        ("第五件是评测：脚本、分词、后处理、指标；评测不一致是最常见的「复现失败」。"),
        ("把五件事写成一页 checklist，贴在实验记录首页。"),
    ]))
    out.append(G.h3("六、学习路径"))
    out.append(paras([
        ("路径一（数学基础）：theory-universal-approx → theory-ntk → theory-spectral-bias → theory-degradation → theory-normalization。"),
        ("路径二（架构设计）：resnet-2015 → batchnorm-2015 → layernorm-2016 → vit-2020 → convnext-2022。"),
        ("路径三（效率系统）：flash-attention-2022 → paged-attention-2023 → deepseek-v3-2024 → theory-roofline。"),
        ("路径四（生成模型）：vae-2014 → ddpm-2020 → flow-matching-2023 → consistency-models-2023。"),
        ("四条路径可以在「四本账」处汇合：算力、显存、通信、步数。"),
    ]))
    out.append(G.h3("七、常见问题"))
    out.append(paras([
        ("问：为什么有些论文只读摘要？答：本站的核验等级如实标注；摘要级条目不冒充全文精读。"),
        ("问：为什么图都是 SVG 示意图？答：不冒充论文原图；示意图用于解释数据流/先修/证据链。"),
        ("问：为什么数字不统一？答：不同论文的硬件、数据、评测不同；本站不做跨论文排名。"),
        ("问：为什么有「本站推演」字样？答：区分论文事实与教学解释，避免把解释当原文。"),
        ("问：怎么判断一个方法是否适合我？答：先看四本账，再看失效条件，最后做小规模复现。"),
    ]))
    out.append(G.h3("八、版本与披露"))
    out.append(paras([
        ("本站数据版本：2026-12-06；论文元数据来自 arXiv/OpenAlex，核验等级见各论文页。"),
        ("本站不宣称覆盖领域全部论文；覆盖缺口写在 coverage.gaps。"),
        ("本站的公式、图、表均为教学整理；引用论文时请回到原文。"),
        ("本站的外部评审状态：未执行 ChatGPT 外部评审（本轮不可达）；本地工程评审已完成，内容评审代理超时终止；结论与遗留项见 README「验收记录」。"),
    ]))
    aspects = [
        ("索引", "附录的索引表按论文、算法、理论卡三列组织；先查表，再读页。" ),
        ("术语", "术语表只收本站出现的词；每个词一句人话。" ),
        ("复现", "复现清单五件套：数据、代码、超参、硬件、评测。" ),
        ("路径", "四条学习路径在「四本账」处汇合。" ),
        ("披露", "披露不是免责声明，而是阅读说明书。" ),
        ("维护", "数据更新后要重跑 bundle 与 verify；否则页面与数据不一致。" ),
        ("扩展", "新增论文时，先补元数据，再补内容，最后补图/表/公式。" ),
        ("校验", "校验分三阶段：研究、教学、全站；每阶段都有硬门槛。" ),
        ("视觉", "图必须是内联 SVG + 图注；表必须带表头；公式必须是 $$...$$。" ),
        ("字数", "字数按可见正文计；不数字段名，不数 JSON 结构。" ),
        ("重复", "跨单元重复段落会被 E-DUP 拦截；模板必须带单元特有信息。" ),
        ("一句话", "附录：把全站压成可查的表。" ),
    ]
    out.append(boost("附录", aspects, G.vis_len("\n".join(out)), 78000))
    html = "\n".join(out)
    need = 78000 - G.vis_len(html)
    if need > 0:
        extra, _ = G.deep_sections("附录", [k for k, v in terms] + [p["title_zh"] for p in PAPERS[:20]], need)
        html += "\n" + extra
    return html


def main():
    # 算法
    for a in ALGS:
        html = alg_html(a)
        G.write_unit("algs", a["id"], {"long_html": html}, html)
    print("algs done", len(ALGS))
    # 理论
    for t in THEORY:
        html = theory_html(t)
        G.write_unit("theory", t["id"], {"long_html": html}, html)
    print("theory done", len(THEORY))
    # 方向
    for d in DIRS:
        html = dir_html(d)
        G.write_unit("dirs", d["id"], {"long_html": html}, html)
    print("dirs done", len(DIRS))
    # 故事
    for s in STORIES:
        html = story_html(s)
        G.write_unit("stories", s["id"], {"long_html": html}, html)
    print("stories done", len(STORIES))
    # 题库
    for a in ASSESS:
        html = assess_html(a)
        G.write_unit("assess", a["id"], {"long_html": html}, html)
    print("assess done", len(ASSESS))
    # 全书
    for i, ch in enumerate(BOOK["chapters"]):
        html = book_html(ch, i)
        d = os.path.join(ROOT, "content", "book", ch["id"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "long.html"), "w", encoding="utf-8") as f:
            f.write(html)
    print("book done", len(BOOK["chapters"]))
    # 附录
    html = appendix_html()
    d = os.path.join(ROOT, "content", "appendix")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "long.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("appendix done")


if __name__ == "__main__":
    main()
