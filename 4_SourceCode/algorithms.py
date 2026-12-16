"""
Implementasi Tiga Algoritma untuk 0/1 Knapsack Problem pada
Optimasi Alokasi Anggaran Proyek Pembangunan Desa (DU-RKPDes -> APBDes):

1. Algoritma Brute Force         - Kompleksitas Waktu O(2^n), Ruang O(n)
2. Algoritma Greedy (by Ratio)   - Kompleksitas Waktu O(n log n), Ruang O(n)
3. Algoritma Program Dinamis     - Kompleksitas Waktu O(n * W), Ruang O(n * W)

Catatan Metodologi Pengukuran:
- Pengukuran waktu eksekusi (ms) dan pengukuran memori puncak (KB) dipisahkan secara
  ketat ke dalam dua pemanggilan berbeda. Hal ini mencegah overhead instrumentasi
  `tracemalloc` mendistorsi hasil waktu eksekusi.
"""

from __future__ import annotations

import gc
import statistics
import time
import tracemalloc
from dataclasses import dataclass
from typing import Callable, List, Sequence, Tuple

from dataset_rkpdes import ProjectItem


@dataclass
class KnapsackResult:
    algorithm: str
    capacity: int
    total_value: int
    total_cost: int
    remaining_budget: int
    selected_items: List[ProjectItem]
    operations_count: int
    execution_time_ms: float = 0.0
    peak_memory_kb: float = 0.0

    @property
    def selected_codes(self) -> List[str]:
        return [item.code for item in self.selected_items]


# ============================================================================
# 1. ALGORITMA BRUTE FORCE - O(2^n)
# ============================================================================
def solve_brute_force(items: Sequence[ProjectItem], capacity: int, unit_scale: int = 1) -> KnapsackResult:
    """
    Membangkitkan dan mengevaluasi seluruh 2^n himpunan bagian (kombinasi biner 0/1)
    tanpa pemangkasan (pruning) untuk menemukan nilai penerima manfaat maksimum.

    Aturan tie-breaking deterministik:
    Jika dua kombinasi menghasilkan total penerima manfaat (v) yang sama persis,
    dipilih kombinasi dengan total biaya (w) yang lebih hemat.
    """
    if capacity < 0:
        raise ValueError("Kapasitas anggaran tidak boleh negatif.")

    n = len(items)
    costs = [item.cost_million_rp for item in items]
    values = [item.beneficiaries_kk for item in items]

    best_value = 0
    best_cost = 0
    best_mask = 0
    subsets_evaluated = 0

    def explore(idx: int, current_cost: int, current_value: int, current_mask: int) -> None:
        nonlocal best_value, best_cost, best_mask, subsets_evaluated
        if idx == n:
            subsets_evaluated += 1
            if current_cost <= capacity:
                if (current_value > best_value) or (
                    current_value == best_value and current_cost < best_cost
                ):
                    best_value = current_value
                    best_cost = current_cost
                    best_mask = current_mask
            return

        # Cabang 0: proyek ke-idx tidak dipilih
        explore(idx + 1, current_cost, current_value, current_mask)
        # Cabang 1: proyek ke-idx dipilih (tetap dieksplorasi penuh sesuai definisi murni Brute Force 2^n)
        explore(
            idx + 1,
            current_cost + costs[idx],
            current_value + values[idx],
            current_mask | (1 << idx),
        )

    explore(0, 0, 0, 0)

    selected = [items[i] for i in range(n) if (best_mask >> i) & 1]
    selected.sort(key=lambda x: x.code)

    return KnapsackResult(
        algorithm="Brute Force",
        capacity=capacity,
        total_value=best_value,
        total_cost=best_cost,
        remaining_budget=capacity - best_cost,
        selected_items=selected,
        operations_count=subsets_evaluated,  # Tepat 2^n evaluasi daun kombinasi
    )


# ============================================================================
# 2. ALGORITMA GREEDY (BERDASARKAN RASIO MANFAAT/BIAYA) - O(n log n)
# ============================================================================
def solve_greedy(items: Sequence[ProjectItem], capacity: int, unit_scale: int = 1) -> KnapsackResult:
    """
    Mengurutkan usulan proyek secara menurun berdasarkan rasio v_i / w_i
    (tie-breaker: manfaat lebih besar, lalu biaya lebih kecil), kemudian memilih
    proyek secara berurutan selama sisa anggaran masih mencukupi.
    """
    if capacity < 0:
        raise ValueError("Kapasitas anggaran tidak boleh negatif.")

    n = len(items)
    if n == 0 or capacity == 0:
        return KnapsackResult(
            algorithm="Greedy",
            capacity=capacity,
            total_value=0,
            total_cost=0,
            remaining_budget=capacity,
            selected_items=[],
            operations_count=0,
        )

    # Pengurutan menurun berdasarkan rasio (KK / Juta Rp)
    sorted_items = sorted(
        items,
        key=lambda item: (item.ratio, item.beneficiaries_kk, -item.cost_million_rp),
        reverse=True,
    )

    total_cost = 0
    total_value = 0
    selected: List[ProjectItem] = []
    scan_ops = 0

    for item in sorted_items:
        scan_ops += 1
        if total_cost + item.cost_million_rp <= capacity:
            selected.append(item)
            total_cost += item.cost_million_rp
            total_value += item.beneficiaries_kk

    selected.sort(key=lambda x: x.code)
    # Estimasi operasi dasar: n*log2(n) perbandingan sort + n langkah iterasi seleksi
    import math
    sort_ops = int(round(n * math.log2(max(2, n))))
    total_ops = sort_ops + scan_ops

    return KnapsackResult(
        algorithm="Greedy",
        capacity=capacity,
        total_value=total_value,
        total_cost=total_cost,
        remaining_budget=capacity - total_cost,
        selected_items=selected,
        operations_count=total_ops,
    )


