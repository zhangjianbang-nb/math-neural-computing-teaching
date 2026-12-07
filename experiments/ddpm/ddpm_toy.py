#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DDPM 的 1D 玩具实验（纯 Python，不依赖 numpy/torch）。

这不是 DDPM 论文复现，而是把三个数学对象变成可执行检查：
1. 前向边缘 q(x_t|x_0) 的均值/方差是否与闭式公式一致；
2. 后验 q(x_{t-1}|x_t,x_0) 的高斯闭式均值/方差是否与数值积分一致；
3. 用解析 oracle 噪声和训练出的小 MLP 跑反向链，能否恢复双峰分布。

所有数字都是本机 CPU、固定种子、固定预算下的实测值。
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "uat"))
from uat_exp import init_mlp, forward, backward, count_params  # noqa: E402

OUT = os.path.join(HERE, "ddpm_results.json")
T = 40
BETA_START, BETA_END = 0.005, 0.12
MUS = [-1.2, 1.2]
SIGMA = 0.35
WEIGHTS = [0.5, 0.5]


def beta_schedule():
    betas = [BETA_START + (BETA_END - BETA_START) * t / (T - 1) for t in range(T)]
    alphas = [1.0 - b for b in betas]
    ab = []
    prod = 1.0
    for a in alphas:
        prod *= a
        ab.append(prod)
    return betas, alphas, ab


BETAS, ALPHAS, AB = beta_schedule()


def sample_data(rng):
    k = 0 if rng.random() < WEIGHTS[0] else 1
    return rng.gauss(MUS[k], SIGMA)


def mixture_pdf(x):
    s = math.sqrt(2.0 * math.pi) * SIGMA
    return sum(w * math.exp(-0.5 * ((x - m) / SIGMA) ** 2) / s for w, m in zip(WEIGHTS, MUS))


def forward_sample(x0, t, rng):
    """t is 1-based; returns x_t and eps."""
    ab = AB[t - 1]
    eps = rng.gauss(0.0, 1.0)
    return math.sqrt(ab) * x0 + math.sqrt(1.0 - ab) * eps, eps


def posterior_closed_form(x0, xt, t):
    """q(x_{t-1}|x_t,x_0) for t>=2, 1-based t."""
    ab_prev = AB[t - 2]
    ab_t = AB[t - 1]
    beta = BETAS[t - 1]
    alpha = ALPHAS[t - 1]
    coef_x0 = math.sqrt(ab_prev) * beta / (1.0 - ab_t)
    coef_xt = math.sqrt(alpha) * (1.0 - ab_prev) / (1.0 - ab_t)
    mean = coef_x0 * x0 + coef_xt * xt
    var = beta * (1.0 - ab_prev) / (1.0 - ab_t)
    return mean, var


def posterior_numeric(x0, xt, t, lo=-8.0, hi=8.0, n=4001):
    """Numerically integrate prior*likelihood on a grid, return mean/var."""
    ab_prev = AB[t - 2]
    beta = BETAS[t - 1]
    alpha = ALPHAS[t - 1]
    mu0 = math.sqrt(ab_prev) * x0
    var0 = 1.0 - ab_prev
    step = (hi - lo) / (n - 1)
    vals = []
    total = 0.0
    for i in range(n):
        x = lo + i * step
        p = math.exp(-0.5 * (x - mu0) ** 2 / var0) / math.sqrt(2 * math.pi * var0)
        lik = math.exp(-0.5 * (xt - math.sqrt(alpha) * x) ** 2 / beta) / math.sqrt(2 * math.pi * beta)
        v = p * lik
        vals.append((x, v))
        total += v
    mean = sum(x * v for x, v in vals) / total
    var = sum(v * (x - mean) ** 2 for x, v in vals) / total
    return mean, var


