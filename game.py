"""Mini game RPG Top-Down Pixel Art: adu skor melawan agen A* + fuzzy (urgensi 0-100 + RTB). Jalankan: python game.py"""
from collections import deque
import os
import pygame

from fuzzy_prio import SistemPrioritas, jalankan_rute, ringkas, tentukan_urutan
from search import astar, bfs, muat_config

S = 32  # ukuran tile piksel
PANEL_W = 390
ASSET_DIR = os.path.join(os.path.dirname(__file__), "assets")

# Palet RPG Top-Down (kayu, rumput, tanah, air/bahaya)
BG_WOOD = (46, 31, 22)
CARD_BG = (66, 45, 32)
CARD_BORDER = (168, 126, 78)
TEXT_LIGHT = (252, 245, 228)
TEXT_DIM = (206, 186, 152)
ACCENT_GOLD = (250, 204, 21)
ACCENT_CYAN = (56, 189, 248)
ACCENT_VIOLET = (192, 132, 252)
ACCENT_MINT = (74, 222, 128)
ACCENT_CORAL = (248, 113, 113)

ARAH = {
    pygame.K_UP: (-1, 0),
    pygame.K_DOWN: (1, 0),
    pygame.K_LEFT: (0, -1),
    pygame.K_RIGHT: (0, 1),
}


def _build_surface_tile(nilai):
    surf = pygame.Surface((S, S))
    if nilai == 0:
        surf.fill((56, 116, 62))
        pygame.draw.rect(surf, (82, 92, 102), (0, 0, S, 8))
        pygame.draw.circle(surf, (38, 110, 56), (16, 18), 11)
        pygame.draw.rect(surf, (96, 60, 34), (13, 22, 6, 10))
    elif nilai == 1:
        surf.fill((112, 198, 86))
        pygame.draw.rect(surf, (94, 178, 74), (0, 0, S, S), width=1)
    elif nilai == 3:
        surf.fill((214, 168, 98))
        pygame.draw.rect(surf, (186, 138, 72), (0, 0, S, S), width=1)
    else:
        surf.fill((58, 144, 212))
        pygame.draw.rect(surf, (42, 114, 176), (0, 0, S, S), width=1)
    return surf


def _build_moto_sprite():
    """Fallback sprite motor kurir top-down (menghadap atas = 0 deg)."""
    surf = pygame.Surface((S, S), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, 90), (6, 24, 20, 7))
    pygame.draw.rect(surf, (28, 28, 32), (12, 22, 8, 7), border_radius=2)
    pygame.draw.rect(surf, (28, 28, 32), (13, 3, 6, 7), border_radius=2)
    pygame.draw.rect(surf, (245, 158, 11), (9, 17, 14, 8), border_radius=2)
    pygame.draw.rect(surf, (239, 68, 68), (11, 8, 10, 11), border_radius=3)
    pygame.draw.circle(surf, (254, 242, 242), (16, 14), 5)
    pygame.draw.line(surf, (203, 213, 225), (7, 10), (25, 10), width=2)
    pygame.draw.rect(surf, (254, 240, 138), (14, 5, 4, 3))
    return surf


def _load_tile(filename, fallback_val):
    path = os.path.join(ASSET_DIR, filename)
    if os.path.exists(path):
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.smoothscale(img, (S, S))
    return _build_surface_tile(fallback_val)


def _load_moto_sprite():
    path = os.path.join(ASSET_DIR, "bot_moto.png")
    if os.path.exists(path):
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.smoothscale(img, (S, S))
    return _build_moto_sprite()


def _deteksi_maks_fuzzy_urgensi(fuzzy_cfg):
    """Deteksi batas atas semesta urgensi di konfigurasi fuzzy (10 atau 100)."""
    maks = 10.0
    if isinstance(fuzzy_cfg, dict):
        urg_cfg = fuzzy_cfg.get("urgensi") or fuzzy_cfg.get("inputs", {}).get("urgensi")
        if isinstance(urg_cfg, dict):
            kandidat = []
            for v in urg_cfg.values():
                if isinstance(v, (list, tuple)):
                    kandidat.extend(x for x in v if isinstance(x, (int, float)))
                elif isinstance(v, (int, float)):
                    kandidat.append(v)
            if kandidat and max(kandidat) > 10:
                maks = 100.0
    return maks


def _sudut_dari_langkah(prev_pos, next_pos):
    if prev_pos == next_pos:
        return None
    dr = next_pos[0] - prev_pos[0]
    dc = next_pos[1] - prev_pos[1]
    if dr < 0:
        return 0
    if dr > 0:
        return 180
    if dc > 0:
        return -90
    return 90