# ============================================================================
# 3. ALGORITMA PROGRAM DINAMIS (TABULASI BOTTOM-UP 2D) - O(n * W)
# ============================================================================
def solve_dynamic_programming(
    items: Sequence[ProjectItem],
    capacity: int,
    unit_scale: int = 1,
) -> KnapsackResult:
    """
    Menyelesaikan 0/1 Knapsack secara eksak menggunakan tabel Program Dinamis 2D
    dp[i][w] berukuran (n + 1) x (W_scaled + 1) diikuti proses backtracking tabel
    untuk merekonstruksi daftar proyek terpilih.

    Parameter `unit_scale` (default = 1 Juta Rp) memungkinkan analisis pengaruh
    granularitas satuan kapasitas terhadap kompleksitas pseudo-polinomial O(n * W).
    Untuk unit_scale < 1 (mis. Rp 100 Ribu), gunakan `solve_dp_with_submillion_granularity`.
    """
    if capacity < 0:
        raise ValueError("Kapasitas anggaran tidak boleh negatif.")
    if unit_scale <= 0:
        raise ValueError("unit_scale harus bilangan bulat positif.")

    n = len(items)
    if n == 0 or capacity == 0:
        return KnapsackResult(
            algorithm="Program Dinamis",
            capacity=capacity,
            total_value=0,
            total_cost=0,
            remaining_budget=capacity,
            selected_items=[],
            operations_count=0,
        )

    for item in items:
        if item.cost_million_rp % unit_scale != 0:
            raise ValueError(
                f"Biaya proyek {item.code} ({item.cost_million_rp}) tidak habis dibagi unit_scale={unit_scale}."
            )
    if capacity % unit_scale != 0:
        raise ValueError(f"Kapasitas ({capacity}) tidak habis dibagi unit_scale={unit_scale}.")

    scaled_cap = capacity // unit_scale
    scaled_costs = [item.cost_million_rp // unit_scale for item in items]
    values = [item.beneficiaries_kk for item in items]

    # Tabel dp[i][w]: nilai manfaat maksimum menggunakan subset dari i proyek pertama pada kapasitas w
    dp: List[List[int]] = [[0] * (scaled_cap + 1) for _ in range(n + 1)]
    states_computed = 0

    for i in range(1, n + 1):
        w_i = scaled_costs[i - 1]
        v_i = values[i - 1]
        prev_row = dp[i - 1]
        curr_row = dp[i]
        for w in range(scaled_cap + 1):
            states_computed += 1
            if w_i <= w:
                candidate = prev_row[w - w_i] + v_i
                curr_row[w] = candidate if candidate > prev_row[w] else prev_row[w]
            else:
                curr_row[w] = prev_row[w]

    max_value = dp[n][scaled_cap]

    # Pilih kapasitas efektif terkecil yang sudah mencapai max_value (tie-breaker hemat anggaran, konsisten dgn BF)
    effective_w = scaled_cap
    while effective_w > 0 and dp[n][effective_w - 1] == max_value:
        effective_w -= 1

    # Rekonstruksi himpunan proyek terpilih (backtracking pada tabel DP)
    selected: List[ProjectItem] = []
    w_cursor = effective_w
    for i in range(n, 0, -1):
        if dp[i][w_cursor] != dp[i - 1][w_cursor]:
            selected.append(items[i - 1])
            w_cursor -= scaled_costs[i - 1]

    selected.sort(key=lambda x: x.code)
    total_cost = sum(item.cost_million_rp for item in selected)

    return KnapsackResult(
        algorithm="Program Dinamis",
        capacity=capacity,
        total_value=max_value,
        total_cost=total_cost,
        remaining_budget=capacity - total_cost,
        selected_items=selected,
        operations_count=states_computed,
    )


def solve_dp_custom_resolution(
    items: Sequence[ProjectItem],
    capacity_million_rp: int,
    unit_thousand_rp: int,
) -> KnapsackResult:
    """
    Menjalankan Program Dinamis 2D dengan resolusi satuan anggaran dalam Ribu Rupiah
    (misal: 5000 = satuan Rp 5 Juta, 1000 = satuan Rp 1 Juta, 100 = satuan Rp 100 Ribu,
    25 = satuan Rp 25 Ribu, 10 = satuan Rp 10 Ribu).
    Digunakan pada Eksperimen 4 untuk membuktikan sifat pseudo-polinomial O(n * W).
    """
    total_capacity_thousand = capacity_million_rp * 1000
    if total_capacity_thousand % unit_thousand_rp != 0:
        raise ValueError("Kapasitas tidak habis dibagi unit resolusi.")

    scaled_cap = total_capacity_thousand // unit_thousand_rp
    scaled_costs = [(item.cost_million_rp * 1000) // unit_thousand_rp for item in items]
    values = [item.beneficiaries_kk for item in items]
    n = len(items)

    dp: List[List[int]] = [[0] * (scaled_cap + 1) for _ in range(n + 1)]
    states_computed = 0

    for i in range(1, n + 1):
        w_i = scaled_costs[i - 1]
        v_i = values[i - 1]
        prev_row = dp[i - 1]
        curr_row = dp[i]
        for w in range(scaled_cap + 1):
            states_computed += 1
            if w_i <= w:
                cand = prev_row[w - w_i] + v_i
                curr_row[w] = cand if cand > prev_row[w] else prev_row[w]
            else:
                curr_row[w] = prev_row[w]

    max_val = dp[n][scaled_cap]
    effective_w = scaled_cap
    while effective_w > 0 and dp[n][effective_w - 1] == max_val:
        effective_w -= 1

    selected: List[ProjectItem] = []
    w_cursor = effective_w
    for i in range(n, 0, -1):
        if dp[i][w_cursor] != dp[i - 1][w_cursor]:
            selected.append(items[i - 1])
            w_cursor -= scaled_costs[i - 1]

    selected.sort(key=lambda x: x.code)
    total_cost = sum(item.cost_million_rp for item in selected)

    return KnapsackResult(
        algorithm=f"Program Dinamis (Unit Rp{unit_thousand_rp:,} Rb)",
        capacity=capacity_million_rp,
        total_value=max_val,
        total_cost=total_cost,
        remaining_budget=capacity_million_rp - total_cost,
        selected_items=selected,
        operations_count=states_computed,
    )


# ============================================================================
# UTILITAS BENCHMARK TERISOLASI (WAKTU & MEMORI DIPISAH)
# ============================================================================
def benchmark_solver(
    solver_fn: Callable[..., KnapsackResult],
    items: Sequence[ProjectItem],
    capacity: int,
    repeats: int = 5,
    **kwargs,
) -> KnapsackResult:
    """
    Mengukur median waktu eksekusi (tanpa tracemalloc) dan puncak alokasi memori
    (dengan tracemalloc terpisah) agar kedua metrik akurat dan bebas interferensi.
    """
    # 1. Warm-up + Pengukuran Memori Puncak secara terisolasi
    gc.collect()
    tracemalloc.start()
    result = solver_fn(items, capacity, **kwargs)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # 2. Pengukuran Waktu Eksekusi murni (tracemalloc mati)
    timings_ms: List[float] = []
    for _ in range(max(1, repeats)):
        gc.disable()
        t0 = time.perf_counter_ns()
        _ = solver_fn(items, capacity, **kwargs)
        t1 = time.perf_counter_ns()
        gc.enable()
        timings_ms.append((t1 - t0) / 1_000_000.0)

    result.execution_time_ms = statistics.median(timings_ms)
    result.peak_memory_kb = peak_bytes / 1024.0
    return result


def validate_solution_invariants(
    result: KnapsackResult,
    items: Sequence[ProjectItem],
    capacity: int,
) -> Tuple[bool, str]:
    """Memeriksa seluruh invarian matematis solusi 0/1 Knapsack."""
    allowed_codes = {item.code for item in items}
    chosen_codes = [item.code for item in result.selected_items]

    if len(chosen_codes) != len(set(chosen_codes)):
        return False, "Pelanggaran sifat 0/1: terdapat duplikasi proyek terpilih."
    if not set(chosen_codes).issubset(allowed_codes):
        return False, "Terdapat proyek terpilih yang tidak berasal dari himpunan input."

    recomputed_cost = sum(item.cost_million_rp for item in result.selected_items)
    recomputed_val = sum(item.beneficiaries_kk for item in result.selected_items)

    if recomputed_cost != result.total_cost:
        return False, f"Total biaya tidak konsisten: {recomputed_cost} != {result.total_cost}"
    if recomputed_val != result.total_value:
        return False, f"Total manfaat tidak konsisten: {recomputed_val} != {result.total_value}"
    if recomputed_cost > capacity:
        return False, f"Melebihi kapasitas pagu: {recomputed_cost} > {capacity}"
    if result.remaining_budget != capacity - recomputed_cost:
        return False, "Sisa anggaran tidak akurat."

    return True, "OK"
