#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用逼近定理的 CPU 数值实验（纯 Python，不依赖 numpy/torch）。

实验目的不是复现 Cybenko 1989 的证明，而是回答三个工程问题：
1. 单隐层网络的宽度增加时，训练后的 sup 误差是否下降？
2. 不同激活函数（tanh/sigmoid/relu）在同一宽度下的误差差异有多大？
3. 输入维度增加时，固定宽度/样本预算下的误差如何变化？
4. 在参数量接近时，深度是否比宽度更省参数？

所有数字都是本机 CPU、固定随机种子、固定训练预算下的实测值；
它们只说明“这个小实验里发生了什么”，不能外推为定理或论文结论。
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "uat_results.json")


# ---------------------------------------------------------------- activations
def act_value(name, z):
    if name == "tanh":
        return math.tanh(z)
    if name == "sigmoid":
        if z >= 0:
            return 1.0 / (1.0 + math.exp(-z))
        e = math.exp(z)
        return e / (1.0 + e)
    if name == "relu":
        return z if z > 0.0 else 0.0
    raise ValueError(name)


def act_grad(name, z, y=None):
    if name == "tanh":
        if y is None:
            y = math.tanh(z)
        return 1.0 - y * y
    if name == "sigmoid":
        if y is None:
            y = act_value(name, z)
        return y * (1.0 - y)
    if name == "relu":
        return 1.0 if z > 0.0 else 0.0
    raise ValueError(name)


# ---------------------------------------------------------------- MLP
def init_mlp(dims, act, rng):
    layers = []
    for i in range(len(dims) - 1):
        fan_in, fan_out = dims[i], dims[i + 1]
        scale = math.sqrt(2.0 / fan_in) if act == "relu" else math.sqrt(1.0 / fan_in)
        W = [[rng.gauss(0.0, scale) for _ in range(fan_in)] for _ in range(fan_out)]
        b = [0.0] * fan_out
        layers.append([W, b])
    return layers


def forward(layers, x, act):
    a = x
    cache = []
    last = len(layers) - 1
    for idx, (W, b) in enumerate(layers):
        z = [sum(W[i][j] * a[j] for j in range(len(a))) + b[i] for i in range(len(W))]
        cache.append((a, z))
        if idx < last:
            a = [act_value(act, v) for v in z]
        else:
            a = z
    return a, cache


def backward(layers, cache, grad_out, act):
    grads_W = []
    grads_b = []
    delta = grad_out
    for idx in reversed(range(len(layers))):
        a, _z = cache[idx]
        W, _b = layers[idx]
        grads_W.append([[delta[i] * a[j] for j in range(len(a))] for i in range(len(delta))])
        grads_b.append(delta[:])
        if idx > 0:
            da = [sum(W[i][j] * delta[i] for i in range(len(delta))) for j in range(len(a))]
            prev_z = cache[idx - 1][1]
            delta = [da[j] * act_grad(act, prev_z[j]) for j in range(len(da))]
    grads_W.reverse()
    grads_b.reverse()
    return grads_W, grads_b


def count_params(layers):
    return sum(len(W) * len(W[0]) + len(b) for W, b in layers)


def train_mlp(dims, act, data, steps=600, lr=0.02, seed=0, log_every=0):
    rng = random.Random(seed)
    layers = init_mlp(dims, act, rng)
    mW = [[[0.0] * len(row) for row in W] for W, _b in layers]
    vW = [[[0.0] * len(row) for row in W] for W, _b in layers]
    mB = [[0.0] * len(b) for _W, b in layers]
    vB = [[0.0] * len(b) for _W, b in layers]
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    n = len(data)
    loss_hist = []
    for t in range(1, steps + 1):
        gW = [[[0.0] * len(row) for row in W] for W, _b in layers]
        gB = [[0.0] * len(b) for _W, b in layers]
        loss = 0.0
        for x, y in data:
            pred, cache = forward(layers, x, act)
            diff = pred[0] - y
            loss += diff * diff
            gw, gb = backward(layers, cache, [2.0 * diff / n], act)
            for li in range(len(layers)):
                for i in range(len(gW[li])):
                    for j in range(len(gW[li][i])):
                        gW[li][i][j] += gw[li][i][j]
                for i in range(len(gB[li])):
                    gB[li][i] += gb[li][i]
        loss /= n
        loss_hist.append(loss)
        if log_every and t % log_every == 0:
            print("  step %d loss %.6f" % (t, loss))
        bc1 = 1.0 - beta1 ** t
        bc2 = 1.0 - beta2 ** t
        for li in range(len(layers)):
            W, b = layers[li]
            for i in range(len(W)):
                for j in range(len(W[i])):
                    g = gW[li][i][j]
                    mW[li][i][j] = beta1 * mW[li][i][j] + (1 - beta1) * g
                    vW[li][i][j] = beta2 * vW[li][i][j] + (1 - beta2) * g * g
                    mh = mW[li][i][j] / bc1
                    vh = vW[li][i][j] / bc2
                    W[i][j] -= lr * mh / (math.sqrt(vh) + eps)
                g = gB[li][i]
                mB[li][i] = beta1 * mB[li][i] + (1 - beta1) * g
                vB[li][i] = beta2 * vB[li][i] + (1 - beta2) * g * g
                mh = mB[li][i] / bc1
                vh = vB[li][i] / bc2
                b[i] -= lr * mh / (math.sqrt(vh) + eps)
    return layers, loss_hist