def oracle_eps(xt, t):
    """E[eps|x_t] for the two-component Gaussian mixture."""
    ab = AB[t - 1]
    r = []
    for w, m in zip(WEIGHTS, MUS):
        # q(x0|xt,k) is Gaussian; marginal xt|k ~ N(sqrt(ab)m, 1-ab+ab*sigma^2)
        var = 1.0 - ab + ab * SIGMA * SIGMA
        r.append(w * math.exp(-0.5 * (xt - math.sqrt(ab) * m) ** 2 / var) / math.sqrt(2 * math.pi * var))
    z = sum(r)
    ex0 = 0.0
    for rk, m in zip(r, MUS):
        # posterior mean of x0 given xt and component k
        prec = 1.0 / (SIGMA * SIGMA) + ab / (1.0 - ab)
        mean = (m / (SIGMA * SIGMA) + math.sqrt(ab) * xt / (1.0 - ab)) / prec
        ex0 += (rk / z) * mean
    return (xt - math.sqrt(ab) * ex0) / math.sqrt(1.0 - ab)


def train_model(data, steps=1500, batch=64, lr=0.01, seed=0, hidden=32):
    rng = random.Random(seed + 9000)
    dims = [4, hidden, 1]
    layers = init_mlp(dims, "tanh", rng)
    mW = [[[0.0] * len(row) for row in W] for W, _b in layers]
    vW = [[[0.0] * len(row) for row in W] for W, _b in layers]
    mB = [[0.0] * len(b) for _W, b in layers]
    vB = [[0.0] * len(b) for _W, b in layers]
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    losses = []
    for step in range(1, steps + 1):
        gW = [[[0.0] * len(row) for row in W] for W, _b in layers]
        gB = [[0.0] * len(b) for _W, b in layers]
        batch_loss = 0.0
        for _ in range(batch):
            x0 = sample_data(rng)
            t = rng.randint(1, T)
            xt, e = forward_sample(x0, t, rng)
            tn = (t - 1) / (T - 1)
            feat = [xt, tn, math.sin(2 * math.pi * tn), math.cos(2 * math.pi * tn)]
            pred, cache = forward(layers, feat, "tanh")
            d = pred[0] - e
            batch_loss += d * d
            gw, gb = backward(layers, cache, [2.0 * d / batch], "tanh")
            for li in range(len(layers)):
                for i in range(len(gW[li])):
                    for j in range(len(gW[li][i])):
                        gW[li][i][j] += gw[li][i][j]
                for i in range(len(gB[li])):
                    gB[li][i] += gb[li][i]
        batch_loss /= batch
        losses.append(batch_loss)
        bc1 = 1.0 - beta1 ** step
        bc2 = 1.0 - beta2 ** step
        for li in range(len(layers)):
            W, b = layers[li]
            for i in range(len(W)):
                for j in range(len(W[i])):
                    g = gW[li][i][j]
                    mW[li][i][j] = beta1 * mW[li][i][j] + (1 - beta1) * g
                    vW[li][i][j] = beta2 * vW[li][i][j] + (1 - beta2) * g * g
                    W[i][j] -= lr * (mW[li][i][j] / bc1) / (math.sqrt(vW[li][i][j] / bc2) + eps)
                g = gB[li][i]
                mB[li][i] = beta1 * mB[li][i] + (1 - beta1) * g
                vB[li][i] = beta2 * vB[li][i] + (1 - beta2) * g * g
                b[i] -= lr * (mB[li][i] / bc1) / (math.sqrt(vB[li][i] / bc2) + eps)
    return layers, losses


def eval_noise(layers, n=500, seed=1234):
    rng = random.Random(seed)
    sq = 0.0
    sq_oracle = 0.0
    per_t = [[] for _ in range(T)]
    for _ in range(n):
        x0 = sample_data(rng)
        t = rng.randint(1, T)
        xt, e = forward_sample(x0, t, rng)
        tn = (t - 1) / (T - 1)
        pred, _ = forward(layers, [xt, tn, math.sin(2 * math.pi * tn), math.cos(2 * math.pi * tn)], "tanh")
        d = pred[0] - e
        sq += d * d
        d2 = oracle_eps(xt, t) - e
        sq_oracle += d2 * d2
        per_t[t - 1].append(d * d)
    per_t_mse = [sum(v) / len(v) if v else 0.0 for v in per_t]
    return sq / n, sq_oracle / n, per_t_mse


