"""
Dataset Daftar Usulan Rencana Kerja Pemerintah Desa (DU-RKPDes)
Bidang Pelaksanaan Pembangunan Desa.

Disusun mengacu pada klasifikasi sub-bidang resmi dalam:
1. Permendagri Nomor 20 Tahun 2018 tentang Pengelolaan Keuangan Desa (Lampiran Kode Rekening Bidang 2).
2. Permendesa PDTT Nomor 21 Tahun 2020 tentang Pedoman Umum Pembangunan Desa dan Pemberdayaan Masyarakat Desa.

Setiap usulan kegiatan memiliki:
- code               : Kode unik usulan proyek (P01 - P22)
- name               : Nama kegiatan fisik/pembangunan beserta volume
- sub_field          : Sub-bidang pada Bidang Pelaksanaan Pembangunan Desa
- cost_million_rp    : Prakiraan biaya RAB dalam satuan Juta Rupiah (bobot w_i)
- beneficiaries_kk   : Jumlah Kepala Keluarga penerima manfaat langsung (nilai v_i)
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class ProjectItem:
    code: str
    name: str
    sub_field: str
    cost_million_rp: int      # w_i (Juta Rupiah)
    beneficiaries_kk: int     # v_i (Kepala Keluarga)

    @property
    def ratio(self) -> float:
        """Rasio efektivitas manfaat per satuan biaya (KK / Juta Rp)."""
        return self.beneficiaries_kk / self.cost_million_rp


# 22 Usulan Proyek Pembangunan Desa (DU-RKPDes)
# Nominal RAB dalam Juta Rupiah merepresentasikan nilai kontrak/swakelola fisik desa yang
# tidak selalu bulat kelipatan Rp50 Juta, dengan total usulan Rp 2.046 Juta (Rp 2,046 Miliar).
DU_RKPDES_PROJECTS: List[ProjectItem] = [
    ProjectItem("P01", "Rabat Beton Jalan Usaha Tani Dusun I (280 m)", "Pekerjaan Umum & Penataan Ruang", 136, 290),
    ProjectItem("P02", "Pembangunan Drainase Lingkungan RW 02 (210 m)", "Kawasan Permukiman", 92, 188),
    ProjectItem("P03", "Pemasangan PJU Tenaga Surya Jalan Desa (14 Titik)", "Energi & Sumber Daya Mineral", 58, 166),
    ProjectItem("P04", "Pembangunan Talud Penahan Tanah Dusun III (130 m)", "Pekerjaan Umum & Penataan Ruang", 104, 198),
    ProjectItem("P05", "Rehabilitasi Posyandu Melati & Alat Antropometri", "Kesehatan", 46, 134),
    ProjectItem("P06", "Perluasan Jaringan Air Bersih PAMSIMAS Dusun IV", "Kawasan Permukiman", 168, 378),
    ProjectItem("P07", "Pembangunan Jembatan Titian Penghubung Dusun I-II", "Pekerjaan Umum & Penataan Ruang", 148, 322),
    ProjectItem("P08", "Program Sanitasi / Jambanisasi Keluarga (20 Unit)", "Kawasan Permukiman", 54, 40),
    ProjectItem("P09", "Pengaspalan Lapen Jalan Poros RW 04 (320 m)", "Pekerjaan Umum & Penataan Ruang", 156, 346),
    ProjectItem("P10", "Rehabilitasi Saluran Irigasi Tersier Blok Timur", "Pekerjaan Umum & Penataan Ruang", 118, 242),
    ProjectItem("P11", "Rehabilitasi Gedung PAUD Desa & Sarana Edukasi", "Pendidikan", 68, 132),
    ProjectItem("P12", "Pembangunan Fasilitas Pengolahan Sampah TPS3R", "Kehutanan & Lingkungan Hidup", 96, 236),
    ProjectItem("P13", "Jaringan Internet Publik & Sistem Informasi Desa", "Perhubungan, Komunikasi & Informatika", 38, 116),
    ProjectItem("P14", "Normalisasi Embung Penampung Air Pertanian", "Pekerjaan Umum & Penataan Ruang", 84, 168),
    ProjectItem("P15", "Bantuan Rehabilitasi Rumah Tidak Layak Huni (6 Unit)", "Kawasan Permukiman", 78, 18),
    ProjectItem("P16", "Pembangunan Gorong-Gorong Akses Sekolah RW 03", "Pekerjaan Umum & Penataan Ruang", 52, 148),
    ProjectItem("P17", "Pengadaan Cermin Tikungan & Rambu Jalan Dusun III", "Perhubungan, Komunikasi & Informatika", 42, 120),
    ProjectItem("P18", "Pembangunan Taman Bacaan & Balai Warga Dusun II", "Pendidikan", 88, 186),
    ProjectItem("P19", "Pembangunan Sumur Bor Irigasi Lahan Kering Dusun IV", "Pekerjaan Umum & Penataan Ruang", 74, 144),
    ProjectItem("P20", "Revitalisasi Los & Drainase Pasar Desa", "Pekerjaan Umum & Penataan Ruang", 184, 420),
    ProjectItem("P21", "Pembangunan Pos Kesehatan Desa (PKD) Terpadu", "Kesehatan", 112, 248),
    ProjectItem("P22", "Pengadaan Gerobak Pilah Sampah RT (18 Unit)", "Kehutanan & Lingkungan Hidup", 50, 138),
]


def get_rkpdes_dataset(n: int | None = None) -> List[ProjectItem]:
    """Mengambil daftar proyek DU-RKPDes (seluruhnya atau n item pertama)."""
    if n is None:
        return list(DU_RKPDES_PROJECTS)
    if not (1 <= n <= len(DU_RKPDES_PROJECTS)):
        raise ValueError(f"Parameter n harus berada pada rentang 1..{len(DU_RKPDES_PROJECTS)}, diterima: {n}")
    return list(DU_RKPDES_PROJECTS[:n])


def generate_synthetic_rkpdes(n: int, seed: int = 42) -> List[ProjectItem]:
    """
    Membangkitkan dataset simulasi skala besar (n > 22) secara deterministik
    dengan mengikuti distribusi biaya dan penerima manfaat DU-RKPDes nyata.
    Digunakan khusus untuk uji skalabilitas Greedy vs Program Dinamis pada n besar.
    """
    rng = random.Random(seed)
    sub_fields = [
        "Pekerjaan Umum & Penataan Ruang",
        "Kawasan Permukiman",
        "Kesehatan",
        "Pendidikan",
        "Kehutanan & Lingkungan Hidup",
        "Perhubungan, Komunikasi & Informatika",
    ]
    items: List[ProjectItem] = []
    for idx in range(1, n + 1):
        if idx <= len(DU_RKPDES_PROJECTS):
            items.append(DU_RKPDES_PROJECTS[idx - 1])
        else:
            cost = rng.choice(range(25, 165, 5))
            # Korelasi realistis antara skala anggaran proyek dengan cakupan KK + variasi jenis kegiatan
            density = rng.uniform(1.1, 3.4)
            beneficiaries = max(10, int(round(cost * density)))
            items.append(
                ProjectItem(
                    code=f"P{idx:03d}",
                    name=f"Usulan Pembangunan Desa Simulasi #{idx}",
                    sub_field=rng.choice(sub_fields),
                    cost_million_rp=cost,
                    beneficiaries_kk=beneficiaries,
                )
            )
    return items


def export_dataset_to_csv(output_path: Path) -> None:
    """Mengekspor dataset 22 proyek DU-RKPDes ke format CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Kode",
            "Nama_Kegiatan",
            "Sub_Bidang",
            "Biaya_Juta_Rp",
            "Penerima_Manfaat_KK",
            "Rasio_KK_per_Juta_Rp",
        ])
        for item in DU_RKPDES_PROJECTS:
            writer.writerow([
                item.code,
                item.name,
                item.sub_field,
                item.cost_million_rp,
                item.beneficiaries_kk,
                f"{item.ratio:.4f}",
            ])
