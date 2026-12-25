"""Eksperimen untuk Bab III. Jalankan: python experiment.py  (hasil di folder hasil/)."""
import csv
import os
import platform
import statistics

import matplotlib
matplotlib.use("Agg")
import networkx as nx   # HANYA untuk verifikasi hasil

import viz
from fuzzy_prio import SistemPrioritas, buktikan_perbedaan
from search import ALGORITMA, muat_config

OUT = "hasil"


def tulis_csv(nama, baris):
    with open(f"{OUT}/{nama}", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=baris[0].keys())
        w.writeheader()
        w.writerows(baris)


def graf_nx(grid):
    G = nx.DiGraph()
    for r in range(grid.tinggi):
        for c in range(grid.lebar):
            if grid.bisa_dilalui((r, c)):
                for v in grid.tetangga((r, c)):
                    G.add_edge((r, c), v, weight=grid.biaya(v))
    return G


def uji_pencarian(grid, cfg):
    G, n = graf_nx(grid), cfg["eksperimen"]["ulangan"]
    baris, selisih_terbesar = [], None
    for i, (a, b) in enumerate(cfg["eksperimen"]["pasangan_titik"], 1):
        a, b = tuple(a), tuple(b)
        hasil = {}
        for kunci, fungsi in ALGORITMA.items():
            ulang = [fungsi(grid, a, b) for _ in range(n)]
            h = hasil[kunci] = ulang[0]
            waktu = [x.waktu_ms for x in ulang]
            baris.append({"pasangan": i, "awal": str(a), "tujuan": str(b), "algoritma": h.algoritma,
                          "langkah": h.langkah, "biaya": h.biaya, "diperiksa": h.diperiksa,
                          "waktu_rata_ms": round(statistics.mean(waktu), 4),
                          "waktu_sd_ms": round(statistics.stdev(waktu), 4)})
        # verifikasi dengan NetworkX
        assert hasil["astar"].biaya == nx.dijkstra_path_length(G, a, b), "A* tidak optimal"
        assert hasil["bfs"].langkah == nx.shortest_path_length(G, a, b), "BFS salah"
        beda = hasil["bfs"].biaya - hasil["astar"].biaya
        if selisih_terbesar is None or beda > selisih_terbesar[0]:
            selisih_terbesar = (beda, i, a, b, hasil)
    tulis_csv("tabel_pencarian.csv", baris)
    beda, i, a, b, hasil = selisih_terbesar
    viz.plot_peta(grid, cfg, {f"BFS (biaya {hasil['bfs'].biaya})": hasil["bfs"].jalur,
                              f"A* (biaya {hasil['astar'].biaya})": hasil["astar"].jalur},
                  f"Pasangan {i}: {a} ke {b}", f"{OUT}/bfs_vs_astar.png")
    rinci = [{"algoritma": h.algoritma, **{f"sel_biaya_{v}": sum(grid.biaya(p) == v for p in h.jalur[1:])
              for v in (1, 3, 5)}, "total": h.biaya} for h in hasil.values()]
    tulis_csv("komposisi_kasus.csv", rinci)
    print(f"Pencarian: selisih biaya terbesar BFS - A* = {beda} (pasangan {i})")


def uji_fuzzy(cfg, sistem):
    baris = []
    for u, j in cfg["eksperimen"]["uji_fuzzy"]:
        baris.append({"urgensi": u, "jarak": j, "prioritas": round(sistem.hitung(u, j), 2)})
    tulis_csv("tabel_fuzzy.csv", baris)
    viz.plot_keanggotaan(sistem, f"{OUT}/keanggotaan.png")


def uji_skenario(grid, cfg, sistem):
    ringkasan, detail, rute = [], [], {}
    for algo, label in (("astar", "A*"), ("bfs", "BFS")):
        for nama, s in buktikan_perbedaan(grid, cfg, sistem, algo).items():
            ringkasan.append({"skenario": nama, "algoritma": label, "urutan": " > ".join(s["urutan"]),
                              "langkah": s["langkah"], "biaya": s["biaya"], "diperiksa": s["diperiksa"]})
            if algo == "astar":
                rute[nama] = s["jalur"]
                detail += [{"skenario": nama, "ke": k, **{kk: round(v, 2) if isinstance(v, float) else v
                            for kk, v in d.items()}} for k, d in enumerate(s["detail"], 1)]
    tulis_csv("tabel_skenario.csv", ringkasan)
    tulis_csv("detail_skenario.csv", detail)
    for nama, jalur in rute.items():
        viz.plot_peta(grid, cfg, {f"Rute skenario {nama}": jalur},
                      f"Skenario {nama} (A*)", f"{OUT}/skenario_{nama}.png")


def main():
    os.makedirs(OUT, exist_ok=True)
    cfg, grid = muat_config()
    sistem = SistemPrioritas(cfg["fuzzy"])
    viz.plot_peta(grid, cfg, simpan=f"{OUT}/peta.png")
    uji_pencarian(grid, cfg)
    uji_fuzzy(cfg, sistem)
    uji_skenario(grid, cfg, sistem)
    with open(f"{OUT}/lingkungan_uji.txt", "w") as f:
        f.write(f"Python {platform.python_version()} | {platform.system()} {platform.machine()} "
                f"| ulangan {cfg['eksperimen']['ulangan']}\n")
    print(f"Selesai. Semua tabel CSV dan grafik PNG ada di folder '{OUT}/'.")


if __name__ == "__main__":
    main()