def eval_mlp(layers, act, points):
    sq = 0.0
    sup = 0.0
    for x, y in points:
        pred, _ = forward(layers, x, act)
        d = pred[0] - y
        sq += d * d
        sup = max(sup, abs(d))
    return sq / len(points), sup


# ---------------------------------------------------------------- targets
def target_sin(x):
    return math.sin(2.0 * math.pi * x[0])


def target_square(x):
    return x[0] * x[0]


def target_abs(x):
    return abs(x[0])


def target_ridge(x):
    return math.sin(sum(x))


def make_1d_data(fn, n_train, n_test, seed, lo=-1.0, hi=1.0):
    rng = random.Random(seed)
    train = []
    for _ in range(n_train):
        v = rng.uniform(lo, hi)
        train.append(([v], fn([v])))
    test = []
    for i in range(n_test):
        v = lo + (hi - lo) * i / (n_test - 1)
        test.append(([v], fn([v])))
    return train, test


def make_nd_data(fn, dim, n_train, n_test, seed, lo=-1.0, hi=1.0):
    rng = random.Random(seed)
    train = []
    for _ in range(n_train):
        v = [rng.uniform(lo, hi) for _ in range(dim)]
        train.append((v, fn(v)))
    test = []
    for _ in range(n_test):
        v = [rng.uniform(lo, hi) for _ in range(dim)]
        test.append((v, fn(v)))
    return train, test


def summarize(runs):
    """runs: list of dicts with metric keys; return mean/std per config."""
    groups = {}
    for r in runs:
        key = r["config"]
        groups.setdefault(key, []).append(r)
    out = []
    for key, rs in groups.items():
        vals = [r["sup"] for r in rs]
        m = sum(vals) / len(vals)
        sd = math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals)) if len(vals) > 1 else 0.0
        out.append({
            "config": key,
            "n": len(rs),
            "sup_mean": m,
            "sup_std": sd,
            "mse_mean": sum(r["mse"] for r in rs) / len(rs),
            "params": rs[0]["params"],
            "runs": rs,
        })
    return out


