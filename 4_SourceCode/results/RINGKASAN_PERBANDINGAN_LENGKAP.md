# Laporan Lengkap Hasil Perbandingan & Data Eksperimen (Otomatis dari Python)

## 1. Perbandingan Teoretis Ketiga Algoritma

| Aspek Pembanding | Brute Force | Greedy (by Ratio) | Program Dinamis 2D |
| :--- | :---: | :---: | :---: |
| Paradigma | Exhaustive Search | Heuristik Lokal (v_i / w_i) | Tabulasi Bottom-Up Bellman |
| Kompleksitas Waktu | O(2^n) | O(n log n) | O(n · W) (Pseudo-Polinomial) |
| Kompleksitas Ruang | O(n) | O(n) | O(n · W) |
| Jaminan Solusi Optimal | 100% Optimal Global | Tidak Dijamin (Sub-optimal) | 100% Optimal Global |

## 2. Tabel Hasil Eksperimen 1: Uji Ketepatan pada 6 Skenario Pagu Dana Desa (n = 20)

| Pagu (Juta Rp) | Algoritma | Manfaat (KK) | Terpakai (Jt) | Sisa Pagu (Jt) | Optimalitas | Waktu (ms) | Proyek Terpilih |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Rp240 | Brute Force | 684 | Rp236 | Rp4 | 100.00% | 207.8323 | `P03, P05, P13, P16, P17` |
| Rp240 | Greedy | 684 | Rp236 | Rp4 | 100.00% | 0.0048 | `P03, P05, P13, P16, P17` |
| Rp240 | Program Dinamis | 684 | Rp236 | Rp4 | 100.00% | 0.2674 | `P03, P05, P13, P16, P17` |
| Rp350 | Brute Force | 920 | Rp332 | Rp18 | 100.00% | 207.5392 | `P03, P05, P12, P13, P16, P17` |
| Rp350 | Greedy | 920 | Rp332 | Rp18 | 100.00% | 0.0049 | `P03, P05, P12, P13, P16, P17` |
| Rp350 | Program Dinamis | 920 | Rp332 | Rp18 | 100.00% | 0.4200 | `P03, P05, P12, P13, P16, P17` |
| Rp450 | Brute Force | 1162 | Rp450 | Rp0 | 100.00% | 203.5493 | `P03, P05, P10, P12, P13, P16, P17` |
| Rp450 | Greedy | 1106 | Rp420 | Rp30 | 95.18% | 0.0051 | `P03, P05, P12, P13, P16, P17, P18` |
| Rp450 | Program Dinamis | 1162 | Rp450 | Rp0 | 100.00% | 0.5710 | `P03, P05, P10, P12, P13, P16, P17` |
| Rp550 | Brute Force | 1374 | Rp548 | Rp2 | 100.00% | 212.1315 | `P03, P05, P07, P11, P12, P13, P16, P17` |
| Rp550 | Greedy | 1340 | Rp516 | Rp34 | 97.53% | 0.0047 | `P03, P05, P12, P13, P16, P17, P20` |
| Rp550 | Program Dinamis | 1374 | Rp548 | Rp2 | 100.00% | 0.7455 | `P03, P05, P07, P11, P12, P13, P16, P17` |
| Rp650 | Brute Force | 1620 | Rp648 | Rp2 | 100.00% | 206.7116 | `P03, P05, P06, P07, P12, P13, P16, P17` |
| Rp650 | Greedy | 1526 | Rp604 | Rp46 | 94.20% | 0.0049 | `P03, P05, P12, P13, P16, P17, P18, P20` |
| Rp650 | Program Dinamis | 1620 | Rp648 | Rp2 | 100.00% | 0.9001 | `P03, P05, P06, P07, P12, P13, P16, P17` |
| Rp800 | Brute Force | 1952 | Rp800 | Rp0 | 100.00% | 208.6248 | `P01, P03, P05, P07, P12, P13, P16, P17, P20` |
| Rp800 | Greedy | 1904 | Rp772 | Rp28 | 97.54% | 0.0050 | `P03, P05, P06, P12, P13, P16, P17, P18, P20` |
| Rp800 | Program Dinamis | 1952 | Rp800 | Rp0 | 100.00% | 1.1472 | `P01, P03, P05, P07, P12, P13, P16, P17, P20` |

