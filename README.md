# Simulasi Agen Pencarian Jalur Berbobot dengan BFS, A*, dan Logika Fuzzy pada Grid

Tugas Besar Praktikum Kecerdasan Buatan. Ria Rahmadani (101102400025), S1 Teknik Komputer, Telkom University Surabaya, 2026.

Cerita: robot pengantar obat berangkat dari apotek (S) dan mengunjungi 7 ruangan di rumah sakit. Urutan kunjungan ditentukan prioritas fuzzy (urgensi pasien dan jarak).

## Instalasi (Python 3.10 atau lebih baru)

    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Linux/macOS
    pip install -r requirements.txt

## Menjalankan

    python main.py                  # program utama (menu)
    python experiment.py            # membuat ulang semua tabel CSV dan grafik PNG di hasil/
    python game.py                  # mini game (atau menu 11 di main.py)

## Berkas

| Berkas | Isi |
|---|---|
| config.json | peta, start, tujuan, urgensi, himpunan dan aturan fuzzy, parameter eksperimen |
| search.py | grid, validasi konfigurasi, BFS, A* |
| fuzzy_prio.py | sistem fuzzy, urutan kunjungan, bukti dua skenario |
| viz.py | peta, rute, animasi, grafik keanggotaan |
| experiment.py | eksperimen Bab III |
| main.py | program utama |

## Mengubah konfigurasi

- `grid`: tiap string satu baris; 0 = rintangan, angka 1-9 = biaya masuk ke sel.
- Titik ditulis `[baris, kolom]` mulai dari 0.
- `goals[].urgensi`: 0 sampai 10. Minimal 5 tujuan.
- Perubahan lewat menu program hanya berlaku di memori; menu 10 mengembalikan isi `config.json`.

NetworkX dipakai `experiment.py` hanya untuk memeriksa hasil (dan dipakai secara internal oleh scikit-fuzzy). BFS dan A* ditulis sendiri.

## Pustaka

NumPy, SciPy, Matplotlib, scikit-fuzzy, NetworkX, packaging.

## Daftar pustaka

1. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed. Pearson, 2020.
2. P. E. Hart, N. J. Nilsson, B. Raphael, "A formal basis for the heuristic determination of minimum cost paths," IEEE Trans. SSC, 4(2), 1968.
3. L. A. Zadeh, "Fuzzy sets," Information and Control, 8(3), 1965.
4. Dokumentasi scikit-fuzzy: https://pythonhosted.org/scikit-fuzzy/

## Video demo (opsional)

Judul: `101102400025_Ria Rahmadani_Demo-KB` (akses: siapa saja yang memiliki tautan).

- Tautan repositori: github.com/riaaaayani/agen-jalur
- Tautan video: https://youtu.be/Vzt1lvsYDGU?is=EgE0YaY3gsmb0qxl

## Bantuan AI

Kode, konfigurasi, dan draf laporan disusun dengan bantuan Claude (Anthropic).

## Mini game "Kurir Obat"

Antar obat ke semua ruangan dan kalahkan skor agen A*. Target (lingkaran oranye) ditentukan logika fuzzy.
Skor: +100 antar sesuai target, +30 di luar target (ENTER), dikurangi 2 x biaya lintasan.
Kontrol: panah (gerak), H (petunjuk A*), B (jalur BFS), SPASI (otomatis), 1-9 lalu +/- (urgensi), R (ulang), ESC (keluar).