def sample_reverse(layers, n=1200, seed=77, oracle=False):
    rng = random.Random(seed)
    xs = []
    for _ in range(n):
        xt = rng.gauss(0.0, 1.0)
        for t in range(T, 0, -1):
            ab = AB[t - 1]
            beta = BETAS[t - 1]
            alpha = ALPHAS[t - 1]
            tn = (t - 1) / (T - 1)
            if oracle:
                e = oracle_eps(xt, t)
            else:
                e, _ = forward(layers, [xt, tn, math.sin(2 * math.pi * tn), math.cos(2 * math.pi * tn)], "tanh")
                e = e[0]
            mean = (xt - beta / math.sqrt(1.0 - ab) * e) / math.sqrt(alpha)
            if t > 1:
                xt = mean + math.sqrt(beta) * rng.gauss(0.0, 1.0)
            else:
                xt = mean
        xs.append(xt)
    return xs


def w1_distance(a, b):
    a = sorted(a)
    b = sorted(b)
    # equal-size empirical W1
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def hist_counts(xs, lo=-3.0, hi=3.0, bins=24):
    counts = [0] * bins
    for x in xs:
        k = int((x - lo) / (hi - lo) * bins)
        if 0 <= k < bins:
            counts[k] += 1
    return counts


def check_forward_moments(n=5000, seed=5):
    """Return (implementation error, Monte-Carlo error, rows).

    implementation error uses the actual eps sample mean/variance/covariance,
    so it checks the arithmetic of x_t = sqrt(ab)x_0 + sqrt(1-ab)eps.
    Monte-Carlo error compares against the population formula with Var(eps)=1.
    """
    rng = random.Random(seed)
    x0s = [sample_data(rng) for _ in range(n)]
    m0 = sum(x0s) / n
    v0 = sum((x - m0) ** 2 for x in x0s) / n
    impl_err = 0.0
    mc_err = 0.0
    rows = []
    for t in range(1, T + 1):
        a = math.sqrt(AB[t - 1])
        b = math.sqrt(1.0 - AB[t - 1])
        pairs = [forward_sample(x0, t, rng) for x0 in x0s]
        xts = [p[0] for p in pairs]
        epss = [p[1] for p in pairs]
        mt = sum(xts) / n
        vt = sum((x - mt) ** 2 for x in xts) / n
        me = sum(epss) / n
        ve = sum((e - me) ** 2 for e in epss) / n
        cov = sum((x0s[i] - m0) * (epss[i] - me) for i in range(n)) / n
        em_impl = a * m0 + b * me
        ev_impl = a * a * v0 + b * b * ve + 2.0 * a * b * cov
        em_pop = a * m0
        ev_pop = a * a * v0 + b * b
        impl_err = max(impl_err, abs(mt - em_impl), abs(vt - ev_impl))
        mc_err = max(mc_err, abs(mt - em_pop), abs(vt - ev_pop))
        rows.append({"t": t, "mean_emp": mt, "mean_theory": em_pop,
                     "var_emp": vt, "var_theory": ev_pop,
                     "mean_impl": em_impl, "var_impl": ev_impl})
    return impl_err, mc_err, rows


def check_posterior_formula(n=40, seed=11):
    rng = random.Random(seed)
    max_err = 0.0
    rows = []
    for _ in range(n):
        t = rng.randint(2, T)
        x0 = sample_data(rng)
        xt, _ = forward_sample(x0, t, rng)
        m1, v1 = posterior_closed_form(x0, xt, t)
        m2, v2 = posterior_numeric(x0, xt, t)
        max_err = max(max_err, abs(m1 - m2), abs(v1 - v2))
        rows.append({"t": t, "x0": x0, "xt": xt,
                     "mean_closed": m1, "mean_numeric": m2,
                     "var_closed": v1, "var_numeric": v2})
    return max_err, rows