def run_suite(quick=False):
    steps_w = 300 if quick else 600
    steps_d = 200 if quick else 300
    widths = [4, 8, 16, 32, 48, 64]
    seeds = [0, 1, 2]
    width_runs = []
    for w in widths:
        for s in seeds:
            tr, te = make_1d_data(target_sin, 48 if quick else 60, 400, 100 + s)
            layers, hist = train_mlp([1, w, 1], "tanh", tr, steps=steps_w, lr=0.02, seed=s)
            mse, sup = eval_mlp(layers, "tanh", te)
            width_runs.append({"config": "w%d" % w, "width": w, "seed": s,
                               "mse": mse, "sup": sup, "params": count_params(layers),
                               "final_train_loss": hist[-1]})
            print("width w=%d seed=%d sup=%.5f" % (w, s, sup))

    act_runs = []
    for act in ["tanh", "sigmoid", "relu"]:
        for s in seeds:
            tr, te = make_1d_data(target_sin, 48 if quick else 60, 400, 200 + s)
            layers, hist = train_mlp([1, 32, 1], act, tr, steps=steps_w, lr=0.02, seed=s)
            mse, sup = eval_mlp(layers, act, te)
            act_runs.append({"config": act, "act": act, "seed": s,
                             "mse": mse, "sup": sup, "params": count_params(layers),
                             "final_train_loss": hist[-1]})
            print("act %s seed=%d sup=%.5f" % (act, s, sup))

    dim_runs = []
    for dim in [1, 2, 5, 10]:
        for s in seeds:
            tr, te = make_nd_data(target_ridge, dim, 80 if quick else 120, 300, 300 + s)
            layers, hist = train_mlp([dim, 32, 1], "tanh", tr, steps=steps_d, lr=0.02, seed=s)
            mse, sup = eval_mlp(layers, "tanh", te)
            dim_runs.append({"config": "d%d" % dim, "dim": dim, "seed": s,
                             "mse": mse, "sup": sup, "params": count_params(layers),
                             "final_train_loss": hist[-1]})
            print("dim n=%d seed=%d sup=%.5f" % (dim, s, sup))

    depth_runs = []
    for cfg, dims in [("d1w32", [1, 32, 1]), ("d2w8", [1, 8, 8, 1])]:
        for s in seeds:
            tr, te = make_1d_data(target_sin, 48 if quick else 60, 400, 400 + s)
            layers, hist = train_mlp(dims, "tanh", tr, steps=steps_w, lr=0.02, seed=s)
            mse, sup = eval_mlp(layers, "tanh", te)
            params = count_params(layers)
            depth_runs.append({"config": cfg, "seed": s, "mse": mse, "sup": sup,
                               "params": params, "final_train_loss": hist[-1]})
            print("depth %s seed=%d sup=%.5f" % (cfg, s, sup))

    return {
        "meta": {
            "device": "Mac mini M6 CPU, pure Python 3.9, no numpy/torch",
            "date": "2026-12-07",
            "purpose": "UAT 的教学级数值走查；不是论文复现，也不是 GPU 基准",
            "targets": {"width/activation/depth": "sin(2*pi*x), x in [-1,1]",
                        "dimension": "sin(sum(x)), x in [-1,1]^n"},
            "train_points": 48 if quick else 60,
            "test_points": 400,
            "steps": {"width_activation_depth": steps_w, "dimension": steps_d},
            "optimizer": "Adam, full batch, lr=0.02",
            "seeds": seeds,
            "quick": quick,
        },
        "width": summarize(width_runs),
        "activation": summarize(act_runs),
        "dimension": summarize(dim_runs),
        "depth": summarize(depth_runs),
        "raw": {"width": width_runs, "activation": act_runs,
                "dimension": dim_runs, "depth": depth_runs},
    }