## 3. Bedah Counter-Example Utama (Pagu Rp650 Juta)

- **Greedy:** 1526 KK | Terpakai Rp604 Jt | Sisa Mengendap **Rp46 Jt**
- **Program Dinamis / Brute Force:** 1620 KK | Terpakai Rp648 Jt | Sisa **Rp2 Jt**
- **Selisih Kehilangan Manfaat Greedy:** **-94 KK (-5.8%)**
- **Proyek yang hanya diambil Greedy:** `P18, P20`
- **Proyek pengganti pada Program Dinamis:** `P06, P07`

## 4. Tabel Eksperimen 3A: Skalabilitas n = 5..22 (Pagu Tetap Rp500 Juta)

| n | Kombinasi 2^n | Waktu Brute Force (ms) | Waktu Greedy (ms) | Waktu Program Dinamis (ms) |
| :---: | :---: | :---: | :---: | :---: |
| 5 | 32 | 0.0099 | 0.0023 | 0.1584 |
| 8 | 256 | 0.0531 | 0.0027 | 0.2469 |
| 10 | 1,024 | 0.1887 | 0.0031 | 0.3104 |
| 12 | 4,096 | 0.7499 | 0.0034 | 0.3777 |
| 14 | 16,384 | 3.2518 | 0.0037 | 0.4422 |
| 16 | 65,536 | 12.9117 | 0.0040 | 0.5147 |
| 18 | 262,144 | 53.0671 | 0.0043 | 0.5939 |
| 20 | 1,048,576 | 210.6736 | 0.0046 | 0.6546 |
| 22 | 4,194,304 | 829.7725 | 0.0051 | 0.7370 |

## 5. Tabel Eksperimen 3B: Skalabilitas Skala Besar n = 25..500 (Greedy vs Program Dinamis)

| n | Pagu Proporsional | Waktu Greedy (ms) | Memori Greedy (KB) | Waktu DP (ms) | Memori DP (KB) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 25 | Rp713 Jt | 0.0056 | 3.56 | 1.2190 | 333.88 |
| 50 | Rp1355 Jt | 0.0108 | 6.44 | 5.4673 | 1377.77 |
| 100 | Rp2807 Jt | 0.0204 | 12.49 | 23.1002 | 5612.75 |
| 200 | Rp5600 Jt | 0.0414 | 26.16 | 97.9667 | 21055.30 |
| 350 | Rp9965 Jt | 0.0760 | 48.25 | 304.4332 | 67045.41 |
| 500 | Rp13973 Jt | 0.1132 | 68.74 | 618.7451 | 134641.77 |

## 6. Tabel Eksperimen 4: Sensitivitas Sifat Pseudo-Polinomial DP terhadap Resolusi W (n = 22, Pagu Rp500 Juta)

| Satuan Anggaran | Kolom Tabel (W) | Jumlah Sel DP | Waktu DP (ms) | Memori DP (KB) | Waktu Greedy (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Rp 2 Juta | 250 | 5,522 | 0.3364 | 102.42 | 0.0050 |
| Rp 1 Juta | 500 | 11,022 | 0.7093 | 196.04 | 0.0052 |
| Rp 500 Ribu | 1,000 | 22,022 | 1.6185 | 388.55 | 0.0051 |
| Rp 100 Ribu | 5,000 | 110,022 | 9.4747 | 1928.08 | 0.0051 |
| Rp 25 Ribu | 20,000 | 440,022 | 39.0766 | 7699.57 | 0.0051 |
| Rp 10 Ribu | 50,000 | 1,100,022 | 100.8902 | 19242.53 | 0.0050 |
