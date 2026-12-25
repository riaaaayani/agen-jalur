"""Sistem fuzzy Mamdani (urgensi, jarak -> prioritas) dan penentuan urutan kunjungan."""
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

from search import ALGORITMA, astar


class SistemPrioritas:
    def __init__(self, cfg_fuzzy):
        self.cfg = cfg_fuzzy
        self.urgensi = self._variabel(ctrl.Antecedent, "urgensi", 0.1)
        self.jarak = self._variabel(ctrl.Antecedent, "jarak", 0.5)
        self.prioritas = self._variabel(ctrl.Consequent, "prioritas", 0.5)
        aturan = [ctrl.Rule(self.urgensi[u] & self.jarak[j], self.prioritas[p])
                  for u, j, p in cfg_fuzzy["aturan"]]
        if len({(u, j) for u, j, _ in cfg_fuzzy["aturan"]}) != 9:
            raise ValueError("Aturan harus mencakup 9 kombinasi urgensi x jarak")
        self.sistem = ctrl.ControlSystem(aturan)

    def _variabel(self, jenis, nama, langkah):
        c = self.cfg[nama]
        lo, hi = c["semesta"]
        x = np.linspace(lo, hi, int(round((hi - lo) / langkah)) + 1)
        var = jenis(x, nama)
        for label, titik in c.items():
            if label != "semesta":   # 4 titik = trapesium, 3 titik = segitiga
                var[label] = (fuzz.trapmf if len(titik) == 4 else fuzz.trimf)(x, titik)
        return var

    def hitung(self, urgensi, jarak):
        sim = ctrl.ControlSystemSimulation(self.sistem)
        # nilai di luar semesta dipotong ke batas
        sim.input["urgensi"] = float(np.clip(urgensi, *self.cfg["urgensi"]["semesta"]))
        sim.input["jarak"] = float(np.clip(jarak, *self.cfg["jarak"]["semesta"]))
        sim.compute()
        return float(sim.output["prioritas"])


def tentukan_urutan(grid, cfg, sistem, urgensi_baru=None):
    """Pilih tujuan berprioritas tertinggi; bila seri, pilih yang terdekat.

    Jarak = biaya optimal (A*) dari posisi agen saat ini, sehingga urutan tidak
    bergantung pada algoritma yang dipakai untuk menjalankan rute.
    """
    urgensi = {t["id"]: t["urgensi"] for t in cfg["goals"]}
    urgensi.update(urgensi_baru or {})
    sisa = {t["id"]: tuple(t["posisi"]) for t in cfg["goals"]}
    posisi = tuple(cfg["start"])
    urutan = []
    tol = cfg["fuzzy"]["toleransi_seri"]
    while sisa:
        kandidat = []
        for gid, p in sisa.items():
            jarak = astar(grid, posisi, p).biaya
            kandidat.append((gid, sistem.hitung(urgensi[gid], jarak), jarak))
        maks = max(k[1] for k in kandidat)
        gid, prio, jarak = min((k for k in kandidat if maks - k[1] <= tol),
                               key=lambda k: (k[2], k[0]))
        urutan.append({"id": gid, "urgensi": urgensi[gid], "jarak": jarak, "prioritas": prio})
        posisi = sisa.pop(gid)
    return urutan


def jalankan_rute(grid, cfg, urutan, algoritma):
    """Rangkai jalur start -> tujuan sesuai urutan dengan algoritma terpilih."""
    pos = {t["id"]: tuple(t["posisi"]) for t in cfg["goals"]}
    posisi = tuple(cfg["start"])
    segmen = []
    for u in urutan:
        segmen.append(ALGORITMA[algoritma](grid, posisi, pos[u["id"]]))
        posisi = pos[u["id"]]
    return segmen


def ringkas(segmen):
    return {"langkah": sum(s.langkah for s in segmen),
            "biaya": sum(s.biaya for s in segmen),
            "diperiksa": sum(s.diperiksa for s in segmen),
            "waktu_ms": sum(s.waktu_ms for s in segmen)}


def buktikan_perbedaan(grid, cfg, sistem, algoritma="astar"):
    """Jalankan dua skenario urgensi (config 'skenario') dan bandingkan hasilnya."""
    keluaran = {}
    for nama, ubah in cfg["skenario"].items():
        urutan = tentukan_urutan(grid, cfg, sistem, ubah)
        segmen = jalankan_rute(grid, cfg, urutan, algoritma)
        jalur = [p for s in segmen for p in s.jalur]
        keluaran[nama] = {"ubah": ubah, "urutan": [u["id"] for u in urutan],
                          "detail": urutan, "segmen": segmen, "jalur": jalur, **ringkas(segmen)}
    return keluaran