# ---------------------------------------------------------------- SVG charts
def svg_line(title, xs, ys_list, labels, xlabel, ylabel, logy=False, width=760, height=340):
    """Simple multi-series line chart. xs numeric; ys_list list of series."""
    pad_l, pad_r, pad_t, pad_b = 64, 24, 40, 52
    iw, ih = width - pad_l - pad_r, height - pad_t - pad_b
    all_y = [y for ys in ys_list for y in ys]
    if logy:
        all_y = [math.log10(max(y, 1e-6)) for y in all_y]
    ymin, ymax = min(all_y), max(all_y)
    if ymax == ymin:
        ymax = ymin + 1.0
    pad = (ymax - ymin) * 0.08
    ymin -= pad
    ymax += pad
    xmin, xmax = min(xs), max(xs)
    if xmax == xmin:
        xmax = xmin + 1

    def px(x):
        return pad_l + (x - xmin) / (xmax - xmin) * iw

    def py(y):
        if logy:
            y = math.log10(max(y, 1e-6))
        return pad_t + ih - (y - ymin) / (ymax - ymin) * ih

    colors = ["#b5651d", "#2f6f8f", "#4a7c59", "#8a4f7d"]
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (width, height, title)]
    out.append('<rect x="0" y="0" width="%d" height="%d" fill="#fdfcf8"/>' % (width, height))
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="15" font-weight="700" fill="#3a3226">%s</text>' % (width // 2, title))
    # axes
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t, pad_l, pad_t + ih))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t + ih, pad_l + iw, pad_t + ih))
    # y ticks
    for k in range(5):
        yy = ymin + (ymax - ymin) * k / 4
        yp = py(10 ** yy if logy else yy)
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e5ddcc" stroke-width="0.8"/>' % (pad_l, yp, pad_l + iw, yp))
        lab = ("%.0e" % (10 ** yy)) if logy else ("%.3f" % yy)
        out.append('<text x="%d" y="%.1f" text-anchor="end" font-family="monospace" font-size="10" fill="#6b5d49">%s</text>' % (pad_l - 8, yp + 3, lab))
    # x ticks
    for x in xs:
        xp = px(x)
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#e5ddcc" stroke-width="0.8"/>' % (xp, pad_t, xp, pad_t + ih))
        out.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="monospace" font-size="10" fill="#6b5d49">%s</text>' % (xp, pad_t + ih + 16, str(x)))
    out.append('<text x="%d" y="%d" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="11" fill="#6b5d49">%s</text>' % (pad_l + iw // 2, height - 8, xlabel))
    out.append('<text x="16" y="%d" transform="rotate(-90 16 %d)" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="11" fill="#6b5d49">%s</text>' % (pad_t + ih // 2, pad_t + ih // 2, ylabel))
    # series
    for si, ys in enumerate(ys_list):
        pts = " ".join("%.1f,%.1f" % (px(x), py(y)) for x, y in zip(xs, ys))
        out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (pts, colors[si % len(colors)]))
        for x, y in zip(xs, ys):
            out.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (px(x), py(y), colors[si % len(colors)]))
    # legend
    lx = pad_l + 8
    for si, lab in enumerate(labels):
        ly = pad_t + 14 + si * 16
        out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2.2"/>' % (lx, ly, lx + 18, ly, colors[si % len(colors)]))
        out.append('<text x="%d" y="%d" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="10" fill="#3a3226">%s</text>' % (lx + 24, ly + 3, lab))
    out.append('</svg>')
    return "\n".join(out)


def svg_bars(title, labels, values, ylabel="sup error", width=760, height=320):
    pad_l, pad_r, pad_t, pad_b = 64, 24, 40, 52
    iw, ih = width - pad_l - pad_r, height - pad_t - pad_b
    vmax = max(values) * 1.15 if max(values) > 0 else 1.0
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (width, height, title)]
    out.append('<rect x="0" y="0" width="%d" height="%d" fill="#fdfcf8"/>' % (width, height))
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="15" font-weight="700" fill="#3a3226">%s</text>' % (width // 2, title))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t, pad_l, pad_t + ih))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t + ih, pad_l + iw, pad_t + ih))
    n = len(values)
    bw = iw / n * 0.55
    for i, (lab, v) in enumerate(zip(labels, values)):
        cx = pad_l + iw * (i + 0.5) / n
        h = v / vmax * ih
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#b5651d" opacity="0.85"/>' % (cx - bw / 2, pad_t + ih - h, bw, h))
        out.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="monospace" font-size="10" fill="#3a3226">%.4f</text>' % (cx, pad_t + ih - h - 6, v))
        out.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="10" fill="#6b5d49">%s</text>' % (cx, pad_t + ih + 16, lab))
    out.append('<text x="16" y="%d" transform="rotate(-90 16 %d)" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="11" fill="#6b5d49">%s</text>' % (pad_t + ih // 2, pad_t + ih // 2, ylabel))
    out.append('</svg>')
    return "\n".join(out)


def write_charts(res):
    charts = {}
    widths = [r["config"] for r in res["width"]]
    wvals = [r["sup_mean"] for r in res["width"]]
    charts["width"] = svg_line("宽度 vs sup 误差（sin 目标，tanh，3 seeds 均值）",
                               [int(c[1:]) for c in widths], [wvals], ["tanh"], "隐层宽度", "sup error")
    acts = [r["config"] for r in res["activation"]]
    avals = [r["sup_mean"] for r in res["activation"]]
    charts["activation"] = svg_bars("激活函数 vs sup 误差（宽度 32，3 seeds 均值）", acts, avals)
    dims = [r["config"] for r in res["dimension"]]
    dvals = [r["sup_mean"] for r in res["dimension"]]
    charts["dimension"] = svg_line("输入维度 vs sup 误差（sin(sum x)，宽度 32，3 seeds 均值）",
                                   [int(c[1:]) for c in dims], [dvals], ["tanh"], "输入维度 n", "sup error")
    depths = [r["config"] for r in res["depth"]]
    dpvals = [r["sup_mean"] for r in res["depth"]]
    charts["depth"] = svg_bars("深度 vs 宽度（参数量接近，3 seeds 均值）", depths, dpvals)
    return charts


def main():
    quick = "--quick" in sys.argv
    t0 = time.time()
    res = run_suite(quick=quick)
    res["charts"] = write_charts(res)
    res["meta"]["runtime_sec"] = round(time.time() - t0, 2)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print("wrote", OUT, "runtime", res["meta"]["runtime_sec"], "s")


if __name__ == "__main__":
    main()