def svg_hist(data_counts, model_counts, oracle_counts, lo=-3.0, hi=3.0, width=760, height=340):
    bins = len(data_counts)
    pad_l, pad_r, pad_t, pad_b = 52, 20, 40, 52
    iw, ih = width - pad_l - pad_r, height - pad_t - pad_b
    vmax = max(max(data_counts), max(model_counts), max(oracle_counts)) * 1.15 or 1
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="DDPM 1D 采样分布对比" xmlns="http://www.w3.org/2000/svg">' % (width, height)]
    out.append('<rect width="%d" height="%d" fill="#fdfcf8"/>' % (width, height))
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="15" font-weight="700" fill="#3a3226">1D 双峰分布：真实 vs 反向采样</text>' % (width // 2))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t, pad_l, pad_t + ih))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t + ih, pad_l + iw, pad_t + ih))
    bw = iw / bins
    colors = {"data": "#8a7a5c", "model": "#b5651d", "oracle": "#2f6f8f"}
    for i in range(bins):
        x = pad_l + i * bw
        for name, counts, off in [("data", data_counts, 0.12), ("model", model_counts, 0.42), ("oracle", oracle_counts, 0.72)]:
            h = counts[i] / vmax * ih
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" opacity="0.82"/>' % (x + bw * off, pad_t + ih - h, bw * 0.26, h, colors[name]))
    for k in range(5):
        xv = lo + (hi - lo) * k / 4
        xp = pad_l + iw * k / 4
        out.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="monospace" font-size="10" fill="#6b5d49">%.1f</text>' % (xp, pad_t + ih + 16, xv))
    out.append('<text x="%d" y="%d" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="11" fill="#6b5d49">x</text>' % (pad_l + iw // 2, height - 8))
    lx = pad_l + 8
    for i, (name, lab) in enumerate([("data", "真实数据"), ("model", "训练 MLP 采样"), ("oracle", "解析 oracle 采样")]):
        ly = pad_t + 14 + i * 16
        out.append('<rect x="%d" y="%d" width="12" height="10" fill="%s"/>' % (lx, ly - 8, colors[name]))
        out.append('<text x="%d" y="%d" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="10" fill="#3a3226">%s</text>' % (lx + 18, ly, lab))
    out.append('</svg>')
    return "\n".join(out)


def svg_noise_curve(per_t, width=760, height=300):
    pad_l, pad_r, pad_t, pad_b = 56, 20, 40, 50
    iw, ih = width - pad_l - pad_r, height - pad_t - pad_b
    vmax = max(per_t) * 1.15 or 1
    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="噪声预测 MSE 随 t 变化" xmlns="http://www.w3.org/2000/svg">' % (width, height)]
    out.append('<rect width="%d" height="%d" fill="#fdfcf8"/>' % (width, height))
    out.append('<text x="%d" y="24" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="15" font-weight="700" fill="#3a3226">噪声预测 MSE 随扩散步 t 的变化（500 个测试样本）</text>' % (width // 2))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t, pad_l, pad_t + ih))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t + ih, pad_l + iw, pad_t + ih))
    pts = []
    for i, v in enumerate(per_t):
        x = pad_l + iw * i / (len(per_t) - 1)
        y = pad_t + ih - v / vmax * ih
        pts.append("%.1f,%.1f" % (x, y))
    out.append('<polyline points="%s" fill="none" stroke="#b5651d" stroke-width="2.2"/>' % " ".join(pts))
    for k in range(5):
        yv = vmax * k / 4
        yp = pad_t + ih - ih * k / 4
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e5ddcc" stroke-width="0.8"/>' % (pad_l, yp, pad_l + iw, yp))
        out.append('<text x="%d" y="%.1f" text-anchor="end" font-family="monospace" font-size="10" fill="#6b5d49">%.3f</text>' % (pad_l - 8, yp + 3, yv))
    for t in [1, 10, 20, 30, 40]:
        xp = pad_l + iw * (t - 1) / (len(per_t) - 1)
        out.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="monospace" font-size="10" fill="#6b5d49">%d</text>' % (xp, pad_t + ih + 16, t))
    out.append('<text x="%d" y="%d" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="11" fill="#6b5d49">扩散步 t</text>' % (pad_l + iw // 2, height - 8))
    out.append('</svg>')
    return "\n".join(out)


def main():
    quick = "--quick" in sys.argv
    t0 = time.time()
    steps = 300 if quick else 1500
    n_sample = 300 if quick else 1200
    rng = random.Random(2026)
    # fixed data sample for histogram
    data_pts = [sample_data(rng) for _ in range(n_sample)]

    fwd_impl_err, fwd_mc_err, fwd_rows = check_forward_moments(n=2000 if quick else 5000)
    post_err, post_rows = check_posterior_formula(n=10 if quick else 40)

    train_pts = [sample_data(rng) for _ in range(2000)]
    layers, losses = train_model(train_pts, steps=steps, batch=32 if quick else 64, lr=0.01, seed=42)
    noise_mse, oracle_mse, per_t = eval_noise(layers, n=200 if quick else 500)

    model_samples = sample_reverse(layers, n=n_sample, seed=77, oracle=False)
    oracle_samples = sample_reverse(layers, n=n_sample, seed=78, oracle=True)
    data_sorted = sorted(data_pts)
    model_sorted = sorted(model_samples)
    oracle_sorted = sorted(oracle_samples)

    def stats(xs):
        m = sum(xs) / len(xs)
        v = sum((x - m) ** 2 for x in xs) / len(xs)
        return {"mean": m, "std": math.sqrt(v)}

    bins = 24
    data_counts = hist_counts(data_pts, bins=bins)
    model_counts = hist_counts(model_samples, bins=bins)
    oracle_counts = hist_counts(oracle_samples, bins=bins)

    res = {
        "meta": {
            "device": "Mac mini M6 CPU, pure Python 3.9, no numpy/torch",
            "date": "2026-12-07",
            "purpose": "DDPM 数学公式的 1D 数值走查；不是论文复现，也不是图像生成",
            "T": T,
            "beta": [BETA_START, BETA_END],
            "alpha_bar_T": AB[-1],
            "data": "0.5*N(-1.2,0.35^2)+0.5*N(1.2,0.35^2)",
            "train_steps": steps,
            "batch": 32 if quick else 64,
            "model": "MLP 4-32-1, tanh, Adam lr=0.01",
            "seeds": {"train": 42, "sample_model": 77, "sample_oracle": 78},
            "runtime_sec": 0,
        },
        "checks": {
            "forward_moment_impl_err": fwd_impl_err,
            "forward_moment_mc_err": fwd_mc_err,
            "posterior_formula_max_abs_err": post_err,
            "forward_rows": fwd_rows,
            "posterior_rows": post_rows,
        },
        "noise": {
            "model_mse": noise_mse,
            "oracle_mse": oracle_mse,
            "per_t_mse": per_t,
        },
        "samples": {
            "data": stats(data_pts),
            "model": stats(model_samples),
            "oracle": stats(oracle_samples),
            "w1_model_vs_data": w1_distance(model_sorted, data_sorted),
            "w1_oracle_vs_data": w1_distance(oracle_sorted, data_sorted),
        },
        "hist": {"data": data_counts, "model": model_counts, "oracle": oracle_counts,
                 "range": [-3.0, 3.0], "bins": bins},
        "charts": {
            "hist": svg_hist(data_counts, model_counts, oracle_counts),
            "noise": svg_noise_curve(per_t),
        },
        "loss_tail": losses[-10:],
    }
    res["meta"]["runtime_sec"] = round(time.time() - t0, 2)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "forward_impl_err": fwd_impl_err, "forward_mc_err": fwd_mc_err, "posterior_err": post_err,
        "noise_model": noise_mse, "noise_oracle": oracle_mse,
        "w1_model": res["samples"]["w1_model_vs_data"],
        "w1_oracle": res["samples"]["w1_oracle_vs_data"],
        "stats": res["samples"], "runtime": res["meta"]["runtime_sec"],
    }, ensure_ascii=False, indent=2))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
