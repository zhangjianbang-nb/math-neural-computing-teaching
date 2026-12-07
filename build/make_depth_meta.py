#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成六层覆盖率元数据 build/depth_meta.json。

规则（宁可低报，不虚报）：
- done：该层有独立小节 + 达到该层标准（L2 有假设-定理-证明；L6 有本站可运行实验）。
- partial：有相关内容但没有达到该层标准。
- missing：没有该层内容。

审计发现：47 张非样板卡由 gen_units.py 的同一套模板生成（相同标题「五、复杂度与四本账」
「十一、术语小抄」「多视角补充」、相同填充句），正文里的「实验/复杂度」是通用模板段落，
不是该算法自己的推导或实验。因此这 47 张只在 L1（问题字段）标 done、L3 标 partial，
L2/L4/L5/L6 一律 missing。只有三张人工重写的样板卡标 L6 done。
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEEP = {
    "alg-universal-approx": {
        "experiments": ["experiments/uat/uat_exp.py", "experiments/uat/uat_results.json"],
        "evidence": {
            "L1": "L1 小节：紧集 K、C(K)、sup 范数、S_N 的定义与「存在 vs 学习」的区分",
            "L2": "L2 小节：判别性定义、Cybenko 定理、Hahn-Banach/Riesz 四步证明、sigmoidal 引理",
            "L3": "L3 小节：Barron 随机脊构造、随机特征闭式解、全参数优化三条路线",
            "L4": "L4 小节：ERM 目标、前向/反向伪代码、非凸/NTK/特征学习缺口",
            "L5": "L5 小节：参数计数、Barron 速率、Lipschitz 下界、优化/样本/硬件五类复杂度表",
            "L6": "L6 小节：42 组 CPU 实验 + 4 张表 + 4 张 SVG 图 + 失败分析 + 局限声明",
        },
        "note": "L6 研究卡：六层齐全，实验为本站纯 Python 小规模实验，不是论文复现。",
    },
    "alg-reverse-denoising": {
        "experiments": ["experiments/ddpm/ddpm_toy.py", "experiments/ddpm/ddpm_results.json"],
        "evidence": {
            "L1": "L1 小节：前向马尔可夫链、反向链、三个对象（前向条件/边缘/后验）的区分",
            "L2": "L2 小节：前向边缘闭式、后验配方、ELBO 三项、噪声预测参数化与简化损失",
            "L3": "L3 小节：U-Net/时间嵌入、反向采样公式、DDIM/Score SDE、Stable Diffusion 四层系统",
            "L4": "L4 小节：训练循环伪代码、EMA、损失加权、数值范围、采样稳定性",
            "L5": "L5 小节：训练一步 vs 采样 T 次、DDIM/蒸馏、三本账（训练/采样/显存）",
            "L6": "L6 小节：1D 双峰实验 + 公式一致性表 + 采样统计 + 直方图 + 噪声曲线 + 失败分析",
        },
        "note": "L6 研究卡：六层齐全，实验是 1D 玩具，不是图像生成复现。",
    },
    "alg-flash-tiling": {
        "experiments": ["experiments/flash/flash_sim.py", "experiments/flash/flash_results.json"],
        "evidence": {
            "L1": "L1 小节：S/P/O 公式、N×N 中间矩阵、SRAM 容量与 HBM 带宽瓶颈",
            "L2": "L2 小节：行 softmax、在线 softmax 三元组递推、归纳证明精确性",
            "L3": "L3 小节：分块 kernel 四步、因果掩码、反向重计算、kernel 融合、Tensor Core",
            "L4": "L4 小节：不改变学习目标/梯度，只改变 IO；与稀疏/低秩/线性注意力的区别",
            "L5": "L5 小节：FLOPs 不变、HBM 中间矩阵为 0、简化流量模型、SRAM 约束",
            "L6": "L6 小节：CPU 模拟精确性（6.7e-16）+ IO 计数表 + IO 图 + 失败分析",
        },
        "note": "L6 研究卡：六层齐全，实验是 CPU 模拟，不是 GPU 基准。",
    },
}

