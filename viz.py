"""Visualisasi Matplotlib: peta, rute, animasi agen, dan fungsi keanggotaan."""
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

WARNA = ["#333333", "#f7f7f7", "#d9b382", "#e8796f"]   # tembok, 1, 3, 5


def _gambar_peta(ax, grid, cfg):
    norm = BoundaryNorm([-0.5, 0.5, 2, 4, 9.5], len(WARNA))
    ax.imshow(grid.sel, cmap=ListedColormap(WARNA), norm=norm)
    ax.set_xticks(range(grid.lebar))
    ax.set_yticks(range(grid.tinggi))
    ax.tick_params(labelsize=6)
    ax.set_xticks([x - .5 for x in range(1, grid.lebar)], minor=True)
    ax.set_yticks([y - .5 for y in range(1, grid.tinggi)], minor=True)
    ax.grid(which="minor", color="#cccccc", linewidth=.4)
    ax.tick_params(which="minor", length=0)
    r, c = cfg["start"]
    ax.plot(c, r, "s", color="#1b9e3e", markersize=11)
    ax.text(c, r, "S", ha="center", va="center", color="white", fontsize=7)
    for t in cfg["goals"]:
        r, c = t["posisi"]
        ax.plot(c, r, "o", color="#1f4e9c", markersize=13)
        ax.text(c, r, t["id"], ha="center", va="center", color="white", fontsize=6)


def _legenda(ax, rute=False):
    isi = [Patch(color=w, label=l) for w, l in
           zip(WARNA, ["Rintangan (0)", "Koridor (1)", "Area ramai (3)", "Area berbahaya (5)"])]
    garis = ax.get_legend_handles_labels()[0] if rute else []
    ax.legend(handles=isi + garis, loc="upper center", bbox_to_anchor=(.5, -.05), ncol=3, fontsize=7)


def _selesai(fig, simpan, tampil):
    fig.tight_layout()
    if simpan:
        fig.savefig(simpan, dpi=160)
    if tampil:
        plt.show()
    plt.close(fig)


def plot_peta(grid, cfg, rute=None, judul="Peta lingkungan", simpan=None, tampil=False):
    """rute: dict {label: daftar sel}."""
    fig, ax = plt.subplots(figsize=(6, 6.6))
    _gambar_peta(ax, grid, cfg)
    gaya = [("#7b2cbf", "-", 2.6), ("#009e9e", "--", 1.8)]
    for (label, jalur), (warna, ls, lw) in zip((rute or {}).items(), gaya):
        ax.plot([p[1] for p in jalur], [p[0] for p in jalur], ls, color=warna, lw=lw, label=label)
    ax.set_title(judul, fontsize=10)
    _legenda(ax, bool(rute))
    _selesai(fig, simpan, tampil)


def animasi(grid, cfg, segmen, urutan, jeda=0.05):
    fig, ax = plt.subplots(figsize=(7, 7.4))
    _gambar_peta(ax, grid, cfg)
    _legenda(ax)
    fig.tight_layout()
    agen, = ax.plot([], [], "D", color="#ff9f1c", markersize=9, zorder=5)
    jejak, = ax.plot([], [], "-", color="#7b2cbf", lw=2)
    xs, ys, biaya = [], [], 0
    for seg, u in zip(segmen, urutan):
        for i, (r, c) in enumerate(seg.jalur):
            if not plt.fignum_exists(fig.number):   # jendela ditutup pengguna
                return
            biaya += grid.biaya((r, c)) if i else 0
            xs.append(c)
            ys.append(r)
            agen.set_data([c], [r])
            jejak.set_data(xs, ys)
            ax.set_title(f"{seg.algoritma} menuju {u['id']} (prioritas {u['prioritas']:.1f}) "
                         f"| biaya {biaya}", fontsize=10)
            plt.pause(jeda)
    ax.set_title(f"Selesai | total biaya {biaya}", fontsize=10)
    plt.show()


def plot_keanggotaan(sistem, simpan=None, tampil=False):
    fig, axes = plt.subplots(3, 1, figsize=(7, 7))
    daftar = [(sistem.urgensi, "Urgensi (0-10)"), (sistem.jarak, "Jarak (biaya lintasan)"),
              (sistem.prioritas, "Prioritas (0-100)")]
    for ax, (var, judul) in zip(axes, daftar):
        for label, term in var.terms.items():
            ax.plot(var.universe, term.mf, label=label)
        ax.set_title(judul, fontsize=10)
        ax.set_ylabel("μ")
        ax.legend(fontsize=8, loc="center right")
    _selesai(fig, simpan, tampil)
