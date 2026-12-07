#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FlashAttention 的 CPU 模拟实验（纯 Python，不依赖 numpy/torch）。

这不是 GPU 基准，也不测真实 HBM 带宽。它只验证两件事：
1. 分块在线 softmax 与物化 softmax 的输出在浮点误差内完全一致；
2. 按标准 IO 模型计数，分块把 N×N 中间矩阵的 HBM 读写从 O(N^2) 降到 O(N^2*d/Bq)。

真实 GPU 上的延迟/吞吐必须以目标硬件实测为准，本站不把模拟数字当性能结论。
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "flash_results.json")


def matmul_scores(Q, K, d):
    n = len(Q)
    S = [[0.0] * n for _ in range(n)]
    inv = 1.0 / math.sqrt(d)
    for i in range(n):
        qi = Q[i]
        for j in range(n):
            kj = K[j]
            s = 0.0
            for k in range(d):
                s += qi[k] * kj[k]
            S[i][j] = s * inv
    return S


def softmax_rows(S):
    n = len(S)
    P = [[0.0] * n for _ in range(n)]
    for i in range(n):
        m = max(S[i])
        ex = [math.exp(v - m) for v in S[i]]
        z = sum(ex)
        P[i] = [v / z for v in ex]
    return P


def ref_attention(Q, K, V):
    n, d = len(Q), len(Q[0])
    S = matmul_scores(Q, K, d)
    P = softmax_rows(S)
    O = [[0.0] * d for _ in range(n)]
    for i in range(n):
        for j in range(n):
            p = P[i][j]
            if p == 0.0:
                continue
            vj = V[j]
            for k in range(d):
                O[i][k] += p * vj[k]
    return O, S, P


def tiled_attention(Q, K, V, Bq=16, Bk=16):
    """Online-softmax tiled attention. Returns O and per-block SRAM element count."""
    n, d = len(Q), len(Q[0])
    inv = 1.0 / math.sqrt(d)
    O = [[0.0] * d for _ in range(n)]
    for q0 in range(0, n, Bq):
        q1 = min(n, q0 + Bq)
        rows = q1 - q0
        m = [-float("inf")] * rows
        l = [0.0] * rows
        acc = [[0.0] * d for _ in range(rows)]
        for k0 in range(0, n, Bk):
            k1 = min(n, k0 + Bk)
            for ii in range(rows):
                qi = Q[q0 + ii]
                for jj in range(k0, k1):
                    kj = K[jj]
                    s = 0.0
                    for kk in range(d):
                        s += qi[kk] * kj[kk]
                    s *= inv
                    m_new = max(m[ii], s)
                    scale = math.exp(m[ii] - m_new) if m[ii] != -float("inf") else 0.0
                    p = math.exp(s - m_new)
                    l[ii] = l[ii] * scale + p
                    row = acc[ii]
                    vj = V[jj]
                    for kk in range(d):
                        row[kk] = row[kk] * scale + p * vj[kk]
                    m[ii] = m_new
        for ii in range(rows):
            z = l[ii]
            for kk in range(d):
                O[q0 + ii][kk] = acc[ii][kk] / z
    sram_elements = Bq * Bk + Bq * d * 2
    return O, sram_elements


def max_abs_diff(A, B):
    m = 0.0
    for ra, rb in zip(A, B):
        for a, b in zip(ra, rb):
            m = max(m, abs(a - b))
    return m


def io_model(n, d, Bq, Bk):
    """Element counts (not bytes), standard simplified HBM traffic model.

    Materialized: Q,K,V read; S write+read; P write+read; O write.
    Tiled: Q read once; K,V read once per Q block; O write once; no N^2 intermediate.
    """
    ref = 3 * n * d + 4 * n * n + n * d
    tiled = n * d + 2 * (math.ceil(n / Bq)) * n * d + n * d
    sram_ref = n * n
    sram_tiled = Bq * Bk
    return {
        "ref_elements": ref,
        "tiled_elements": tiled,
        "ratio_ref_over_tiled": ref / tiled,
        "sram_ref_elements": sram_ref,
        "sram_tiled_elements": sram_tiled,
    }


def run_case(n, d, Bq, Bk, seed):
    rng = random.Random(seed)
    Q = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
    K = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
    V = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
    O_ref, S, P = ref_attention(Q, K, V)
    O_til, sram = tiled_attention(Q, K, V, Bq, Bk)
    diff = max_abs_diff(O_ref, O_til)
    io = io_model(n, d, Bq, Bk)
    return {
        "n": n, "d": d, "Bq": Bq, "Bk": Bk, "seed": seed,
        "max_abs_diff": diff,
        "sram_elements_measured": sram,
        **io,
    }


