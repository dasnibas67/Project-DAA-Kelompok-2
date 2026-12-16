"""
Skrip Utama Eksperimen, Benchmark, dan Visualisasi Grafik Publikasi (300 DPI)
Judul: Analisis Perbandingan Algoritma Brute Force, Greedy, dan Program Dinamis
       dalam Optimasi Alokasi Anggaran Proyek Pembangunan Desa Berbasis 0/1 Knapsack Problem

Cara menjalankan:
    python run_experiments.py

Output otomatis:
    - data/du_rkpdes_22_proyek.csv
    - results/exp1_accuracy_comparison.csv
    - results/exp2_counter_example_detail.json
    - results/exp3_scalability_small_n.csv
    - results/exp3b_scalability_large_n.csv
    - results/exp4_dp_pseudopolynomial_w.csv
    - results/summary_report.json
    - figures/fig1_optimality_comparison.png
    - figures/fig2_execution_time_scalability.png
    - figures/fig3_memory_and_large_n.png
    - figures/fig4_dp_pseudopolynomial_w.png
"""

from __future__ import annotations

import csv
import gc
import json
import statistics
import time
import tracemalloc
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from algorithms import (
    KnapsackResult,
    benchmark_solver,
    solve_brute_force,
    solve_dp_custom_resolution,
    solve_dynamic_programming,
    solve_greedy,
    validate_solution_invariants,
)
from dataset_rkpdes import (
    export_dataset_to_csv,
    generate_synthetic_rkpdes,
    get_rkpdes_dataset,
)


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
FIGURES_DIR = BASE_DIR / "figures"

# Gaya visual grafik standar jurnal ilmiah (bersih, kontras tinggi, ramah cetak hitam-putih & warna)
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "legend.fontsize": 9,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
})

COLORS = {
    "Brute Force": "#D55E00",       # Vermilion (Okabe-Ito colorblind-safe)
    "Greedy": "#009E73",            # Bluish Green
    "Program Dinamis": "#0072B2",   # Blue
}


# ============================================================================
# EKSPERIMEN 1: UJI KETEPATAN OPTIMALITAS PADA 6 SKENARIO PAGU DANA DESA (n=20)
# ============================================================================
def run_experiment_1_accuracy() -> List[Dict]:
    print("\n[Eksperimen 1] Menguji ketepatan optimalitas pada 20 usulan proyek DU-RKPDes...")
    items = get_rkpdes_dataset(20)  # 2^20 = 1.048.576 kombinasi (sangat ideal dibandingkan semua algoritma)
    budgets = [240, 350, 450, 550, 650, 800]  # Juta Rupiah

    rows: List[Dict] = []
    for cap in budgets:
        bf = benchmark_solver(solve_brute_force, items, cap, repeats=1)
        gr = benchmark_solver(solve_greedy, items, cap, repeats=15)
        dp = benchmark_solver(solve_dynamic_programming, items, cap, repeats=15)

        for res in (bf, gr, dp):
            ok, msg = validate_solution_invariants(res, items, cap)
            if not ok:
                raise RuntimeError(f"Validasi gagal pada Pagu {cap}: {msg}")

        if bf.total_value != dp.total_value:
            raise RuntimeError(f"Ketidakkonsistenan eksak BF vs DP pada Pagu {cap}!")

        opt_val = dp.total_value
        greedy_gap_kk = opt_val - gr.total_value
        greedy_gap_pct = (greedy_gap_kk / opt_val * 100.0) if opt_val > 0 else 0.0
        greedy_accuracy_pct = 100.0 - greedy_gap_pct

        print(
            f"  Pagu Rp{cap} Jt -> Optimal (BF & DP): {opt_val} KK (Terpakai Rp{dp.total_cost} Jt, Sisa Rp{dp.remaining_budget} Jt) | "
            f"Greedy: {gr.total_value} KK (Terpakai Rp{gr.total_cost} Jt, Sisa Rp{gr.remaining_budget} Jt, "
            f"Selisih: -{greedy_gap_kk} KK / Akurasi {greedy_accuracy_pct:.2f}%)"
        )

        for res in (bf, gr, dp):
            gap_kk = opt_val - res.total_value
            acc_pct = (res.total_value / opt_val * 100.0) if opt_val > 0 else 100.0
            rows.append({
                "Pagu_Juta_Rp": cap,
                "Algoritma": res.algorithm,
                "Total_Penerima_Manfaat_KK": res.total_value,
                "Biaya_Terpakai_Juta_Rp": res.total_cost,
                "Sisa_Anggaran_Juta_Rp": res.remaining_budget,
                "Selisih_Optimal_KK": gap_kk,
                "Tingkat_Optimalitas_Persen": round(acc_pct, 2),
                "Jumlah_Proyek_Terpilih": len(res.selected_items),
                "Kode_Proyek_Terpilih": ", ".join(res.selected_codes),
                "Waktu_Eksekusi_ms": round(res.execution_time_ms, 4),
                "Memori_Puncak_KB": round(res.peak_memory_kb, 2),
                "Jumlah_Operasi": res.operations_count,
            })

    out_csv = RESULTS_DIR / "exp1_accuracy_comparison.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


