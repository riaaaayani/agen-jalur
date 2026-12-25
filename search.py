"""Lingkungan grid, pemuatan konfigurasi, serta BFS dan A* (ditulis sendiri)."""
import heapq
import json
import time
from collections import deque
from dataclasses import dataclass


class Grid:
    """Grid 4 arah. Nilai sel = biaya untuk MASUK ke sel itu; 0 = rintangan."""

    def __init__(self, baris_teks):
        if len({len(b) for b in baris_teks}) != 1:
            raise ValueError("Semua baris grid harus sama panjang")
        self.sel = [[int(ch) for ch in b] for b in baris_teks]
        self.tinggi, self.lebar = len(self.sel), len(self.sel[0])
        if self.tinggi < 15 or self.lebar < 15:
            raise ValueError("Grid minimal 15x15")

    def biaya(self, p):
        return self.sel[p[0]][p[1]]

    def bisa_dilalui(self, p):
        r, c = p
        return 0 <= r < self.tinggi and 0 <= c < self.lebar and self.sel[r][c] > 0

    def tetangga(self, p):
        r, c = p
        for q in ((r - 1, c), (r, c + 1), (r + 1, c), (r, c - 1)):  # atas, kanan, bawah, kiri
            if self.bisa_dilalui(q):
                yield q

    @property
    def biaya_min(self):
        return min(v for baris in self.sel for v in baris if v > 0)

    def total_biaya(self, jalur):
        return sum(self.biaya(p) for p in jalur[1:])


@dataclass
class Hasil:
    algoritma: str
    jalur: list           # kosong jika tujuan tidak terjangkau
    langkah: int
    biaya: int
    diperiksa: int
    waktu_ms: float

    @property
    def ditemukan(self):
        return bool(self.jalur)


def _susun_jalur(induk, tujuan):
    jalur = [tujuan]
    while induk[jalur[-1]] is not None:
        jalur.append(induk[jalur[-1]])
    return jalur[::-1]


def _hasil(nama, grid, jalur, diperiksa, mulai):
    waktu = (time.perf_counter() - mulai) * 1000
    return Hasil(nama, jalur, max(len(jalur) - 1, 0),
                 grid.total_biaya(jalur) if jalur else 0, diperiksa, waktu)


def bfs(grid, awal, tujuan):
    """BFS: antrean FIFO. Optimal dalam jumlah langkah, mengabaikan biaya."""
    t0 = time.perf_counter()
    antrean = deque([awal])
    induk = {awal: None}
    diperiksa = 0
    while antrean:
        u = antrean.popleft()
        diperiksa += 1
        if u == tujuan:
            return _hasil("BFS", grid, _susun_jalur(induk, u), diperiksa, t0)
        for v in grid.tetangga(u):
            if v not in induk:
                induk[v] = u
                antrean.append(v)
    return _hasil("BFS", grid, [], diperiksa, t0)


def heuristik(a, b, biaya_min):
    """Jarak Manhattan x biaya langkah terkecil (admissible dan konsisten)."""
    return (abs(a[0] - b[0]) + abs(a[1] - b[1])) * biaya_min


def astar(grid, awal, tujuan):
    """A*: antrean prioritas berdasarkan f(n) = g(n) + h(n)."""
    t0 = time.perf_counter()
    c_min = grid.biaya_min
    h0 = heuristik(awal, tujuan, c_min)
    buka = [(h0, h0, awal)]          # (f, h, simpul); h sebagai pemecah seri
    g = {awal: 0}
    induk = {awal: None}
    tutup = set()
    while buka:
        _, _, u = heapq.heappop(buka)
        if u in tutup:               # entri lama yang sudah usang
            continue
        tutup.add(u)
        if u == tujuan:
            return _hasil("A*", grid, _susun_jalur(induk, u), len(tutup), t0)
        for v in grid.tetangga(u):
            g_baru = g[u] + grid.biaya(v)
            if v not in tutup and g_baru < g.get(v, float("inf")):
                g[v] = g_baru
                induk[v] = u
                h = heuristik(v, tujuan, c_min)
                heapq.heappush(buka, (g_baru + h, h, v))
    return _hasil("A*", grid, [], len(tutup), t0)


ALGORITMA = {"bfs": bfs, "astar": astar}


def validasi(cfg):
    grid = Grid(cfg["grid"])
    if len(cfg["goals"]) < 5:
        raise ValueError("Minimal 5 titik tujuan")
    awal = tuple(cfg["start"])
    for nama, p in [("start", awal)] + [(t["id"], tuple(t["posisi"])) for t in cfg["goals"]]:
        if not grid.bisa_dilalui(p):
            raise ValueError(f"{nama} {p} berada di rintangan atau di luar peta")
        if not bfs(grid, awal, p).ditemukan:
            raise ValueError(f"{nama} {p} tidak terjangkau dari start")
    return grid


def muat_config(path="config.json"):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg, validasi(cfg)