def svg_io(rows, width=760, height=340):
    """Log-log chart of HBM element counts vs N."""
    pad_l, pad_r, pad_t, pad_b = 70, 24, 44, 52
    iw, ih = width - pad_l - pad_r, height - pad_t - pad_b
    ns = sorted(set(r["n"] for r in rows))
    ref = [r["ref_elements"] for r in rows if r["Bq"] == 16]
    til = [r["tiled_elements"] for r in rows if r["Bq"] == 16]
    vals = ref + til
    ymin, ymax = math.log10(min(vals)), math.log10(max(vals))
    pad = (ymax - ymin) * 0.1
    ymin -= pad
    ymax += pad
    xmin, xmax = math.log10(min(ns)), math.log10(max(ns))

    def px(n):
        return pad_l + (math.log10(n) - xmin) / (xmax - xmin) * iw

    def py(v):
        return pad_t + ih - (math.log10(v) - ymin) / (ymax - ymin) * ih

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="FlashAttention IO 元素计数" xmlns="http://www.w3.org/2000/svg">' % (width, height)]
    out.append('<rect width="%d" height="%d" fill="#fdfcf8"/>' % (width, height))
    out.append('<text x="%d" y="26" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="15" font-weight="700" fill="#3a3226">HBM 元素计数：物化注意力 vs 分块在线 softmax（d=16, Bq=Bk=16）</text>' % (width // 2))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t, pad_l, pad_t + ih))
    out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#8a7a5c" stroke-width="1.2"/>' % (pad_l, pad_t + ih, pad_l + iw, pad_t + ih))
    for k in range(5):
        yy = ymin + (ymax - ymin) * k / 4
        yp = pad_t + ih - ih * k / 4
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e5ddcc" stroke-width="0.8"/>' % (pad_l, yp, pad_l + iw, yp))
        out.append('<text x="%d" y="%.1f" text-anchor="end" font-family="monospace" font-size="10" fill="#6b5d49">%.0e</text>' % (pad_l - 8, yp + 3, 10 ** yy))
    for n in ns:
        xp = px(n)
        out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#e5ddcc" stroke-width="0.8"/>' % (xp, pad_t, xp, pad_t + ih))
        out.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="monospace" font-size="10" fill="#6b5d49">%d</text>' % (xp, pad_t + ih + 16, n))
    out.append('<text x="%d" y="%d" text-anchor="middle" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="11" fill="#6b5d49">序列长度 N</text>' % (pad_l + iw // 2, height - 8))
    for series, color, lab in [(ref, "#b5651d", "物化 S/P"), (til, "#2f6f8f", "分块在线")]:
        pts = " ".join("%.1f,%.1f" % (px(n), py(v)) for n, v in zip(ns, series))
        out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (pts, color))
        for n, v in zip(ns, series):
            out.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (px(n), py(v), color))
    out.append('<text x="%d" y="%d" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="10" fill="#b5651d">物化</text>' % (pad_l + 10, pad_t + 16))
    out.append('<text x="%d" y="%d" font-family="Noto Sans CJK SC, PingFang SC, sans-serif" font-size="10" fill="#2f6f8f">分块</text>' % (pad_l + 10, pad_t + 32))
    out.append('</svg>')
    return "\n".join(out)


def main():
    quick = "--quick" in sys.argv
    t0 = time.time()
    ns = [32, 64, 128, 256] if not quick else [16, 32, 64]
    rows = []
    for n in ns:
        for Bq, Bk in [(16, 16), (32, 16)]:
            r = run_case(n, 16, Bq, Bk, seed=n * 100 + Bq)
            rows.append(r)
            print("n=%d Bq=%d diff=%.3e ratio=%.2f" % (n, Bq, r["max_abs_diff"], r["ratio_ref_over_tiled"]))
    max_diff = max(r["max_abs_diff"] for r in rows)
    res = {
        "meta": {
            "device": "Mac mini M6 CPU, pure Python 3.9, no numpy/torch",
            "date": "2026-12-07",
            "purpose": "在线 softmax 精确性与 IO 计数走查；不是 GPU 基准",
            "d": 16,
            "block_sizes": [[16, 16], [32, 16]],
            "io_model": "元素计数，不含 dtype 字节；真实 HBM 流量受缓存/合并访问影响",
            "runtime_sec": 0,
        },
        "max_abs_diff_all": max_diff,
        "rows": rows,
        "charts": {"io": svg_io([r for r in rows if r["Bq"] == 16])},
    }
    res["meta"]["runtime_sec"] = round(time.time() - t0, 2)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print("max diff", max_diff, "runtime", res["meta"]["runtime_sec"], "s")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