# ============================================================================
# EKSPERIMEN 2: BEDAH MENDALAM COUNTER-EXAMPLE KEGAGALAN OPTIMAL GREEDY
# ============================================================================
def run_experiment_2_counter_example(exp1_rows: List[Dict]) -> Dict:
    print("\n[Eksperimen 2] Menganalisis kasus gagal optimal (Counter-Example) algoritma Greedy...")
    items = get_rkpdes_dataset(20)

    # Pilih pagu dengan selisih KK terbesar pada Eksperimen 1 untuk bedah mendalam di makalah
    greedy_rows = [r for r in exp1_rows if r["Algoritma"] == "Greedy"]
    worst_row = max(greedy_rows, key=lambda r: r["Selisih_Optimal_KK"])
    target_cap = int(worst_row["Pagu_Juta_Rp"])

    sorted_by_ratio = sorted(
        items,
        key=lambda x: (x.ratio, x.beneficiaries_kk, -x.cost_million_rp),
        reverse=True,
    )
    trace_steps = []
    running_cost = 0
    running_val = 0
    for step_idx, item in enumerate(sorted_by_ratio, start=1):
        fits = (running_cost + item.cost_million_rp) <= target_cap
        if fits:
            running_cost += item.cost_million_rp
            running_val += item.beneficiaries_kk
            decision = "DIPILIH"
        else:
            decision = f"DITOLAK (Butuh Rp{item.cost_million_rp} Jt, Sisa hanya Rp{target_cap - running_cost} Jt)"
        trace_steps.append({
            "urutan_rasio": step_idx,
            "kode": item.code,
            "nama": item.name,
            "biaya_juta_rp": item.cost_million_rp,
            "manfaat_kk": item.beneficiaries_kk,
            "rasio": round(item.ratio, 4),
            "keputusan_greedy": decision,
            "akumulasi_biaya": running_cost,
            "sisa_anggaran": target_cap - running_cost,
            "akumulasi_manfaat_kk": running_val,
        })

    gr = solve_greedy(items, target_cap)
    dp = solve_dynamic_programming(items, target_cap)

    only_in_greedy = [c for c in gr.selected_codes if c not in dp.selected_codes]
    only_in_dp = [c for c in dp.selected_codes if c not in gr.selected_codes]

    detail = {
        "pagu_studi_kasus_juta_rp": target_cap,
        "greedy": {
            "total_manfaat_kk": gr.total_value,
            "biaya_terpakai_juta_rp": gr.total_cost,
            "sisa_anggaran_juta_rp": gr.remaining_budget,
            "proyek_terpilih": [
                {
                    "kode": x.code,
                    "nama": x.name,
                    "biaya": x.cost_million_rp,
                    "manfaat_kk": x.beneficiaries_kk,
                    "rasio": round(x.ratio, 2),
                }
                for x in gr.selected_items
            ],
        },
        "program_dinamis_optimal": {
            "total_manfaat_kk": dp.total_value,
            "biaya_terpakai_juta_rp": dp.total_cost,
            "sisa_anggaran_juta_rp": dp.remaining_budget,
            "proyek_terpilih": [
                {
                    "kode": x.code,
                    "nama": x.name,
                    "biaya": x.cost_million_rp,
                    "manfaat_kk": x.beneficiaries_kk,
                    "rasio": round(x.ratio, 2),
                }
                for x in dp.selected_items
            ],
        },
        "selisih_manfaat_kk": dp.total_value - gr.total_value,
        "selisih_persen": round((dp.total_value - gr.total_value) / dp.total_value * 100.0, 2),
        "kode_hanya_di_greedy": only_in_greedy,
        "kode_hanya_di_dp": only_in_dp,
        "jejak_langkah_greedy": trace_steps,
    }

    print(
        f"  Studi Kasus Counter-Example terbaik pada Pagu Rp{target_cap} Juta:\n"
        f"    Greedy         : {gr.total_value} KK | Biaya Rp{gr.total_cost} Jt (Sisa mengendap Rp{gr.remaining_budget} Jt) | Kode: {gr.selected_codes}\n"
        f"    Program Dinamis: {dp.total_value} KK | Biaya Rp{dp.total_cost} Jt (Sisa Rp{dp.remaining_budget} Jt) | Kode: {dp.selected_codes}\n"
        f"    Kehilangan Manfaat akibat jebakan lokal Greedy: {dp.total_value - gr.total_value} KK ({detail['selisih_persen']}%)"
    )

    with (RESULTS_DIR / "exp2_counter_example_detail.json").open("w", encoding="utf-8") as f:
        json.dump(detail, f, indent=2, ensure_ascii=False)

    return detail


