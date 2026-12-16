"""
Unit Tests & Differential Validation Suite untuk memverifikasi kebenaran
ketiga algoritma (Brute Force, Greedy, Program Dinamis) sebelum digunakan pada makalah.

Cara menjalankan mandiri:
    python test_validation.py
"""

from __future__ import annotations

import random
import unittest

from algorithms import (
    solve_brute_force,
    solve_dp_custom_resolution,
    solve_dynamic_programming,
    solve_greedy,
    validate_solution_invariants,
)
from dataset_rkpdes import ProjectItem, get_rkpdes_dataset


class TestKnapsackAlgorithms(unittest.TestCase):
    def test_classic_counter_example_greedy_fails(self) -> None:
        """Kasus buku teks klasik di mana rasio tertinggi menipu algoritma Greedy."""
        items = [
            ProjectItem("C1", "Proyek Rasio Tinggi Kecil", "Umum", 10, 60),   # rasio 6.0
            ProjectItem("C2", "Proyek Menengah A", "Umum", 20, 100),          # rasio 5.0
            ProjectItem("C3", "Proyek Menengah B", "Umum", 30, 120),          # rasio 4.0
        ]
        cap = 50
        bf = solve_brute_force(items, cap)
        gr = solve_greedy(items, cap)
        dp = solve_dynamic_programming(items, cap)

        # Optimal: C2 + C3 = biaya 50, manfaat 220
        # Greedy : C1 + C2 = biaya 30, manfaat 160 (sisa 20 tidak cukup untuk C3)
        self.assertEqual(bf.total_value, 220)
        self.assertEqual(dp.total_value, 220)
        self.assertEqual(gr.total_value, 160)
        self.assertLess(gr.total_value, dp.total_value)

    def test_edge_cases(self) -> None:
        """Menguji kasus batas: kapasitas 0, daftar kosong, kapasitas sangat kecil, kapasitas penuh."""
        items = get_rkpdes_dataset(6)

        # Kapasitas 0
        for solver in (solve_brute_force, solve_greedy, solve_dynamic_programming):
            res = solver(items, 0)
            self.assertEqual(res.total_value, 0)
            self.assertEqual(res.total_cost, 0)
            self.assertEqual(res.selected_items, [])

        # Daftar kosong
        for solver in (solve_brute_force, solve_greedy, solve_dynamic_programming):
            res = solver([], 100)
            self.assertEqual(res.total_value, 0)
            self.assertEqual(res.selected_items, [])

        # Kapasitas lebih kecil dari seluruh biaya proyek
        for solver in (solve_brute_force, solve_greedy, solve_dynamic_programming):
            res = solver(items, 5)
            self.assertEqual(res.total_value, 0)
            self.assertEqual(res.total_cost, 0)

        # Kapasitas mencukupi seluruh proyek
        total_all_cost = sum(x.cost_million_rp for x in items)
        total_all_val = sum(x.beneficiaries_kk for x in items)
        for solver in (solve_brute_force, solve_greedy, solve_dynamic_programming):
            res = solver(items, total_all_cost + 50)
            self.assertEqual(res.total_value, total_all_val)
            self.assertEqual(res.total_cost, total_all_cost)

    def test_randomized_differential_fuzzing_200_cases(self) -> None:
        """
        Uji diferensial acak pada 200 skenario acak:
        - Brute Force dan Program Dinamis WAJIB menghasilkan nilai optimal dan biaya tie-break yang identik 100%.
        - Greedy tidak boleh melebihi nilai optimal global.
        - Seluruh invarian 0/1 Knapsack harus terpenuhi tanpa terkecuali.
        """
        rng = random.Random(20261128)
        for case_idx in range(200):
            n = rng.randint(1, 13)
            items = [
                ProjectItem(
                    code=f"T{i:02d}",
                    name=f"Item {i}",
                    sub_field="Test",
                    cost_million_rp=rng.randint(1, 40),
                    beneficiaries_kk=rng.randint(1, 150),
                )
                for i in range(1, n + 1)
            ]
            capacity = rng.randint(0, sum(x.cost_million_rp for x in items))

            bf = solve_brute_force(items, capacity)
            gr = solve_greedy(items, capacity)
            dp = solve_dynamic_programming(items, capacity)

            for res in (bf, gr, dp):
                ok, msg = validate_solution_invariants(res, items, capacity)
                self.assertTrue(ok, f"Kasus #{case_idx} gagal invarian ({res.algorithm}): {msg}")

            self.assertEqual(
                bf.total_value,
                dp.total_value,
                f"Kasus #{case_idx}: BF ({bf.total_value}) != DP ({dp.total_value})",
            )
            self.assertEqual(
                bf.total_cost,
                dp.total_cost,
                f"Kasus #{case_idx}: Tie-break biaya BF ({bf.total_cost}) != DP ({dp.total_cost})",
            )
            self.assertLessEqual(gr.total_value, dp.total_value)
            self.assertEqual(bf.operations_count, 2 ** n)
            if n > 0 and capacity > 0:
                self.assertEqual(dp.operations_count, n * (capacity + 1))

    def test_rkpdes_dataset_consistency_and_granularity(self) -> None:
        """
        Memastikan dataset 22 proyek DU-RKPDes menghasilkan solusi eksak yang identik
        antara Brute Force (n=18) dan Program Dinamis, serta konsisten lintas resolusi satuan W.
        """
        items_18 = get_rkpdes_dataset(18)
        for cap in (200, 300, 400, 500, 650):
            bf = solve_brute_force(items_18, cap)
            dp1 = solve_dynamic_programming(items_18, cap, unit_scale=1)
            dp2 = solve_dynamic_programming(items_18, cap, unit_scale=2)
            gr = solve_greedy(items_18, cap)

            for res in (bf, dp1, dp2, gr):
                ok, msg = validate_solution_invariants(res, items_18, cap)
                self.assertTrue(ok, msg)

            self.assertEqual(bf.total_value, dp1.total_value)
            self.assertEqual(dp1.total_value, dp2.total_value)
            self.assertEqual(bf.total_cost, dp1.total_cost)

        items_22 = get_rkpdes_dataset(22)
        dp_base = solve_dynamic_programming(items_22, 500, unit_scale=1)
        for unit_rb in (2000, 1000, 500, 100, 25, 10):
            dp_res = solve_dp_custom_resolution(items_22, 500, unit_rb)
            self.assertEqual(dp_res.total_value, dp_base.total_value)
            self.assertEqual(dp_res.total_cost, dp_base.total_cost)


if __name__ == "__main__":
    unittest.main(verbosity=2)
