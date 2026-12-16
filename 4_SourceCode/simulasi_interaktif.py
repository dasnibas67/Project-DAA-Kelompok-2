"""
Simulasi Interaktif & Demo Langsung (CLI) Optimasi Anggaran Pembangunan Desa
Untuk keperluan pengujian mandiri maupun live demo saat presentasi kelas.

Contoh penggunaan langsung dengan argumen:
    python simulasi_interaktif.py --pagu 650 --n 20

Atau jalankan tanpa argumen untuk mode input interaktif:
    python simulasi_interaktif.py
"""

from __future__ import annotations

import argparse

from algorithms import benchmark_solver, solve_brute_force, solve_dynamic_programming, solve_greedy
from dataset_rkpdes import get_rkpdes_dataset


def run_single_simulation(pagu_juta: int, n_proyek: int) -> None:
    items = get_rkpdes_dataset(n_proyek)
    total_usulan = sum(x.cost_million_rp for x in items)
    total_kk = sum(x.beneficiaries_kk for x in items)

    print("=" * 84)
    print(f"SIMULASI OPTIMASI ALOKASI ANGGARAN DESA (DU-RKPDes -> APBDes)")
    print(f"Jumlah Usulan Diuji : {n_proyek} Proyek (Total Biaya Usulan: Rp{total_usulan:,} Juta | {total_kk:,} KK)")
    print(f"Pagu Dana Desa (W)  : Rp{pagu_juta:,} Juta")
    print("=" * 84)

    results = []
    if n_proyek <= 22:
        bf = benchmark_solver(solve_brute_force, items, pagu_juta, repeats=1)
        results.append(bf)
    else:
        print("[Info] n > 22: Brute Force dilewati agar tidak memakan waktu eksponensial.")

    gr = benchmark_solver(solve_greedy, items, pagu_juta, repeats=10)
    dp = benchmark_solver(solve_dynamic_programming, items, pagu_juta, repeats=10)
    results.extend([gr, dp])

    opt_kk = dp.total_value
    print(
        f"{'Algoritma':<18} | {'Manfaat (KK)':>12} | {'Terpakai':>10} | {'Sisa Pagu':>10} | "
        f"{'Optimalitas':>11} | {'Waktu (ms)':>11} | {'Memori (KB)':>11}"
    )
    print("-" * 98)
    for r in results:
        acc = (r.total_value / opt_kk * 100.0) if opt_kk > 0 else 100.0
        print(
            f"{r.algorithm:<18} | {r.total_value:>9,} KK | Rp{r.total_cost:>5} Jt | Rp{r.remaining_budget:>5} Jt | "
            f"{acc:>10.2f}% | {r.execution_time_ms:>10.4f} | {r.peak_memory_kb:>10.2f}"
        )

    print("\n--- Rincian Proyek Terpilih: GREEDY ---")
    print(f"Kode ({len(gr.selected_items)} proyek): {', '.join(gr.selected_codes)}")
    for x in gr.selected_items:
        print(f"  - {x.code}: {x.name:<52} | Rp{x.cost_million_rp:>3} Jt | {x.beneficiaries_kk:>3} KK (rasio {x.ratio:.2f})")

    print("\n--- Rincian Proyek Terpilih: PROGRAM DINAMIS (SOLUSI OPTIMAL) ---")
    print(f"Kode ({len(dp.selected_items)} proyek): {', '.join(dp.selected_codes)}")
    for x in dp.selected_items:
        print(f"  - {x.code}: {x.name:<52} | Rp{x.cost_million_rp:>3} Jt | {x.beneficiaries_kk:>3} KK (rasio {x.ratio:.2f})")

    diff_kk = dp.total_value - gr.total_value
    print("\n--- Kesimpulan Analisis ---")
    if diff_kk == 0:
        print(f"Pada pagu Rp{pagu_juta} Juta, algoritma Greedy berhasil mencapai solusi OPTIMAL ({opt_kk} KK).")
    else:
        print(
            f"COUNTER-EXAMPLE DITEMUKAN! Greedy kehilangan {diff_kk} KK ({diff_kk / opt_kk * 100:.2f}%) "
            f"dan menyisakan dana mengendap Rp{gr.remaining_budget} Juta (vs Program Dinamis sisa Rp{dp.remaining_budget} Juta)."
        )
    print("=" * 84)


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulasi Interaktif 0/1 Knapsack Alokasi Anggaran Desa")
    parser.add_argument("--pagu", type=int, default=None, help="Batas pagu anggaran dalam Juta Rupiah (contoh: 650)")
    parser.add_argument("--n", type=int, default=20, help="Jumlah usulan proyek dari DU-RKPDes (1..22, default: 20)")
    args = parser.parse_args()

    if args.pagu is not None:
        run_single_simulation(args.pagu, args.n)
        return

    print("=== MODE INTERAKTIF SIMULASI ANGGARAN PEMBANGUNAN DESA ===")
    try:
        raw_p = input("Masukkan Pagu Dana Desa dalam Juta Rp [default 650]: ").strip()
        pagu = int(raw_p) if raw_p else 650
        raw_n = input("Masukkan jumlah usulan proyek n (1..22) [default 20]: ").strip()
        n_val = int(raw_n) if raw_n else 20
    except EOFError:
        pagu, n_val = 650, 20

    run_single_simulation(pagu, n_val)


if __name__ == "__main__":
    main()