# ============================================================================
# EKSPERIMEN 3: UJI SKALABILITAS TERHADAP JUMLAH USULAN PROYEK (n)
# ============================================================================
def run_experiment_3_scalability() -> tuple[List[Dict], List[Dict]]:
    print("\n[Eksperimen 3A] Menguji skalabilitas 3 algoritma pada n = 5..22 (Pagu Rp500 Juta)...")
    n_values_small = [5, 8, 10, 12, 14, 16, 18, 20, 22]
    fixed_cap = 500

    rows_small: List[Dict] = []
    for n in n_values_small:
        subset = get_rkpdes_dataset(n)
        bf_repeats = 5 if n <= 16 else (3 if n <= 18 else 1)
        bf = benchmark_solver(solve_brute_force, subset, fixed_cap, repeats=bf_repeats)
        gr = benchmark_solver(solve_greedy, subset, fixed_cap, repeats=25)
        dp = benchmark_solver(solve_dynamic_programming, subset, fixed_cap, repeats=15)

        if bf.total_value != dp.total_value:
            raise RuntimeError(f"BF != DP pada n={n}")

        print(
            f"  n={n:2d} (2^n={2**n:>9,}) -> "
            f"BF: {bf.execution_time_ms:9.4f} ms | "
            f"Greedy: {gr.execution_time_ms:7.4f} ms | "
            f"DP: {dp.execution_time_ms:7.4f} ms"
        )

        for res in (bf, gr, dp):
            rows_small.append({
                "n": n,
                "Pagu_Juta_Rp": fixed_cap,
                "Algoritma": res.algorithm,
                "Waktu_Eksekusi_ms": round(res.execution_time_ms, 5),
                "Memori_Puncak_KB": round(res.peak_memory_kb, 3),
                "Jumlah_Operasi": res.operations_count,
                "Total_Manfaat_KK": res.total_value,
            })

    with (RESULTS_DIR / "exp3_scalability_small_n.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows_small[0].keys()))
        writer.writeheader()
        writer.writerows(rows_small)

    print("\n[Eksperimen 3B] Menguji skalabilitas skala besar Greedy vs Program Dinamis pada n = 25..500...")
    n_values_large = [25, 50, 100, 200, 350, 500]
    rows_large: List[Dict] = []
    for n in n_values_large:
        synth_items = generate_synthetic_rkpdes(n, seed=42)
        # Kapasitas proporsional ~30% dari total seluruh biaya usulan (realistis RKPDes)
        scaled_budget = int(round(sum(x.cost_million_rp for x in synth_items) * 0.30))
        gr = benchmark_solver(solve_greedy, synth_items, scaled_budget, repeats=15)
        dp = benchmark_solver(solve_dynamic_programming, synth_items, scaled_budget, repeats=5)

        gap_pct = (dp.total_value - gr.total_value) / dp.total_value * 100.0
        print(
            f"  n={n:3d}, Pagu=Rp{scaled_budget:5d} Jt -> "
            f"Greedy: {gr.execution_time_ms:7.4f} ms ({gr.peak_memory_kb:6.1f} KB, Gap -{gap_pct:.2f}%) | "
            f"DP: {dp.execution_time_ms:8.4f} ms ({dp.peak_memory_kb:9.1f} KB)"
        )

        for res in (gr, dp):
            rows_large.append({
                "n": n,
                "Pagu_Juta_Rp": scaled_budget,
                "Algoritma": res.algorithm,
                "Waktu_Eksekusi_ms": round(res.execution_time_ms, 5),
                "Memori_Puncak_KB": round(res.peak_memory_kb, 2),
                "Jumlah_Operasi": res.operations_count,
                "Total_Manfaat_KK": res.total_value,
            })

    with (RESULTS_DIR / "exp3b_scalability_large_n.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows_large[0].keys()))
        writer.writeheader()
        writer.writerows(rows_large)

    return rows_small, rows_large


# ============================================================================
# EKSPERIMEN 4: PEMBUKTIAN SIFAT PSEUDO-POLINOMIAL DP TERHADAP SKALA W
# ============================================================================
def run_experiment_4_pseudopolynomial() -> List[Dict]:
    print("\n[Eksperimen 4] Menguji dampak resolusi kapasitas W terhadap Program Dinamis (n=22, Pagu Rp500 Juta)...")
    items = get_rkpdes_dataset(22)
    cap_million = 500

    # Resolusi satuan anggaran dalam Ribu Rupiah: dari Rp2 Juta (W=250) hingga Rp10 Ribu (W=50.000)
    resolutions_thousand_rp = [
        (2000, "Rp 2 Juta"),
        (1000, "Rp 1 Juta"),
        (500, "Rp 500 Ribu"),
        (100, "Rp 100 Ribu"),
        (25, "Rp 25 Ribu"),
        (10, "Rp 10 Ribu"),
    ]

    rows: List[Dict] = []
    for unit_rb, label in resolutions_thousand_rp:
        w_columns = (cap_million * 1000) // unit_rb

        gc.collect()
        tracemalloc.start()
        dp_res = solve_dp_custom_resolution(items, cap_million, unit_rb)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        repeats = 10 if w_columns <= 5000 else 3
        timings = []
        for _ in range(repeats):
            gc.disable()
            t0 = time.perf_counter_ns()
            _ = solve_dp_custom_resolution(items, cap_million, unit_rb)
            t1 = time.perf_counter_ns()
            gc.enable()
            timings.append((t1 - t0) / 1_000_000.0)

        dp_time = statistics.median(timings)
        dp_mem_kb = peak_bytes / 1024.0

        gr_res = benchmark_solver(solve_greedy, items, cap_million, repeats=20)

        print(
            f"  Satuan {label:<12} (Kolom W = {w_columns:>6,}) -> "
            f"DP: {dp_time:8.3f} ms, Memori: {dp_mem_kb:9.1f} KB, Manfaat: {dp_res.total_value} KK | "
            f"Greedy: {gr_res.execution_time_ms:6.4f} ms"
        )

        rows.append({
            "Satuan_Anggaran": label,
            "Unit_Ribu_Rp": unit_rb,
            "Jumlah_Kolom_Tabel_W": w_columns,
            "Jumlah_Sel_DP": dp_res.operations_count,
            "Waktu_DP_ms": round(dp_time, 4),
            "Memori_DP_KB": round(dp_mem_kb, 2),
            "Waktu_Greedy_ms": round(gr_res.execution_time_ms, 5),
            "Memori_Greedy_KB": round(gr_res.peak_memory_kb, 2),
            "Total_Manfaat_DP_KK": dp_res.total_value,
        })

    with (RESULTS_DIR / "exp4_dp_pseudopolynomial_w.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


# ============================================================================
# VISUALISASI GRAFIK STANDAR PUBLIKASI JURNAL (300 DPI)
# ============================================================================
def generate_all_figures(
    exp1_rows: List[Dict],
    exp3_small: List[Dict],
    exp3_large: List[Dict],
    exp4_rows: List[Dict],
) -> None:
    print("\n[Visualisasi] Menghasilkan 4 grafik publikasi (300 DPI) di folder figures/...")
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------------
    # FIGURE 1: Perbandingan Total Penerima Manfaat (KK) & Sisa Anggaran Mengendap
    # ------------------------------------------------------------------------
    budgets = sorted({r["Pagu_Juta_Rp"] for r in exp1_rows})
    x = np.arange(len(budgets))
    width = 0.25

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6))

    for idx, algo in enumerate(["Brute Force", "Greedy", "Program Dinamis"]):
        vals = [
            next(r["Total_Penerima_Manfaat_KK"] for r in exp1_rows if r["Pagu_Juta_Rp"] == b and r["Algoritma"] == algo)
            for b in budgets
        ]
        bars = ax1.bar(
            x + (idx - 1) * width,
            vals,
            width,
            label=algo,
            color=COLORS[algo],
            edgecolor="black",
            linewidth=0.5,
        )
        for bar in bars:
            h = bar.get_height()
            ax1.annotate(
                f"{int(h)}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
                rotation=90,
            )

    ax1.set_title("(a) Total Penerima Manfaat Teroptimasi (KK)")
    ax1.set_xlabel("Pagu Anggaran Dana Desa (Juta Rupiah)")
    ax1.set_ylabel("Total Penerima Manfaat (KK)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"Rp{b}" for b in budgets])
    ax1.set_ylim(0, max(r["Total_Penerima_Manfaat_KK"] for r in exp1_rows) * 1.24)
    ax1.legend(loc="upper left", frameon=True)

    for idx, algo in enumerate(["Greedy", "Program Dinamis"]):
        rem = [
            next(r["Sisa_Anggaran_Juta_Rp"] for r in exp1_rows if r["Pagu_Juta_Rp"] == b and r["Algoritma"] == algo)
            for b in budgets
        ]
        bars2 = ax2.bar(
            x + (idx - 0.5) * 0.34,
            rem,
            0.34,
            label=f"{algo}" if algo == "Greedy" else "Program Dinamis / Brute Force",
            color=COLORS[algo],
            edgecolor="black",
            linewidth=0.5,
        )
        for bar in bars2:
            h = bar.get_height()
            ax2.annotate(
                f"Rp{int(h)}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax2.set_title("(b) Sisa Pagu Anggaran Tidak Terpakai (Juta Rp)")
    ax2.set_xlabel("Pagu Anggaran Dana Desa (Juta Rupiah)")
    ax2.set_ylabel("Sisa Anggaran Mengendap (Juta Rp)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"Rp{b}" for b in budgets])
    ax2.set_ylim(0, max(max(r["Sisa_Anggaran_Juta_Rp"] for r in exp1_rows) * 1.25, 20))
    ax2.legend(loc="upper right", frameon=True)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig1_optimality_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------------
    # FIGURE 2: Skalabilitas Waktu Eksekusi pada n = 5..22 (Skala Linear & Logaritmik)
    # ------------------------------------------------------------------------
    n_vals = sorted({r["n"] for r in exp3_small})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))

    markers = {"Brute Force": "o", "Greedy": "s", "Program Dinamis": "^"}
    linestyles = {"Brute Force": "-", "Greedy": "--", "Program Dinamis": "-."}

    for algo in ["Brute Force", "Greedy", "Program Dinamis"]:
        times = [
            next(r["Waktu_Eksekusi_ms"] for r in exp3_small if r["n"] == n and r["Algoritma"] == algo)
            for n in n_vals
        ]
        ax1.plot(
            n_vals, times,
            marker=markers[algo], linestyle=linestyles[algo],
            color=COLORS[algo], linewidth=2.0, markersize=5.5, label=algo
        )
        ax2.plot(
            n_vals, times,
            marker=markers[algo], linestyle=linestyles[algo],
            color=COLORS[algo], linewidth=2.0, markersize=5.5, label=algo
        )

    ax1.set_title("(a) Waktu Eksekusi Skala Linear (ms)")
    ax1.set_xlabel("Jumlah Usulan Proyek Pembangunan (n)")
    ax1.set_ylabel("Waktu Eksekusi (ms)")
    ax1.set_xticks(n_vals)
    ax1.legend(loc="upper left", frameon=True)

    ax2.set_yscale("log")
    ax2.set_title("(b) Waktu Eksekusi Skala Logaritmik (log10 ms)")
    ax2.set_xlabel("Jumlah Usulan Proyek Pembangunan (n)")
    ax2.set_ylabel("Waktu Eksekusi (ms - skala log)")
    ax2.set_xticks(n_vals)
    ax2.legend(loc="upper left", frameon=True)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig2_execution_time_scalability.png", bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------------
    # FIGURE 3: Skalabilitas Skala Besar (n = 25..500) Greedy vs Program Dinamis (Waktu & Memori)
    # ------------------------------------------------------------------------
    n_large = sorted({r["n"] for r in exp3_large})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))

    for algo in ["Greedy", "Program Dinamis"]:
        t_large = [
            next(r["Waktu_Eksekusi_ms"] for r in exp3_large if r["n"] == n and r["Algoritma"] == algo)
            for n in n_large
        ]
        m_large = [
            next(r["Memori_Puncak_KB"] for r in exp3_large if r["n"] == n and r["Algoritma"] == algo) / 1024.0
            for n in n_large
        ]
        ax1.plot(
            n_large, t_large,
            marker=markers[algo], linestyle=linestyles[algo],
            color=COLORS[algo], linewidth=2.0, markersize=6, label=algo
        )
        ax2.plot(
            n_large, m_large,
            marker=markers[algo], linestyle=linestyles[algo],
            color=COLORS[algo], linewidth=2.0, markersize=6, label=algo
        )

    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_title("(a) Waktu Eksekusi pada Skala Besar n = 25..500 (log-log)")
    ax1.set_xlabel("Jumlah Usulan Proyek (n - skala log)")
    ax1.set_ylabel("Waktu Eksekusi (ms - skala log)")
    ax1.set_xticks(n_large)
    ax1.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax1.legend(loc="upper left", frameon=True)

    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_title("(b) Alokasi Memori Puncak pada n = 25..500 (log-log)")
    ax2.set_xlabel("Jumlah Usulan Proyek (n - skala log)")
    ax2.set_ylabel("Memori Puncak (MB - skala log)")
    ax2.set_xticks(n_large)
    ax2.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax2.legend(loc="upper left", frameon=True)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig3_memory_and_large_n.png", bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------------
    # FIGURE 4: Sifat Pseudo-Polinomial Program Dinamis terhadap Resolusi Kapasitas W
    # ------------------------------------------------------------------------
    w_cols = [r["Jumlah_Kolom_Tabel_W"] for r in exp4_rows]
    dp_t = [r["Waktu_DP_ms"] for r in exp4_rows]
    gr_t = [r["Waktu_Greedy_ms"] for r in exp4_rows]
    dp_m = [r["Memori_DP_KB"] / 1024.0 for r in exp4_rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4))

    ax1.plot(w_cols, dp_t, marker="^", color=COLORS["Program Dinamis"], linewidth=2.0, label="Program Dinamis O(n·W)")
    ax1.plot(w_cols, gr_t, marker="s", linestyle="--", color=COLORS["Greedy"], linewidth=2.0, label="Greedy O(n log n)")
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_title("(a) Sensitivitas Waktu terhadap Jumlah Kolom Kapasitas (W)")
    ax1.set_xlabel("Ukuran Kolom Tabel Kapasitas W (skala log)")
    ax1.set_ylabel("Waktu Eksekusi (ms - skala log)")
    ax1.legend(loc="upper left", frameon=True)

    ax2.plot(w_cols, dp_m, marker="^", color=COLORS["Program Dinamis"], linewidth=2.0, label="Memori Tabel DP 2D")
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_title("(b) Pertumbuhan Memori Tabel DP terhadap W")
    ax2.set_xlabel("Ukuran Kolom Tabel Kapasitas W (skala log)")
    ax2.set_ylabel("Memori Puncak (MB - skala log)")
    ax2.legend(loc="upper left", frameon=True)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig4_dp_pseudopolynomial_w.png", bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------------
    # FIGURE 0: Diagram Alur Penelitian & Pemodelan 0/1 Knapsack
    # ------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 3.6))
    ax.axis("off")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)

    box_style = dict(boxstyle="round,pad=0.6", facecolor="#F4F7FB", edgecolor="#1B365D", linewidth=1.5)
    algo_styles = [
        ("1. Brute Force\nEksplorasi Penuh $2^n$\nWaktu: $O(2^n)$ | Ruang: $O(n)$", "#FDE8DC", "#D55E00", 31),
        ("2. Greedy (by Ratio)\nUrutkan Rasio $v_i / w_i$\nWaktu: $O(n \\log n)$ | Ruang: $O(n)$", "#E1F5EE", "#009E73", 19),
        ("3. Program Dinamis 2D\nTabel Rekurens $dp[i][w]$\nWaktu: $O(n \\cdot W)$ | Ruang: $O(n \\cdot W)$", "#E3F0FA", "#0072B2", 7),
    ]

    ax.text(
        11, 20,
        "Input Data DU-RKPDes\n22 Usulan Proyek Desa\nBiaya RAB ($w_i$) & KK ($v_i$)\nTotal: Rp2.046 Jt",
        ha="center", va="center", fontsize=9.2, fontweight="bold", bbox=box_style,
    )
    ax.text(
        34, 20,
        "Pemodelan Matematis\n0/1 Knapsack Problem\nMaks $\\sum v_i \\cdot x_i$\ns.t. $\\sum w_i \\cdot x_i \\leq W$",
        ha="center", va="center", fontsize=9.2, fontweight="bold", bbox=box_style,
    )

    for txt, fc, ec, y_pos in algo_styles:
        ax.text(
            62, y_pos, txt,
            ha="center", va="center", fontsize=8.6, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.45", facecolor=fc, edgecolor=ec, linewidth=1.5),
        )

    ax.text(
        89, 20,
        "Evaluasi & Analisis\n1. Optimalitas & Sisa Pagu\n2. Bedah Counter-Example\n3. Skalabilitas $n = 5..500$\n4. Sensitivitas Kolom $W$",
        ha="center", va="center", fontsize=8.8, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#FFF8E7", edgecolor="#B27D00", linewidth=1.5),
    )

    arrow_kw = dict(arrowstyle="-|>,head_width=0.35,head_length=0.6", lw=1.6, color="#334155")
    ax.annotate("", xy=(23.5, 20), xytext=(20.4, 20), arrowprops=arrow_kw)
    for _, _, _, y_pos in algo_styles:
        ax.annotate("", xy=(48.5, y_pos), xytext=(44.4, 20), arrowprops=arrow_kw)
        ax.annotate("", xy=(78.2, 20), xytext=(75.5, y_pos), arrowprops=arrow_kw)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig0_research_flowchart.png", bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------------
    # FIGURE 5: Visualisasi Bedah Counter-Example Pagu Rp650 Juta
    # ------------------------------------------------------------------------
    items_20 = get_rkpdes_dataset(20)
    gr_650 = solve_greedy(items_20, 650)
    dp_650 = solve_dynamic_programming(items_20, 650)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), gridspec_kw={"width_ratios": [1.38, 1.0]})

    categories = ["Greedy\n(Total: 1.526 KK)", "Program Dinamis / BF\n(Optimal: 1.620 KK)"]
    shared_cost = 332
    gr_excl_cost = 272
    dp_excl_cost = 316
    gr_idle = gr_650.remaining_budget
    dp_idle = dp_650.remaining_budget

    y_pos = np.arange(2)
    ax1.barh(y_pos, [shared_cost, shared_cost], height=0.44, color="#64748B", edgecolor="black", label="6 Proyek Sama (Rp332 Jt | 920 KK)")
    ax1.barh(y_pos, [gr_excl_cost, dp_excl_cost], left=[shared_cost, shared_cost], height=0.44, color=["#009E73", "#0072B2"], edgecolor="black", label="Pilihan Berbeda (Greedy: P20+P18 vs DP: P06+P07)")
    ax1.barh(y_pos, [gr_idle, dp_idle], left=[shared_cost + gr_excl_cost, shared_cost + dp_excl_cost], height=0.44, color="#FCA5A5", edgecolor="#991B1B", hatch="//", label="Sisa Pagu Mengendap (Idle Budget)")

    ax1.axvline(650, color="black", linestyle="--", linewidth=1.2)
    ax1.text(166, 0, "Rp332 Jt\n(920 KK)", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax1.text(166, 1, "Rp332 Jt\n(920 KK)", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
    ax1.text(332 + 136, 0, "P20 + P18\nRp272 Jt (606 KK)", ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
    ax1.text(332 + 158, 1, "P06 + P07\nRp316 Jt (700 KK)", ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
    ax1.annotate(
        "Mengendap\nRp46 Jt",
        xy=(627, 0.22), xytext=(627, 0.56),
        arrowprops=dict(arrowstyle="->", color="#991B1B", lw=1.3),
        ha="center", va="center", color="#991B1B", fontsize=8.0, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#FEF2F2", edgecolor="#991B1B"),
    )
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(categories, fontweight="bold")
    ax1.set_xlim(0, 705)
    ax1.set_ylim(-0.45, 1.45)
    ax1.set_xlabel("Alokasi Pagu Anggaran Dana Desa (Batas Maksimum Rp650 Juta)")
    ax1.set_title("(a) Bedah Komposisi Anggaran pada Pagu Rp650 Juta")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, -0.34), ncol=2, frameon=True, fontsize=8)

    metrics_x = np.arange(2)
    vals_kk = [gr_650.total_value, dp_650.total_value]
    bars_kk = ax2.bar(metrics_x, vals_kk, width=0.44, color=[COLORS["Greedy"], COLORS["Program Dinamis"]], edgecolor="black")
    for b in bars_kk:
        h = b.get_height()
        ax2.annotate(f"{int(h):,} KK", xy=(b.get_x() + b.get_width() / 2, h), xytext=(0, 5), textcoords="offset points", ha="center", fontweight="bold", fontsize=9.5)

    ax2.annotate(
        "Keunggulan +94 KK (+5,80%)\ndengan menukar P20+P18 -> P06+P07",
        xy=(1.0, 1735), xytext=(0.45, 1940),
        arrowprops=dict(arrowstyle="->", color="#0072B2", lw=1.5),
        ha="center", fontsize=8.4, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#EFF6FF", edgecolor="#0072B2"),
    )
    ax2.set_xticks(metrics_x)
    ax2.set_xticklabels(["Greedy\n(Terjebak Lokal)", "Program Dinamis\n(Optimum Global)"])
    ax2.set_ylim(0, 2180)
    ax2.set_ylabel("Total Penerima Manfaat (KK)")
    ax2.set_title("(b) Dampak Pertukaran Global terhadap KK Terlayani")

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig5_counter_example_rp650jt.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print("EKSPERIMEN OPTIMASI ALOKASI ANGGARAN PEMBANGUNAN DESA (0/1 KNAPSACK PROBLEM)")
    print("Algoritma: Brute Force vs Greedy vs Program Dinamis")
    print("=" * 78)

    export_dataset_to_csv(DATA_DIR / "du_rkpdes_22_proyek.csv")
    print(f"[Dataset] 22 usulan proyek DU-RKPDes diekspor ke: {DATA_DIR / 'du_rkpdes_22_proyek.csv'}")

    exp1_rows = run_experiment_1_accuracy()
    exp2_detail = run_experiment_2_counter_example(exp1_rows)
    exp3_small, exp3_large = run_experiment_3_scalability()
    exp4_rows = run_experiment_4_pseudopolynomial()

    generate_all_figures(exp1_rows, exp3_small, exp3_large, exp4_rows)

    summary = {
        "dataset_total_projects": 22,
        "dataset_total_proposed_cost_million_rp": sum(x.cost_million_rp for x in get_rkpdes_dataset()),
        "dataset_total_beneficiaries_kk": sum(x.beneficiaries_kk for x in get_rkpdes_dataset()),
        "experiment_1_budgets_tested": [240, 350, 450, 550, 650, 800],
        "counter_example_highlight": {
            "budget_million_rp": exp2_detail["pagu_studi_kasus_juta_rp"],
            "greedy_kk": exp2_detail["greedy"]["total_manfaat_kk"],
            "dp_optimal_kk": exp2_detail["program_dinamis_optimal"]["total_manfaat_kk"],
            "lost_kk": exp2_detail["selisih_manfaat_kk"],
            "lost_pct": exp2_detail["selisih_persen"],
        },
    }
    with (RESULTS_DIR / "summary_report.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    export_markdown_comparison_report(exp1_rows, exp2_detail, exp3_small, exp3_large, exp4_rows)

    print("\n" + "=" * 78)
    print("SELURUH EKSPERIMEN, VALIDASI INVARIAN, DAN PEMBUATAN GRAFIK SELESAI!")
    print("=" * 78)


def export_markdown_comparison_report(
    exp1_rows: List[Dict],
    exp2_detail: Dict,
    exp3_small: List[Dict],
    exp3_large: List[Dict],
    exp4_rows: List[Dict],
) -> None:
    """Menyusun laporan tabel perbandingan lengkap dalam format Markdown siap salin."""
    lines: List[str] = [
        "# Laporan Lengkap Hasil Perbandingan & Data Eksperimen (Otomatis dari Python)",
        "",
        "## 1. Perbandingan Teoretis Ketiga Algoritma",
        "",
        "| Aspek Pembanding | Brute Force | Greedy (by Ratio) | Program Dinamis 2D |",
        "| :--- | :---: | :---: | :---: |",
        "| Paradigma | Exhaustive Search | Heuristik Lokal (v_i / w_i) | Tabulasi Bottom-Up Bellman |",
        "| Kompleksitas Waktu | O(2^n) | O(n log n) | O(n · W) (Pseudo-Polinomial) |",
        "| Kompleksitas Ruang | O(n) | O(n) | O(n · W) |",
        "| Jaminan Solusi Optimal | 100% Optimal Global | Tidak Dijamin (Sub-optimal) | 100% Optimal Global |",
        "",
        "## 2. Tabel Hasil Eksperimen 1: Uji Ketepatan pada 6 Skenario Pagu Dana Desa (n = 20)",
        "",
        "| Pagu (Juta Rp) | Algoritma | Manfaat (KK) | Terpakai (Jt) | Sisa Pagu (Jt) | Optimalitas | Waktu (ms) | Proyek Terpilih |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in exp1_rows:
        lines.append(
            f"| Rp{r['Pagu_Juta_Rp']} | {r['Algoritma']} | {r['Total_Penerima_Manfaat_KK']} | "
            f"Rp{r['Biaya_Terpakai_Juta_Rp']} | Rp{r['Sisa_Anggaran_Juta_Rp']} | "
            f"{r['Tingkat_Optimalitas_Persen']:.2f}% | {r['Waktu_Eksekusi_ms']:.4f} | `{r['Kode_Proyek_Terpilih']}` |"
        )

    lines.extend([
        "",
        f"## 3. Bedah Counter-Example Utama (Pagu Rp{exp2_detail['pagu_studi_kasus_juta_rp']} Juta)",
        "",
        f"- **Greedy:** {exp2_detail['greedy']['total_manfaat_kk']} KK | Terpakai Rp{exp2_detail['greedy']['biaya_terpakai_juta_rp']} Jt | Sisa Mengendap **Rp{exp2_detail['greedy']['sisa_anggaran_juta_rp']} Jt**",
        f"- **Program Dinamis / Brute Force:** {exp2_detail['program_dinamis_optimal']['total_manfaat_kk']} KK | Terpakai Rp{exp2_detail['program_dinamis_optimal']['biaya_terpakai_juta_rp']} Jt | Sisa **Rp{exp2_detail['program_dinamis_optimal']['sisa_anggaran_juta_rp']} Jt**",
        f"- **Selisih Kehilangan Manfaat Greedy:** **-{exp2_detail['selisih_manfaat_kk']} KK (-{exp2_detail['selisih_persen']}%)**",
        f"- **Proyek yang hanya diambil Greedy:** `{', '.join(exp2_detail['kode_hanya_di_greedy'])}`",
        f"- **Proyek pengganti pada Program Dinamis:** `{', '.join(exp2_detail['kode_hanya_di_dp'])}`",
        "",
        "## 4. Tabel Eksperimen 3A: Skalabilitas n = 5..22 (Pagu Tetap Rp500 Juta)",
        "",
        "| n | Kombinasi 2^n | Waktu Brute Force (ms) | Waktu Greedy (ms) | Waktu Program Dinamis (ms) |",
        "| :---: | :---: | :---: | :---: | :---: |",
    ])
    for n_val in sorted({r["n"] for r in exp3_small}):
        bf_t = next(r["Waktu_Eksekusi_ms"] for r in exp3_small if r["n"] == n_val and r["Algoritma"] == "Brute Force")
        gr_t = next(r["Waktu_Eksekusi_ms"] for r in exp3_small if r["n"] == n_val and r["Algoritma"] == "Greedy")
        dp_t = next(r["Waktu_Eksekusi_ms"] for r in exp3_small if r["n"] == n_val and r["Algoritma"] == "Program Dinamis")
        lines.append(f"| {n_val} | {2**n_val:,} | {bf_t:.4f} | {gr_t:.4f} | {dp_t:.4f} |")

    lines.extend([
        "",
        "## 5. Tabel Eksperimen 3B: Skalabilitas Skala Besar n = 25..500 (Greedy vs Program Dinamis)",
        "",
        "| n | Pagu Proporsional | Waktu Greedy (ms) | Memori Greedy (KB) | Waktu DP (ms) | Memori DP (KB) |",
        "| :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for n_val in sorted({r["n"] for r in exp3_large}):
        gr_r = next(r for r in exp3_large if r["n"] == n_val and r["Algoritma"] == "Greedy")
        dp_r = next(r for r in exp3_large if r["n"] == n_val and r["Algoritma"] == "Program Dinamis")
        lines.append(
            f"| {n_val} | Rp{gr_r['Pagu_Juta_Rp']} Jt | {gr_r['Waktu_Eksekusi_ms']:.4f} | "
            f"{gr_r['Memori_Puncak_KB']:.2f} | {dp_r['Waktu_Eksekusi_ms']:.4f} | {dp_r['Memori_Puncak_KB']:.2f} |"
        )

    lines.extend([
        "",
        "## 6. Tabel Eksperimen 4: Sensitivitas Sifat Pseudo-Polinomial DP terhadap Resolusi W (n = 22, Pagu Rp500 Juta)",
        "",
        "| Satuan Anggaran | Kolom Tabel (W) | Jumlah Sel DP | Waktu DP (ms) | Memori DP (KB) | Waktu Greedy (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ])
    for r in exp4_rows:
        lines.append(
            f"| {r['Satuan_Anggaran']} | {r['Jumlah_Kolom_Tabel_W']:,} | {r['Jumlah_Sel_DP']:,} | "
            f"{r['Waktu_DP_ms']:.4f} | {r['Memori_DP_KB']:.2f} | {r['Waktu_Greedy_ms']:.4f} |"
        )

    out_md = RESULTS_DIR / "RINGKASAN_PERBANDINGAN_LENGKAP.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[Laporan] Ringkasan lengkap diekspor ke: {out_md}")


if __name__ == "__main__":
    main()
