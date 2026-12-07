#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数学公式 ↔ 代码一致性的最小单元测试（stdlib unittest）。

运行：
    python3 -m unittest discover -s experiments/tests -v
"""
import math
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "uat"))
sys.path.insert(0, os.path.join(ROOT, "ddpm"))
sys.path.insert(0, os.path.join(ROOT, "flash"))

import uat_exp  # noqa: E402
import ddpm_toy  # noqa: E402
import flash_sim  # noqa: E402


class TestUATBackprop(unittest.TestCase):
    def test_gradient_matches_finite_difference(self):
        rng = random.Random(7)
        layers = uat_exp.init_mlp([2, 3, 1], "tanh", rng)
        x = [0.3, -0.7]
        y = 0.4
        pred, cache = uat_exp.forward(layers, x, "tanh")
        d = pred[0] - y
        gw, gb = uat_exp.backward(layers, cache, [2.0 * d], "tanh")
        # perturb one weight in the first layer
        eps = 1e-6
        W = layers[0][0]
        old = W[1][0]
        W[1][0] = old + eps
        p1, _ = uat_exp.forward(layers, x, "tanh")
        W[1][0] = old - eps
        p2, _ = uat_exp.forward(layers, x, "tanh")
        W[1][0] = old
        num = ((p1[0] - y) ** 2 - (p2[0] - y) ** 2) / (2 * eps)
        ana = gw[0][1][0]
        rel = abs(num - ana) / max(1.0, abs(ana))
        self.assertLess(rel, 1e-4, "analytic=%r numeric=%r rel=%r" % (ana, num, rel))

    def test_activation_derivatives(self):
        for z in [-1.3, -0.2, 0.0, 0.7, 2.1]:
            for act in ["tanh", "sigmoid", "relu"]:
                eps = 1e-6
                num = (uat_exp.act_value(act, z + eps) - uat_exp.act_value(act, z - eps)) / (2 * eps)
                ana = uat_exp.act_grad(act, z)
                if act == "relu" and abs(z) < 1e-5:
                    continue
                self.assertLess(abs(num - ana), 2e-5, "%s at %r: %r vs %r" % (act, z, num, ana))


class TestDDPMMath(unittest.TestCase):
    def test_forward_marginal_implementation(self):
        impl_err, mc_err, rows = ddpm_toy.check_forward_moments(n=800, seed=3)
        self.assertLess(impl_err, 1e-9)
        self.assertEqual(len(rows), ddpm_toy.T)

    def test_posterior_closed_form_matches_numeric_integral(self):
        err, rows = ddpm_toy.check_posterior_formula(n=8, seed=4)
        self.assertLess(err, 1e-6)
        self.assertEqual(len(rows), 8)

    def test_alpha_bar_decreases(self):
        self.assertAlmostEqual(ddpm_toy.AB[0], 1.0 - ddpm_toy.BETAS[0], places=12)
        for i in range(1, len(ddpm_toy.AB)):
            self.assertLess(ddpm_toy.AB[i], ddpm_toy.AB[i - 1])
        self.assertLess(ddpm_toy.AB[-1], 0.15)


class TestFlashExactness(unittest.TestCase):
    def test_tiled_matches_materialized(self):
        rng = random.Random(9)
        n, d = 24, 8
        Q = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
        K = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
        V = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(n)]
        O_ref, _, _ = flash_sim.ref_attention(Q, K, V)
        for Bq, Bk in [(4, 4), (8, 4), (12, 8)]:
            O_til, _ = flash_sim.tiled_attention(Q, K, V, Bq, Bk)
            self.assertLess(flash_sim.max_abs_diff(O_ref, O_til), 1e-12)

    def test_io_model_reduces_intermediate(self):
        io = flash_sim.io_model(256, 16, 32, 16)
        self.assertGreater(io["ratio_ref_over_tiled"], 1.0)
        self.assertLess(io["sram_tiled_elements"], io["sram_ref_elements"])

    def test_softmax_rows_sum_to_one(self):
        S = [[1.0, 2.0, 3.0], [-1.0, 0.0, 1.0]]
        P = flash_sim.softmax_rows(S)
        for row in P:
            self.assertAlmostEqual(sum(row), 1.0, places=12)


if __name__ == "__main__":
    unittest.main()
