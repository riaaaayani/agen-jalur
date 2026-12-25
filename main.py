"""Program utama: python main.py  [--config config.json]"""
import argparse

import viz
from fuzzy_prio import (SistemPrioritas, buktikan_perbedaan, jalankan_rute, ringkas,
                        tentukan_urutan)
from search import ALGORITMA, muat_config, validasi

MENU = """
=== AGEN PENGANTAR OBAT | algoritma aktif: {algo} ===
1. Pilih algoritma pencarian (BFS / A*)
2. Ubah urgensi tujuan (input fuzzy)
3. Jalankan simulasi (animasi)
4. Bandingkan BFS vs A* antar dua titik
5. Uji fuzzy manual
6. Bukti: dua skenario urgensi -> urutan berbeda
7. Pasang/hapus rintangan atau ubah biaya sel
8. Pindahkan titik tujuan
9. Tampilkan grafik fungsi keanggotaan
10. Muat ulang config.json
11. Mini game Kurir Obat
0. Keluar
"""


def baca_titik(pesan):
    r, c = (int(x) for x in input(pesan + " (baris,kolom): ").split(","))
    return r, c


def tampil_urutan(urutan, segmen):
    print(f"\n{'No':<3}{'ID':<4}{'Urgensi':>8}{'Jarak':>7}{'Prioritas':>11}{'Langkah':>9}{'Biaya':>7}{'Diperiksa':>11}{'ms':>9}")
    for i, (u, s) in enumerate(zip(urutan, segmen), 1):
        print(f"{i:<3}{u['id']:<4}{u['urgensi']:>8}{u['jarak']:>7}{u['prioritas']:>11.2f}"
              f"{s.langkah:>9}{s.biaya:>7}{s.diperiksa:>11}{s.waktu_ms:>9.3f}")
    t = ringkas(segmen)
    print(f"TOTAL: langkah {t['langkah']}, biaya {t['biaya']}, diperiksa {t['diperiksa']}, "
          f"waktu {t['waktu_ms']:.3f} ms")
    for u, s in zip(urutan, segmen):
        print(f"Jalur ke {u['id']}: {s.jalur}")


def ubah_peta(cfg, grid):
    """Ubah satu sel (hanya di memori). Dibatalkan bila membuat peta tidak valid."""
    r, c = baca_titik("Sel yang diubah")
    nilai = input("Nilai baru (0=rintangan, 1, 3, 5): ").strip()
    if nilai not in ("0", "1", "3", "5") or not (0 <= r < grid.tinggi and 0 <= c < grid.lebar):
        raise ValueError("Sel atau nilai tidak valid")
    baris = list(cfg["grid"])
    baris[r] = baris[r][:c] + nilai + baris[r][c + 1:]
    baru = validasi({**cfg, "grid": baris})
    cfg["grid"] = baris
    return baru


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.json")
    path = ap.parse_args().config
    cfg, grid = muat_config(path)
    sistem = SistemPrioritas(cfg["fuzzy"])
    algo = cfg["algoritma_default"]

    while True:
        print(MENU.format(algo="BFS" if algo == "bfs" else "A*"))
        try:
            pilih = input("Pilihan: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        try:
            if pilih == "0":
                break
            elif pilih == "1":
                x = input("bfs / astar: ").strip().lower()
                if x not in ALGORITMA:
                    raise ValueError("Ketik bfs atau astar")
                algo = x
            elif pilih == "2":
                for t in cfg["goals"]:
                    print(f"  {t['id']} {t['nama']:<14} urgensi {t['urgensi']}")
                gid = input("ID tujuan: ").strip().upper()
                target = next((t for t in cfg["goals"] if t["id"] == gid), None)
                if target is None:
                    raise ValueError("ID tidak ada")
                nilai = float(input("Urgensi baru (0-10): "))
                if not 0 <= nilai <= 10:
                    raise ValueError("Urgensi harus 0-10")
                target["urgensi"] = nilai
            elif pilih == "3":
                urutan = tentukan_urutan(grid, cfg, sistem)
                segmen = jalankan_rute(grid, cfg, urutan, algo)
                tampil_urutan(urutan, segmen)
                viz.animasi(grid, cfg, segmen, urutan)
            elif pilih == "4":
                a, b = baca_titik("Titik awal"), baca_titik("Titik tujuan")
                if not (grid.bisa_dilalui(a) and grid.bisa_dilalui(b)):
                    raise ValueError("Titik berada di rintangan / di luar peta")
                rute = {}
                for f in ALGORITMA.values():
                    h = f(grid, a, b)
                    if not h.ditemukan:
                        raise ValueError("Tujuan tidak terjangkau")
                    print(f"{h.algoritma:<4} langkah={h.langkah} biaya={h.biaya} "
                          f"diperiksa={h.diperiksa} waktu={h.waktu_ms:.3f} ms\n     jalur={h.jalur}")
                    rute[f"{h.algoritma} (biaya {h.biaya})"] = h.jalur
                viz.plot_peta(grid, cfg, rute, f"{a} ke {b}", tampil=True)
            elif pilih == "5":
                u, j = float(input("Urgensi (0-10): ")), float(input("Jarak (0-60): "))
                print(f"Prioritas = {sistem.hitung(u, j):.2f}")
            elif pilih == "6":
                hasil = buktikan_perbedaan(grid, cfg, sistem, algo)
                for nama, s in hasil.items():
                    print(f"Skenario {nama} {s['ubah'] or '(urgensi saat ini)'}: "
                          f"{' > '.join(s['urutan'])} | biaya {s['biaya']}")
                viz.plot_peta(grid, cfg, {f"Skenario {n}": s["jalur"] for n, s in hasil.items()},
                              "Perbandingan rute dua skenario", tampil=True)
            elif pilih == "7":
                grid = ubah_peta(cfg, grid)
                viz.plot_peta(grid, cfg, judul="Peta setelah diubah", tampil=True)
            elif pilih == "8":
                gid = input("ID tujuan: ").strip().upper()
                target = next((t for t in cfg["goals"] if t["id"] == gid), None)
                if target is None:
                    raise ValueError("ID tidak ada")
                lama, target["posisi"] = target["posisi"], list(baca_titik("Posisi baru"))
                try:
                    validasi(cfg)
                except ValueError:
                    target["posisi"] = lama
                    raise
                viz.plot_peta(grid, cfg, judul="Peta setelah diubah", tampil=True)
            elif pilih == "9":
                viz.plot_keanggotaan(sistem, tampil=True)
            elif pilih == "11":
                import game
                game.main(cfg, grid)
            elif pilih == "10":
                cfg, grid = muat_config(path)
                sistem = SistemPrioritas(cfg["fuzzy"])
                print("Konfigurasi dimuat ulang.")
            else:
                print("Pilihan tidak dikenal.")
        except (ValueError, KeyError, OSError) as e:
            print("Gagal:", e)


if __name__ == "__main__":
    main()
