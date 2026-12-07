#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 experiments/*.json 转成六层算法卡里的表格片段。"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "experiments")


def load(path):
    with open(os.path.join(EXP, path), encoding="utf-8") as f:
        return json.load(f)


def fmt(x, nd=4):
    return ("%." + str(nd) + "f") % x


def sci(x):
    return "%.2e" % x


def fig(svg, caption):
    """验收器只认「内联 SVG + 非空 figcaption」的 figure。"""
    return '<figure class="img-fig">%s<figcaption>%s</figcaption></figure>' % (svg, caption)


def flow_svg(labels, caption):
    """六层研究卡的执行流程图：L1→L6 六个方框 + 箭头。"""
    n = len(labels)
    bw, gap, x0, y = 128, 18, 10, 42
    width = x0 * 2 + n * bw + (n - 1) * gap
    parts = ['<svg viewBox="0 0 %d 132" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (width, caption)]
    parts.append('<rect x="0" y="0" width="%d" height="132" fill="#fbfaf6"/>' % width)
    for i, (k, label) in enumerate(labels):
        x = x0 + i * (bw + gap)
        fill = "#e8f0f7" if i % 2 == 0 else "#eef6ef"
        stroke = "#9fb6c9" if i % 2 == 0 else "#a9c9b2"
        parts.append('<rect x="%d" y="%d" width="%d" height="52" rx="8" fill="%s" stroke="%s"/>' % (x, y, bw, fill, stroke))
        parts.append('<text x="%d" y="%d" text-anchor="middle" font-size="13" font-weight="700" fill="#24404f">%s</text>' % (x + bw // 2, y + 20, k))
        parts.append('<text x="%d" y="%d" text-anchor="middle" font-size="11.5" fill="#3f5563">%s</text>' % (x + bw // 2, y + 39, label))
        if i < n - 1:
            ax = x + bw + 2
            parts.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a9aa5" stroke-width="1.6"/>' % (ax, y + 26, ax + gap - 6, y + 26))
            parts.append('<polygon points="%d,%d %d,%d %d,%d" fill="#8a9aa5"/>' % (ax + gap - 6, y + 26, ax + gap - 12, y + 22, ax + gap - 12, y + 30))
    parts.append('<text x="%d" y="118" text-anchor="middle" font-size="10.5" fill="#7a8892">每一层都有产物与验收标准；缺层就标 missing，不用模板段落充数</text>' % (width // 2))
    parts.append('</svg>')
    return fig("".join(parts), caption)



def uat_tables():
    r = load("uat/uat_results.json")
    rows = []
    for x in r["width"]:
        rows.append("<tr><td>%s</td><td>%d</td><td>%s ± %s</td><td>%s</td></tr>" % (
            x["config"][1:], x["params"], fmt(x["sup_mean"]), fmt(x["sup_std"]), fmt(x["mse_mean"], 5)))
    width_table = ('<table class="mini"><thead><tr><th>隐层宽度 N</th><th>参数量</th>'
                   '<th>测试 sup 误差（3 seeds 均值±std）</th><th>测试 MSE</th></tr></thead><tbody>'
                   + "".join(rows) + "</tbody></table>")
    rows = []
    for x in r["activation"]:
        rows.append("<tr><td>%s</td><td>%d</td><td>%s ± %s</td><td>%s</td></tr>" % (
            x["config"], x["params"], fmt(x["sup_mean"]), fmt(x["sup_std"]), fmt(x["mse_mean"], 5)))
    act_table = ('<table class="mini"><thead><tr><th>激活函数</th><th>参数量</th>'
                 '<th>测试 sup 误差（3 seeds 均值±std）</th><th>测试 MSE</th></tr></thead><tbody>'
                 + "".join(rows) + "</tbody></table>")
    rows = []
    for x in r["dimension"]:
        rows.append("<tr><td>%s</td><td>%d</td><td>%s ± %s</td><td>%s</td></tr>" % (
            x["config"][1:], x["params"], fmt(x["sup_mean"]), fmt(x["sup_std"]), fmt(x["mse_mean"], 5)))
    dim_table = ('<table class="mini"><thead><tr><th>输入维度 n</th><th>参数量</th>'
                 '<th>测试 sup 误差（3 seeds 均值±std）</th><th>测试 MSE</th></tr></thead><tbody>'
                 + "".join(rows) + "</tbody></table>")
    rows = []
    for x in r["depth"]:
        rows.append("<tr><td>%s</td><td>%d</td><td>%s ± %s</td><td>%s</td></tr>" % (
            x["config"], x["params"], fmt(x["sup_mean"]), fmt(x["sup_std"]), fmt(x["mse_mean"], 5)))
    depth_table = ('<table class="mini"><thead><tr><th>结构</th><th>参数量</th>'
                   '<th>测试 sup 误差（3 seeds 均值±std）</th><th>测试 MSE</th></tr></thead><tbody>'
                   + "".join(rows) + "</tbody></table>")
    meta = ('<p class="note">实验元数据：%s；训练点 %d，测试网格 %d，宽度/激活/深度 %d 步，维度 %d 步，'
            'Adam 全批量 lr=0.02，3 个种子；总运行 %.1f 秒。目标函数：宽度/激活/深度为 sin(2πx)，'
            '维度实验为 sin(Σx)。</p>' % (
                r["meta"]["device"], r["meta"]["train_points"], r["meta"]["test_points"],
                r["meta"]["steps"]["width_activation_depth"], r["meta"]["steps"]["dimension"],
                r["meta"]["runtime_sec"]))
    return {
        "UAT_WIDTH_TABLE": width_table,
        "UAT_ACT_TABLE": act_table,
        "UAT_DIM_TABLE": dim_table,
        "UAT_DEPTH_TABLE": depth_table,
        "UAT_META": meta,
        "UAT_FLOW": flow_svg(
            [("L1", "函数空间"), ("L2", "Cybenko"), ("L3", "Barron 构造"),
             ("L4", "ERM/梯度"), ("L5", "五类复杂度"), ("L6", "CPU 实验")],
            "图 1　UAT 六层卡的执行流程：从函数空间稠密性到本站可复现实验。"),
        "UAT_WIDTH_CHART": fig(r["charts"]["width"], "图 2　隐层宽度 N 与测试 sup 误差（3 seeds 均值±std）；宽度 64 反弹说明固定预算下优化/样本误差成为瓶颈。"),
        "UAT_ACT_CHART": fig(r["charts"]["activation"], "图 3　tanh / sigmoid / relu 在同一预算下的 sup 误差；排序只对 sin 目标与这个预算成立。"),
        "UAT_DIM_CHART": fig(r["charts"]["dimension"], "图 4　输入维度 1/2/5/10 与 sup 误差；固定 N=32、120 个训练点，误差随维度上升。"),
        "UAT_DEPTH_CHART": fig(r["charts"]["depth"], "图 5　参数量接近时 1×32 与 2×8 的 sup 误差；3 个种子方差大，只能作为待验证信号。"),
    }


def ddpm_tables():
    r = load("ddpm/ddpm_results.json")
    c = r["checks"]
    s = r["samples"]
    rows = [
        ("前向边缘 q(x_t|x_0) 的代码实现误差（用实际 eps 样本的均值/方差/协方差核对）", sci(c["forward_moment_impl_err"])),
        ("前向边缘与总体公式的蒙特卡洛偏差（5000 样本）", fmt(c["forward_moment_mc_err"])),
        ("后验 q(x_{t-1}|x_t,x_0) 闭式均值/方差 vs 数值积分（40 组随机 (t,x0,xt)）", sci(c["posterior_formula_max_abs_err"])),
        ("训练 MLP 的噪声预测 MSE（500 个测试样本）", fmt(r["noise"]["model_mse"])),
        ("解析 oracle 的噪声预测 MSE（同一批测试样本）", fmt(r["noise"]["oracle_mse"])),
        ("训练 MLP 采样 vs 真实数据的 1D Wasserstein-1", fmt(s["w1_model_vs_data"])),
        ("解析 oracle 采样 vs 真实数据的 1D Wasserstein-1", fmt(s["w1_oracle_vs_data"])),
    ]
    check_table = ('<table class="mini"><thead><tr><th>检查项</th><th>结果</th></tr></thead><tbody>'
                   + "".join("<tr><td>%s</td><td class=\"num\">%s</td></tr>" % x for x in rows)
                   + "</tbody></table>")
    rows = []
    for name in ["data", "model", "oracle"]:
        st = s[name]
        rows.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            {"data": "真实数据", "model": "训练 MLP 采样", "oracle": "解析 oracle 采样"}[name],
            fmt(st["mean"]), fmt(st["std"])))
    stat_table = ('<table class="mini"><thead><tr><th>来源</th><th>均值</th><th>标准差</th></tr></thead><tbody>'
                  + "".join(rows) + "</tbody></table>")
    meta = ('<p class="note">实验元数据：%s；T=%d，β 从 %.3f 线性到 %.3f，ᾱ_T=%.4f；'
            '数据 %s；训练 %d 步、批 %d；模型 MLP 4-32-1 tanh；运行 %.1f 秒。</p>' % (
                r["meta"]["device"], r["meta"]["T"], r["meta"]["beta"][0], r["meta"]["beta"][1],
                r["meta"]["alpha_bar_T"], r["meta"]["data"], r["meta"]["train_steps"],
                r["meta"]["batch"], r["meta"]["runtime_sec"]))
    return {
        "DDPM_CHECK_TABLE": check_table,
        "DDPM_STAT_TABLE": stat_table,
        "DDPM_META": meta,
        "DDPM_FLOW": flow_svg(
            [("L1", "概率过程"), ("L2", "边缘/后验"), ("L3", "U-Net/采样"),
             ("L4", "噪声 MSE"), ("L5", "T 步账本"), ("L6", "1D 双峰")],
            "图 1　DDPM 六层卡的执行流程：从马尔可夫链到 1D 玩具采样。"),
        "DDPM_HIST_CHART": fig(r["charts"]["hist"], "图 2　真实数据、训练 MLP 采样、解析 oracle 采样的 1D 直方图；模型方差略低。"),
        "DDPM_NOISE_CHART": fig(r["charts"]["noise"], "图 3　噪声预测 MSE 随 t 的变化；高噪声步条件信息更少，误差更大。"),
    }


def flash_tables():
    r = load("flash/flash_results.json")
    rows = []
    for x in r["rows"]:
        rows.append("<tr><td>%d</td><td>%d</td><td>%d</td><td class=\"num\">%s</td><td class=\"num\">%s</td>"
                    "<td>%s</td><td>%d</td><td>%d</td></tr>" % (
                        x["n"], x["Bq"], x["Bk"], format(x["ref_elements"], ","),
                        format(x["tiled_elements"], ","), fmt(x["ratio_ref_over_tiled"], 2),
                        x["sram_ref_elements"], x["sram_tiled_elements"]))
    table = ('<table class="mini"><thead><tr><th>N</th><th>Bq</th><th>Bk</th>'
             '<th>物化 HBM 元素数</th><th>分块 HBM 元素数</th><th>比值</th>'
             '<th>物化 SRAM 元素</th><th>分块 SRAM 元素</th></tr></thead><tbody>'
             + "".join(rows) + "</tbody></table>")
    meta = ('<p class="note">实验元数据：%s；d=16；最大绝对误差 %s（双精度）；运行 %.1f 秒。'
            'IO 计数是简化模型（元素数，不含 dtype 字节与缓存效应），不是 GPU 带宽实测。</p>' % (
                r["meta"]["device"], sci(r["max_abs_diff_all"]), r["meta"]["runtime_sec"]))
    return {
        "FLASH_TABLE": table,
        "FLASH_META": meta,
        "FLASH_FLOW": flow_svg(
            [("L1", "IO 瓶颈"), ("L2", "在线 softmax"), ("L3", "分块 kernel"),
             ("L4", "反向重计算"), ("L5", "HBM/SRAM"), ("L6", "CPU 模拟")],
            "图 1　FlashAttention 六层卡的执行流程：从 N×N 中间矩阵的搬运问题到 CPU 精确性/IO 计数。"),
        "FLASH_IO_CHART": fig(r["charts"]["io"], "图 2　物化注意力与分块注意力的 HBM 元素数随 N 变化；比值依赖 Bq/d，不是固定加速倍数。"),
    }


def all_snippets():
    d = {}
    d.update(uat_tables())
    d.update(ddpm_tables())
    d.update(flash_tables())
    return d


if __name__ == "__main__":
    for k in all_snippets():
        print(k, "ok")