class Game:
    def __init__(self, cfg=None, grid=None):
        if cfg is None:
            cfg, grid = muat_config()
        self.cfg, self.grid = cfg, grid
        self.sistem = SistemPrioritas(cfg["fuzzy"])
        self.maks_fuzzy_urg = _deteksi_maks_fuzzy_urgensi(cfg.get("fuzzy", {}))

        raw_urg = [t["urgensi"] for t in cfg["goals"]]
        skala_awal = 10 if (raw_urg and max(raw_urg) <= 10) else 1
        self.urgensi = {
            t["id"]: int(max(0, min(100, round(t["urgensi"] * skala_awal))))
            for t in cfg["goals"]
        }

        self.pilih = cfg["goals"][0]["id"]
        self.slider_rects = {}
        self.dragging_gid = None
        self.strict_urgensi = True
        self._load_sprites()
        self.reset()

    def _urgensi_untuk_fuzzy(self):
        faktor = self.maks_fuzzy_urg / 100.0
        return {gid: val * faktor for gid, val in self.urgensi.items()}

    def _load_sprites(self):
        self.tiles = {
            0: _load_tile("tile_wall.png", 0),
            1: _load_tile("tile_grass.png", 1),
            3: _load_tile("tile_dirt.png", 3),
            5: _load_tile("tile_water.png", 5),
        }
        self.hero_img = _load_tile("hero.png", 1)
        self.bot_moto_base = _load_moto_sprite()
        self.goal_img = _load_tile("goal.png", 1)
        self.goal_active_img = _load_tile("goal_active.png", 1)

    def _cari_start_valid(self):
        start = tuple(self.cfg["start"])
        if self.grid.bisa_dilalui(start):
            return start

        q = deque([start])
        seen = {start}
        while q:
            cur = q.popleft()
            if self.grid.bisa_dilalui(cur):
                return cur
            r, c = cur
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if 0 <= nxt[0] < self.grid.tinggi and 0 <= nxt[1] < self.grid.lebar and nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        return (0, 0)

    def _hitung_urutan_lengkap(self, posisi_awal, kandidat_goals):
        sisa_lokal = {t["id"]: t for t in kandidat_goals}
        pos_sekarang = posisi_awal
        hasil = []
        urg_fuzzy = self._urgensi_untuk_fuzzy()

        while sisa_lokal:
            if self.strict_urgensi:
                terpilih = max(
                    sisa_lokal.values(),
                    key=lambda t: (
                        self.urgensi.get(t["id"], 0),
                        -astar(self.grid, pos_sekarang, tuple(t["posisi"])).biaya,
                    ),
                )
            else:
                cfg_step = {
                    **self.cfg,
                    "start": pos_sekarang,
                    "goals": list(sisa_lokal.values()),
                }
                terpilih = tentukan_urutan(self.grid, cfg_step, self.sistem, urg_fuzzy)[0]

            hasil.append(terpilih)
            gid = terpilih["id"]
            koordinat = (
                terpilih.get("posisi")
                or terpilih.get("pos")
                or sisa_lokal[gid].get("posisi")
                or sisa_lokal[gid].get("pos")
            )
            pos_sekarang = tuple(koordinat)
            del sisa_lokal[gid]

        return hasil

    def reset(self):
        self.start_pos = self._cari_start_valid()
        self.pos = self.start_pos
        self.bot_pos = self.start_pos
        self.bot_angle = 0
        self.pulang_selesai = False
        self.pulang_selesai_bot = False
        self.sisa = {t["id"]: tuple(t["posisi"]) for t in self.cfg["goals"]}
        self.biaya = self.bonus = self.langkah = 0
        self.biaya_bot = self.bonus_bot = self.langkah_bot = 0
        self.auto = self.lihat_a = self.lihat_b = False
        self.jejak = [self.pos]
        self.jejak_bot = [self.bot_pos]
        self.slider_rects = {}
        self.dragging_gid = None

        urutan = self._hitung_urutan_lengkap(self.pos, self.cfg["goals"])
        agen = ringkas(jalankan_rute(self.grid, self.cfg, urutan, "astar"))
        self.skor_agen = 100 * len(urutan) - 2 * agen["biaya"]
        self.cari_target()

    def cari_target(self):
        self.target = None
        self.rencana_rute = []
        if self.sisa:
            kandidat = [t for t in self.cfg["goals"] if t["id"] in self.sisa]
            pos_acuan = self.bot_pos if self.auto else self.pos
            self.rencana_rute = self._hitung_urutan_lengkap(pos_acuan, kandidat)
            self.target = self.rencana_rute[0]
        else:
            pos_acuan = self.bot_pos if self.auto else self.pos
            if pos_acuan != self.start_pos:
                self.target = {
                    "id": "HOME",
                    "nama": "Titik Awal",
                    "posisi": self.start_pos,
                    "prioritas": 0.0,
                }

    @property
    def skor(self):
        return self.bonus - 2 * self.biaya

    @property
    def skor_bot_jalan(self):
        return self.bonus_bot - 2 * self.biaya_bot

    def antar(self, gid):
        self.bonus += 100 if self.target and gid == self.target["id"] else 30
        del self.sisa[gid]
        self.cari_target()

    def pindah(self, q):
        if not self.grid.bisa_dilalui(q):
            return
        if not self.sisa and self.pulang_selesai:
            return
        self.pos = q
        self.langkah += 1
        self.biaya += self.grid.biaya(q)
        self.jejak.append(q)
        if self.sisa:
            if self.target and q == self.sisa.get(self.target["id"]):
                self.antar(self.target["id"])
            else:
                self.cari_target()
        elif q == self.start_pos:
            self.pulang_selesai = True
            self.cari_target()

    def _gerakkan_bot_ke(self, next_pos):
        sudut = _sudut_dari_langkah(self.bot_pos, next_pos)
        if sudut is not None:
            self.bot_angle = sudut
        self.bot_pos = next_pos
        self.langkah_bot += 1
        self.biaya_bot += self.grid.biaya(self.bot_pos)
        self.jejak_bot.append(self.bot_pos)

    def langkah_agen(self):
        if self.sisa:
            kandidat = [t for t in self.cfg["goals"] if t["id"] in self.sisa]
            rute_bot = self._hitung_urutan_lengkap(self.bot_pos, kandidat)
            self.rencana_rute = rute_bot
            target_bot = rute_bot[0]
            self.target = target_bot
            tuju = self.sisa[target_bot["id"]]
            jalur = astar(self.grid, self.bot_pos, tuju).jalur

            if len(jalur) > 1:
                self._gerakkan_bot_ke(jalur[1])
                if self.bot_pos == tuju:
                    self.bonus_bot += 100
                    del self.sisa[target_bot["id"]]
                    self.cari_target()
            return

        if self.bot_pos != self.start_pos:
            jalur_pulang = astar(self.grid, self.bot_pos, self.start_pos).jalur
            if len(jalur_pulang) > 1:
                self._gerakkan_bot_ke(jalur_pulang[1])
            if self.bot_pos == self.start_pos:
                self.pulang_selesai_bot = True
                self.auto = False
                self.cari_target()
        else:
            self.pulang_selesai_bot = True
            self.auto = False
            self.cari_target()

    def _set_urgensi_dari_mouse(self, gid, mouse_x):
        rect = self.slider_rects.get(gid)
        if not rect or rect.width <= 0:
            return
        rasio = (mouse_x - rect.x) / rect.width
        nilai = int(round(max(0.0, min(1.0, rasio)) * 100))
        if self.urgensi.get(gid) != nilai:
            self.urgensi[gid] = nilai
            if self.langkah == 0 and self.langkah_bot == 0:
                self.reset()
            else:
                self.cari_target()

    def mouse_down(self, pos, button=1):
        if button != 1:
            return
        mx, my = pos
        for gid, rect in self.slider_rects.items():
            hit = rect.inflate(16, 12)
            if hit.collidepoint(mx, my):
                self.pilih = gid
                self.dragging_gid = gid
                self._set_urgensi_dari_mouse(gid, mx)
                return

    def mouse_move(self, pos):
        if self.dragging_gid:
            self._set_urgensi_dari_mouse(self.dragging_gid, pos[0])

    def mouse_up(self, button=1):
        if button == 1:
            self.dragging_gid = None

    def tombol(self, k, mod=0):
        if k == pygame.K_r:
            self.reset()
        elif k == pygame.K_u:
            self.strict_urgensi = not self.strict_urgensi
            if self.langkah == 0 and self.langkah_bot == 0:
                self.reset()
            else:
                self.cari_target()
        elif k == pygame.K_h:
            self.lihat_a = not self.lihat_a
        elif k == pygame.K_b:
            self.lihat_b = not self.lihat_b
        elif k == pygame.K_SPACE:
            self.auto = not self.auto
            self.cari_target()
        elif k in ARAH:
            self.pindah((self.pos[0] + ARAH[k][0], self.pos[1] + ARAH[k][1]))
        elif k == pygame.K_RETURN:
            for gid, p in list(self.sisa.items()):
                if p == self.pos:
                    self.antar(gid)
        elif pygame.K_1 <= k <= pygame.K_9 and k - pygame.K_1 < len(self.cfg["goals"]):
            self.pilih = self.cfg["goals"][k - pygame.K_1]["id"]
        elif k in (pygame.K_EQUALS, pygame.K_MINUS, pygame.K_KP_PLUS, pygame.K_KP_MINUS):
            step = 1 if (mod & pygame.KMOD_SHIFT) else 5
            d = step if k in (pygame.K_EQUALS, pygame.K_KP_PLUS) else -step
            self.urgensi[self.pilih] = max(0, min(100, self.urgensi[self.pilih] + d))
            if self.langkah == 0 and self.langkah_bot == 0:
                self.reset()
            else:
                self.cari_target()

    def _card(self, layar, x, y, w, h):
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(layar, CARD_BG, rect, border_radius=8)
        pygame.draw.rect(layar, CARD_BORDER, rect, width=2, border_radius=8)
        return rect

    def gambar(self, layar, font, font_bold, font_sm):
        def tengah(p):
            return (p[1] * S + S // 2, p[0] * S + S // 2)

        def teks(t, x, y, warna=TEXT_LIGHT, f=font):
            layar.blit(f.render(t, True, warna), (x, y))

        board_w = self.grid.lebar * S
        board_h = self.grid.tinggi * S
        layar.fill(BG_WOOD)

        for r, baris in enumerate(self.grid.sel):
            for c, v in enumerate(baris):
                layar.blit(self.tiles.get(v, self.tiles[5]), (c * S, r * S))

        if len(self.jejak) > 1:
            pygame.draw.lines(layar, (254, 249, 195), False, [tengah(p) for p in self.jejak], 2)

        if len(self.jejak_bot) > 1:
            pygame.draw.lines(layar, ACCENT_CORAL, False, [tengah(p) for p in self.jejak_bot], 2)

        if self.target:
            tuju = self.sisa.get(self.target["id"], self.start_pos)
            for lihat, fungsi, warna, tebal in (
                (self.lihat_b, bfs, ACCENT_CYAN, 5),
                (self.lihat_a, astar, ACCENT_VIOLET, 3),
            ):
                jalur = fungsi(self.grid, self.bot_pos if self.auto else self.pos, tuju).jalur
                if lihat and len(jalur) > 1:
                    pygame.draw.lines(layar, warna, False, [tengah(p) for p in jalur], tebal)

        if not self.sisa:
            sr, sc = self.start_pos
            pygame.draw.rect(layar, ACCENT_MINT, (sc * S + 4, sr * S + 4, S - 8, S - 8), width=3, border_radius=4)
            lbl_h = font_sm.render("HOME", True, (255, 255, 255))
            bg_h = pygame.Surface((lbl_h.get_width() + 6, lbl_h.get_height() + 2), pygame.SRCALPHA)
            bg_h.fill((22, 101, 52, 220))
            layar.blit(bg_h, (sc * S + S // 2 - bg_h.get_width() // 2, sr * S - 14))
            layar.blit(lbl_h, (sc * S + S // 2 - lbl_h.get_width() // 2 + 3, sr * S - 13))

        nomor_urutan = {t["id"]: idx + 1 for idx, t in enumerate(self.rencana_rute)}

        for gid, p in self.sisa.items():
            aktif = self.target is not None and gid == self.target["id"]
            r, c = p
            layar.blit(self.goal_active_img if aktif else self.goal_img, (c * S, r * S))
            no = nomor_urutan.get(gid, "?")
            lbl = font_sm.render(f"#{no} {gid}", True, (255, 255, 255))
            bg_lbl = pygame.Surface((lbl.get_width() + 6, lbl.get_height() + 2), pygame.SRCALPHA)
            bg_lbl.fill((180, 83, 9, 220) if aktif else (24, 24, 27, 190))
            layar.blit(bg_lbl, (c * S + S // 2 - bg_lbl.get_width() // 2, r * S - 6))
            layar.blit(lbl, (c * S + S // 2 - lbl.get_width() // 2 + 3, r * S - 5))

        pr, pc = self.pos
        px_c, py_c = pc * S + S // 2, pr * S + S // 2
        pygame.draw.circle(layar, ACCENT_CYAN, (px_c, py_c), S // 2 - 2, width=2)
        layar.blit(self.hero_img, (pc * S, pr * S))
        lbl_p = font_sm.render("YOU", True, (255, 255, 255))
        bg_p = pygame.Surface((lbl_p.get_width() + 6, lbl_p.get_height() + 2), pygame.SRCALPHA)
        bg_p.fill((29, 78, 216, 220))
        layar.blit(bg_p, (px_c - bg_p.get_width() // 2, pr * S - 14))
        layar.blit(lbl_p, (px_c - lbl_p.get_width() // 2 + 3, pr * S - 13))

        br, bc = self.bot_pos
        bx, by = bc * S + S // 2, br * S + S // 2
        pygame.draw.circle(layar, ACCENT_CORAL, (bx, by), S // 2 - 2, width=2)
        moto_rot = pygame.transform.rotate(self.bot_moto_base, self.bot_angle)
        moto_rect = moto_rot.get_rect(center=(bx, by))
        layar.blit(moto_rot, moto_rect.topleft)
        lbl_b = font_sm.render("BOT", True, (255, 255, 255))
        bg_b = pygame.Surface((lbl_b.get_width() + 6, lbl_b.get_height() + 2), pygame.SRCALPHA)
        bg_b.fill((185, 28, 28, 220))
        layar.blit(bg_b, (bx - bg_b.get_width() // 2, br * S - 14))
        layar.blit(lbl_b, (bx - lbl_b.get_width() // 2 + 3, br * S - 13))

        px = board_w + 12
        pw = PANEL_W - 24

        self._card(layar, px, 10, pw, 98)
        teks("RPG GRID QUEST", px + 14, 16, ACCENT_GOLD, font_sm)
        teks(f"Skor Kamu: {self.skor}", px + 14, 34, TEXT_LIGHT, font_bold)
        teks(f"Target A*: {self.skor_agen}", px + 190, 38, ACCENT_VIOLET, font_sm)
        teks(f"Skor BOT: {self.skor_bot_jalan} (L:{self.langkah_bot})", px + 14, 58, ACCENT_CORAL, font_sm)
        teks(f"Biaya: {self.biaya}  |  Langkah: {self.langkah}", px + 14, 80, TEXT_DIM, font_sm)
        mode_txt = "AUTO" if self.auto else "MANUAL"
        pygame.draw.rect(
            layar,
            (22, 101, 52) if self.auto else (92, 60, 36),
            pygame.Rect(px + pw - 86, 75, 72, 23),
            border_radius=5,
        )
        teks(mode_txt, px + pw - 74, 79, ACCENT_MINT if self.auto else TEXT_DIM, font_sm)

        nama_tujuan = {t["id"]: t.get("nama", t["id"]) for t in self.cfg["goals"]}

        self._card(layar, px, 116, pw, 68)
        if self.target and self.target["id"] == "HOME":
            teks("Kembali ke Titik Awal (HOME)", px + 14, 125, ACCENT_CYAN, font_sm)
            teks("Urutan: ... > SELESAI > HOME", px + 14, 148, ACCENT_MINT, font_sm)
        elif self.target:
            tid = self.target["id"]
            tnama = self.target.get("nama") or nama_tujuan.get(tid, tid)
            urg_t = self.urgensi.get(tid, 0)
            mode_label = "URG-FIRST" if self.strict_urgensi else "FUZZY"
            teks(
                f"Prioritas #1: {tid} — {tnama} (urg {urg_t}, {mode_label})",
                px + 14,
                125,
                ACCENT_GOLD,
                font_sm,
            )
            rute_str = " > ".join(t["id"] for t in self.rencana_rute) + " > HOME"
            teks(f"Urutan: {rute_str}", px + 14, 148, ACCENT_MINT, font_sm)
        else:
            menang = self.skor > self.skor_agen
            seri = self.skor == self.skor_agen
            status = "MENANG!" if menang else ("SERI!" if seri else "Agen A* unggul")
            warna_s = ACCENT_MINT if menang else (ACCENT_GOLD if seri else ACCENT_CORAL)
            teks(f"Paket & Pulang Selesai — {status}", px + 14, 138, warna_s, font_bold)

        goals_h = 32 + 23 * len(self.cfg["goals"])
        self._card(layar, px, 192, pw, goals_h)
        teks("Urgensi [0-100] (Geser bar / 1-9, +/-5)", px + 14, 199, TEXT_DIM, font_sm)
        self.slider_rects = {}
        for i, t in enumerate(self.cfg["goals"]):
            gid = t["id"]
            y_row = 221 + 23 * i
            if gid == self.pilih:
                pygame.draw.rect(layar, (112, 76, 44), pygame.Rect(px + 8, y_row - 2, pw - 16, 20), border_radius=5)

            urg_val = self.urgensi[gid]
            selesai = gid not in self.sisa
            urutan_ke = f"#{nomor_urutan[gid]}" if gid in nomor_urutan else "OK"
            warna_row = ACCENT_GOLD if gid == self.pilih else (TEXT_DIM if selesai else TEXT_LIGHT)

            teks(f"{i + 1}. {gid} ({t.get('nama', gid)[:10]})", px + 14, y_row, warna_row, font_sm)

            bar_x, bar_w = px + 178, 86
            bar_rect = pygame.Rect(bar_x, y_row + 4, bar_w, 10)
            self.slider_rects[gid] = bar_rect

            pygame.draw.rect(layar, (40, 27, 19), bar_rect, border_radius=4)
            fill_w = int(bar_w * (urg_val / 100.0))
            bar_col = ACCENT_CORAL if urg_val >= 75 else (ACCENT_GOLD if urg_val >= 40 else ACCENT_CYAN)
            if fill_w > 0:
                pygame.draw.rect(layar, bar_col, pygame.Rect(bar_x, y_row + 4, fill_w, 10), border_radius=4)

            knob_x = bar_x + fill_w
            knob_col = (255, 255, 255) if self.dragging_gid == gid else ACCENT_GOLD
            pygame.draw.circle(layar, knob_col, (knob_x, y_row + 9), 6)
            pygame.draw.circle(layar, (46, 31, 22), (knob_x, y_row + 9), 6, width=1)

            teks(f"{urg_val:3d} [{urutan_ke}]", px + 272, y_row, warna_row, font_sm)

        ctrl_y = 192 + goals_h + 8
        ctrl_h = max(132, board_h - ctrl_y - 10)
        self._card(layar, px, ctrl_y, pw, ctrl_h)
        bantuan = [
            ("Panah", "Gerak YOU (manual)", TEXT_LIGHT),
            ("SPASI", f"Auto BOT A* ({'ON' if self.auto else 'OFF'})", ACCENT_MINT if self.auto else TEXT_DIM),
            ("U", f"Mode: {'URG-FIRST' if self.strict_urgensi else 'FUZZY'}", ACCENT_GOLD),
            ("H / B", f"A* ({'ON' if self.lihat_a else 'OFF'}) / BFS ({'ON' if self.lihat_b else 'OFF'})", ACCENT_VIOLET),
            ("Mouse/+-", "Geser bar 0-100 (±5 / Shift ±1)", ACCENT_GOLD),
            ("ENTER / R", "Antar manual / Reset", TEXT_DIM),
        ]
        for i, (kunci, ket, wk) in enumerate(bantuan):
            yy = ctrl_y + 10 + 21 * i
            if yy + 18 > ctrl_y + ctrl_h:
                break
            teks(kunci, px + 14, yy, wk, font_sm)
            teks(ket, px + 105, yy, TEXT_DIM, font_sm)


def main(cfg=None, grid=None):
    pygame.init()
    try:
        game = Game(cfg, grid)
        w = game.grid.lebar * S + PANEL_W
        h = max(game.grid.tinggi * S, 640)
        layar = pygame.display.set_mode((w, h))
        pygame.display.set_caption("RPG Grid Quest — A* + BFS + Fuzzy (Urgensi 0-100 + RTB)")
        font = pygame.font.SysFont("arial", 16)
        font_bold = pygame.font.SysFont("arial", 18, bold=True)
        font_sm = pygame.font.SysFont("arial", 13)
        jam, hitung = pygame.time.Clock(), 0
        pygame.key.set_repeat(200, 100)
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                    return
                if e.type == pygame.MOUSEBUTTONDOWN:
                    game.mouse_down(e.pos, e.button)
                elif e.type == pygame.MOUSEMOTION:
                    game.mouse_move(e.pos)
                elif e.type == pygame.MOUSEBUTTONUP:
                    game.mouse_up(e.button)
                elif e.type == pygame.KEYDOWN:
                    game.tombol(e.key, e.mod)
            hitung += 1
            if game.auto and hitung % 4 == 0:
                game.langkah_agen()
            game.gambar(layar, font, font_bold, font_sm)
            pygame.display.flip()
            jam.tick(30)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()