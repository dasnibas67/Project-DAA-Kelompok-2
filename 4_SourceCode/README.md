# Optimasi Alokasi Anggaran Proyek Pembangunan Desa Berbasis *0/1 Knapsack Problem*

Repositori / folder kode sumber untuk proyek tugas akhir mata kuliah **Desain dan Analisis Algoritma (DAA)**.

**Judul Artikel Ilmiah:**
> *Analisis Perbandingan Algoritma Brute Force, Greedy, dan Program Dinamis dalam Optimasi Alokasi Anggaran Proyek Pembangunan Desa Berbasis 0/1 Knapsack Problem*

---

## 1. Deskripsi Permasalahan & Pemodelan *0/1 Knapsack*

Setiap tahun anggaran melalui Musrenbangdes, pemerintah desa menyusun **Daftar Usulan Rencana Kerja Pemerintah Desa (DU-RKPDes)** pada **Bidang Pelaksanaan Pembangunan Desa** (mengacu pada *Permendagri No. 20 Tahun 2018* dan *Permendesa PDTT No. 21 Tahun 2020*). Total biaya seluruh usulan hampir selalu melampaui pagu Dana Desa tahun berjalan, sehingga diperlukan pemilihan subset proyek secara biner (`1` = didanai penuh tahun ini, `0` = ditunda):

- **Kapasitas Knapsack ($W$):** Pagu anggaran Dana Desa (dalam satuan Juta Rupiah).
- **Bobot Item ($w_i$):** Prakiraan Rencana Anggaran Biaya / RAB proyek ke-$i$ (Juta Rupiah).
- **Nilai Item ($v_i$):** Jumlah Kepala Keluarga (KK) penerima manfaat langsung proyek ke-$i$.
- **Fungsi Tujuan:** Memaksimalkan $\sum_{i=1}^{n} v_i x_i$ dengan kendala $\sum_{i=1}^{n} w_i x_i \le W$ dan $x_i \in \{0, 1\}$.

---

## 2. Struktur Folder

```text
4_Source Code/
├── algorithms.py          # Implementasi murni Brute Force, Greedy, Program Dinamis + utilitas benchmark
├── dataset_rkpdes.py      # Dataset 22 usulan kegiatan DU-RKPDes + generator skalabilitas deterministik
├── test_validation.py     # Unit test & differential fuzzing (200 kasus acak + kasus batas + invarian)
├── run_experiments.py     # Skrip utama eksperimen 1-4, ekspor CSV/JSON, dan generator grafik 300 DPI
├── data/
│   └── du_rkpdes_22_proyek.csv
├── results/
│   ├── exp1_accuracy_comparison.csv
│   ├── exp2_counter_example_detail.json
│   ├── exp3_scalability_small_n.csv
│   ├── exp3b_scalability_large_n.csv
│   ├── exp4_dp_pseudopolynomial_w.csv
│   └── summary_report.json
└── figures/
    ├── fig1_optimality_comparison.png
    ├── fig2_execution_time_scalability.png
    ├── fig3_memory_and_large_n.png
    └── fig4_dp_pseudopolynomial_w.png
```

---

## 3. Cara Menjalankan Sendiri (Validasi & Reproduksi Hasil)

Pastikan menggunakan **Python 3.10+** dengan pustaka `matplotlib` dan `numpy`.

1. **Menjalankan Pengujian Validasi Kebenaran Algoritma (*Unit Tests*):**
   ```powershell
   cd "4_Source Code"
   python test_validation.py
   ```
   Pengujian ini memverifikasi:
   - Kasus *counter-example* klasik kegagalan *Greedy*,
   - Kasus batas (*edge cases*: kapasitas `0`, daftar kosong, kapasitas penuh),
   - **200 skenario acak (*differential fuzzing*)** yang memastikan `Brute Force` dan `Program Dinamis` selalu menghasilkan nilai optimal global yang identik 100% tanpa pelanggaran invarian *0/1 Knapsack*,
   - Konsistensi solusi lintas resolusi satuan kapasitas $W$.

2. **Menjalankan Seluruh Eksperimen & Menghasilkan Tabel CSV + Grafik 300 DPI:**
   ```powershell
   python run_experiments.py
   ```

---

## 4. Ringkasan Temuan Utama Eksperimen

1. **Ketepatan Optimalitas (`exp1_accuracy_comparison.csv`):**
   - **Brute Force** dan **Program Dinamis** selalu mencapai **100% solusi optimal global** pada seluruh skenario pagu anggaran (`Rp240 Juta` s.d. `Rp800 Juta`).
   - **Greedy** berhasil menyamai solusi optimal pada pagu rendah (`Rp240 Juta` dan `Rp350 Juta`), namun terjebak pada optimum lokal di 4 skenario pagu menengah-besar (`Rp450 Juta`, `Rp550 Juta`, `Rp650 Juta`, dan `Rp800 Juta`) akibat menyisakan dana mengendap (*idle budget*) sebesar **Rp28–46 Juta**.
   - Pada studi kasus **Pagu Rp650 Juta**, Greedy hanya menjangkau **1.526 KK** (sisa dana mengendap **Rp46 Juta**), sedangkan Program Dinamis & Brute Force menjangkau **1.620 KK** (sisa dana hanya **Rp2 Juta**), atau selisih manfaat sebesar **94 KK (5,80%)**.

2. **Skalabilitas terhadap Jumlah Proyek $n$ (`exp3_scalability_small_n.csv` & `exp3b_scalability_large_n.csv`):**
   - Titik potong (*crossover*) waktu eksekusi antara Brute Force dan Program Dinamis terjadi pada **$n \approx 11$**.
   - Pada $n = 22$ ($4.194.304$ kombinasi), Brute Force membutuhkan **~781 ms**, sedangkan Program Dinamis hanya **~0,67 ms** (**>1.100× lebih cepat**) dan Greedy hanya **~0,005 ms**.
   - Pada skala besar $n = 500$, Greedy tetap sangat ringan (**~0,11 ms**, memori **~69 KB**), sementara Program Dinamis membutuhkan **~562 ms** dan memori tabel 2D sekitar **~135 MB**.

3. **Pembuktian Sifat *Pseudo-Polynomial* Program Dinamis (`exp4_dp_pseudopolynomial_w.csv`):**
   - Pada masalah yang sama persis ($n = 22$, Pagu Rp500 Juta), memperhalus satuan kolom kapasitas $W$ sebanyak $200\times$ (dari satuan Rp2 Juta [$W=250$] ke Rp10 Ribu [$W=50.000$]) meningkatkan waktu dan memori Program Dinamis secara linear ~200×, sedangkan waktu eksekusi Greedy tetap konstan.