# gen_units.py 的模板签名：同一套标题与填充句。命中 >=2 个标题即视为模板卡。
TEMPLATE_HEADINGS = [
    "五、复杂度与四本账",
    "十一、术语小抄",
    "多视角补充",
    "八、失效条件",
    "九、工程实现清单",
]


def is_template(html):
    return sum(1 for h in TEMPLATE_HEADINGS if h in html) >= 2


def main():
    meta = json.load(open(os.path.join(ROOT, "build", "algs_meta.json"), encoding="utf-8"))
    cards = {}
    template_count = 0
    for m in meta:
        cid = m["id"]
        if cid in DEEP:
            layers = {k: {"status": "done", "evidence": v} for k, v in DEEP[cid]["evidence"].items()}
            cards[cid] = {
                "depth": "L6",
                "layers": layers,
                "experiments": DEEP[cid]["experiments"],
                "note": DEEP[cid]["note"],
            }
            continue
        p = os.path.join(ROOT, "content", "algs", cid, "long.html")
        html = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        tpl = is_template(html)
        if tpl:
            template_count += 1
        layers = {
            "L1": {"status": "done",
                   "evidence": "problem 字段给出该算法的数学问题/痛点；正文有对应小节"},
            "L2": {"status": "missing",
                   "evidence": "没有假设-定理-证明结构" + ("；正文中的『定理』只是模板提及" if tpl else "")},
            "L3": {"status": "partial",
                   "evidence": "idea/flow 给出构造思路与流程，但没有完整伪代码、数值稳定性与边界条件分析"},
            "L4": {"status": "missing",
                   "evidence": "没有训练目标推导、梯度计算与收敛分析" + ("；『训练/梯度』段落是通用模板" if tpl else "")},
            "L5": {"status": "missing",
                   "evidence": "没有区分函数类、范数、误差定义、常数与维度的复杂度分析" + ("；『复杂度与四本账』是通用模板" if tpl else "")},
            "L6": {"status": "missing",
                   "evidence": "没有本站可运行代码与结果文件" + ("；正文中的『实验』是通用模板段落" if tpl else "")},
        }
        cards[cid] = {
            "depth": "L1",
            "layers": layers,
            "experiments": [],
            "note": ("模板生成卡：只有 L1 问题 + L3 流程概要；L2/L4/L5/L6 未完成，正文中的"
                     "『复杂度』『实验』『多视角』段落是 gen_units.py 的通用模板，不计入覆盖率。"
                     if tpl else
                     "压缩版：有数学问题与构造概要；L2/L4/L5/L6 未完成。"),
        }

    counts = {}
    for lk in ["L1", "L2", "L3", "L4", "L5", "L6"]:
        counts[lk] = {"done": 0, "partial": 0, "missing": 0}
        for c in cards.values():
            counts[lk][c["layers"][lk]["status"]] += 1

    out = {
        "generated_at": "2026-12-07",
        "method": ("三张样板卡人工标为 L6。其余 47 张检测到 gen_units.py 模板签名（相同标题与填充句），"
                   "只标 L1 done、L3 partial，L2/L4/L5/L6 missing。done 的标准是该层有独立小节且达到该层标准。"),
        "total_cards": len(cards),
        "template_cards": template_count,
        "depth_counts": {
            "L6": sum(1 for c in cards.values() if c["depth"] == "L6"),
            "L1": sum(1 for c in cards.values() if c["depth"] == "L1"),
        },
        "layer_counts": counts,
        "cards": cards,
    }
    path = os.path.join(ROOT, "build", "depth_meta.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("wrote", path, "template_cards=", template_count)
    for lk in ["L1", "L2", "L3", "L4", "L5", "L6"]:
        print(lk, counts[lk])


if __name__ == "__main__":
    main()
