# Datei: game_circuit_stack.py
# Version: 1.0.2
# VisionPi2000 - Circuit Stack (Cyber-Circuit Design, 21-Node-Pyramide mit Kaskaden-Bonus, Static-Layer-Compositing & LRU-Caching)

import pygame
import math
import os
import random
from collections import OrderedDict

VERSION = "1.0.2"
GAMES = ["Circuit Stack"]
OPTIONS = [
    "Standard (7 Runden)",
    "Blitz (5 Runden)",
    "Marathon (10 Runden)"
]

PLAYER_COLORS = [
    (255, 0, 90),     # Spieler 1: Raspberry Pink
    (0, 180, 255),    # Spieler 2: Blueberry Cyan
    (235, 245, 255),  # Spieler 3: Snowberry White-Blue
    (255, 45, 45),    # Spieler 4: Strawberry Red
    (160, 50, 255),   # Spieler 5: Dewberry Purple
    (220, 0, 70),     # Spieler 6: Cherry
    (70, 100, 255),   # Spieler 7: Huckleberry Blue
    (210, 0, 180)     # Spieler 8: Mulberry Magenta
]
BERRY_COLOR = (255, 215, 0)     # Gold für Bullseye-Berry

PARTICLE_RADII = (4, 6, 8, 10)

if not hasattr(pygame, "_vp2000_cache"):
    pygame._vp2000_cache = {}
_ASSET_CACHE = pygame._vp2000_cache
_frame_cache = OrderedDict()
_node_cache = OrderedDict()
_particle_cache = OrderedDict()
_text_cache = OrderedDict()
_overlay_cache = OrderedDict()
_banner_cache = OrderedDict()


def _lru_get(cache, key):
    val = cache.get(key)
    if val is not None:
        cache.move_to_end(key)
    return val


def _lru_put(cache, key, val, max_items):
    cache[key] = val
    cache.move_to_end(key)
    while len(cache) > max_items:
        cache.popitem(last=False)
    return val


def _to_display_alpha(surf):
    try:
        if pygame.display.get_surface() is not None:
            return surf.convert_alpha()
    except Exception:
        pass
    return surf


def _to_display_opaque(surf):
    try:
        if pygame.display.get_surface() is not None:
            return surf.convert()
    except Exception:
        pass
    return surf


def _get_cyber_frame_surface(w, h, cut=22):
    key = ("cyber_frame_v2", w, h, cut)
    panel_surf = _lru_get(_frame_cache, key)
    if panel_surf is None:
        NEON_GREEN = (0, 255, 157)
        NEON_CYAN = (0, 216, 255)
        NEON_RED = (255, 56, 76)
        GOLD_TRACE = (180, 140, 40)
        PANEL_BG = (8, 20, 32, 225)

        panel_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        r = w - 2
        b = h - 2
        pts_local = [
            (cut, 1), (r - cut, 1), (r, cut), (r, b - cut),
            (r - cut, b), (cut, b), (1, b - cut), (1, cut)
        ]
        pygame.draw.polygon(panel_surf, PANEL_BG, pts_local)

        traces = [
            [(cut + 20, 14), (cut + 90, 14), (cut + 110, 34)],
            [(r - cut - 20, 14), (r - cut - 90, 14), (r - cut - 110, 34)],
            [(cut + 20, b - 14), (cut + 90, b - 14), (cut + 110, b - 34)],
            [(r - cut - 20, b - 14), (r - cut - 90, b - 14), (r - cut - 110, b - 34)]
        ]
        for tr in traces:
            pygame.draw.lines(panel_surf, (20, 65, 60, 160), False, tr, 2)
            pygame.draw.circle(panel_surf, (0, 255, 157, 160), tr[-1], 4, 1)

        pygame.draw.polygon(panel_surf, (0, 110, 75), pts_local, 6)
        pygame.draw.polygon(panel_surf, NEON_GREEN, pts_local, 2)

        c_len = int(h * 0.22)
        pygame.draw.line(panel_surf, NEON_RED, (1, cut), (cut, 1), 4)
        pygame.draw.line(panel_surf, NEON_RED, (1, b - cut), (cut, b), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (2, cut + 12), (2, cut + c_len), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (2, b - cut - 12), (2, b - cut - c_len), 4)

        pygame.draw.line(panel_surf, NEON_RED, (r - cut, 1), (r, cut), 4)
        pygame.draw.line(panel_surf, NEON_RED, (r - cut, b), (r, b - cut), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (r - 1, cut + 12), (r - 1, cut + c_len), 4)
        pygame.draw.line(panel_surf, NEON_CYAN, (r - 1, b - cut - 12), (r - 1, b - cut - c_len), 4)

        for cx, cy in [(cut + 10, 8), (r - cut - 10, 8), (cut + 10, b - 8), (r - cut - 10, b - 8)]:
            pygame.draw.circle(panel_surf, GOLD_TRACE, (cx, cy), 4)

        panel_surf = _to_display_alpha(panel_surf)
        _lru_put(_frame_cache, key, panel_surf, 96)
    return panel_surf


def draw_cyber_frame(surface, x, y, w, h, cut=22):
    surface.blit(_get_cyber_frame_surface(w, h, cut=cut), (x, y))


def _get_cyber_player_card_surface(w, h, p_col, is_act, cut=12, div_ratio=0.34):
    key = ("cyber_card_cs", w, h, p_col, is_act, cut, div_ratio)
    card_surf = _lru_get(_frame_cache, key)
    if card_surf is None:
        card_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        bg_col = (18, 42, 62, 235) if is_act else (8, 20, 32, 220)

        r = w - 3
        b = h - 3
        pts = [
            (cut, 2), (r - cut, 2), (r, cut), (r, b - cut),
            (r - cut, b), (cut, b), (2, b - cut), (2, cut)
        ]
        pygame.draw.polygon(card_surf, bg_col, pts)

        if is_act:
            glow_col = (p_col[0], p_col[1], p_col[2], 95)
            pygame.draw.polygon(card_surf, glow_col, pts, 7)

        pygame.draw.polygon(card_surf, p_col, pts, 4 if is_act else 3)

        if div_ratio > 0:
            div_y = int(h * div_ratio)
            line_col = p_col if is_act else (p_col[0] // 2, p_col[1] // 2, p_col[2] // 2, 200)
            pygame.draw.line(card_surf, line_col, (10, div_y), (w - 10, div_y), 2)

        dot_col = (255, 205, 45) if is_act else (140, 115, 40)
        for cx, cy in [(cut + 5, 7), (r - cut - 5, 7), (cut + 5, b - 5), (r - cut - 5, b - 5)]:
            pygame.draw.circle(card_surf, dot_col, (cx, cy), 3)

        card_surf = _to_display_alpha(card_surf)
        _lru_put(_frame_cache, key, card_surf, 96)
    return card_surf


def draw_cyber_player_card(surface, x, y, w, h, p_col, is_act, cut=12, div_ratio=0.34):
    surface.blit(_get_cyber_player_card_surface(w, h, p_col, is_act, cut=cut, div_ratio=div_ratio), (x, y))


def draw_undo_redo_bar(surface, sw, sh, undo_cnt, redo_cnt, bar_font, mid_font):
    """3-Spalten-Wurfkorrektur-Leiste exakt über den Automaten-Tastern ROT (links) & GRAU (rechts)."""
    cw = int(sw * 0.28)
    pad = int(sw * 0.03)
    sx = (sw - (3 * cw + 2 * pad)) // 2
    bar_y = int(sh * 0.916)
    bar_h = int(sh * 0.068)
    cut = max(8, min(14, bar_h // 4))

    def _get_bar_box(kind, is_active):
        key = ("undo_bar_box", kind, cw, bar_h, is_active, cut)
        box = _lru_get(_frame_cache, key)
        if box is None:
            box = pygame.Surface((cw, bar_h), pygame.SRCALPHA)
            r = cw - 3
            b = bar_h - 3
            pts = [
                (cut, 2), (r - cut, 2), (r, cut), (r, b - cut),
                (r - cut, b), (cut, b), (2, b - cut), (2, cut)
            ]
            if kind == "red":
                if is_active:
                    fill_c, edge_c, glow_c, acc_c = (150, 18, 32, 235), (255, 72, 90), (255, 45, 65, 95), (255, 125, 138)
                else:
                    fill_c, edge_c, glow_c, acc_c = (46, 14, 20, 180), (125, 42, 52), None, None
            else:
                if is_active:
                    fill_c, edge_c, glow_c, acc_c = (78, 88, 100, 235), (198, 210, 224), (165, 180, 198, 85), (215, 225, 236)
                else:
                    fill_c, edge_c, glow_c, acc_c = (28, 34, 42, 180), (88, 98, 112), None, None
            pygame.draw.polygon(box, fill_c, pts)
            if glow_c is not None:
                pygame.draw.polygon(box, glow_c, pts, 7)
            pygame.draw.polygon(box, edge_c, pts, 3 if is_active else 2)
            if acc_c is not None:
                pygame.draw.rect(box, acc_c, (cut + 12, bar_h - 6, max(10, cw - 2 * (cut + 12)), 3), border_radius=2)
            box = _to_display_alpha(box)
            _lru_put(_frame_cache, key, box, 96)
        return box

    cy = bar_y + bar_h // 2
    max_tw = cw - 24

    u_act = (undo_cnt > 0)
    surface.blit(_get_bar_box("red", u_act), (sx, bar_y))
    s_u = _render_text_cached(bar_font, f"◀  WURF ZURÜCK ({undo_cnt}/3)", (255, 255, 255) if u_act else (175, 120, 128), max_width=max_tw)
    surface.blit(s_u, (sx + (cw - s_u.get_width()) // 2, cy - s_u.get_height() // 2 - (1 if u_act else 0)))

    mid_cx = sx + cw + pad + cw // 2
    s_m = _render_text_cached(mid_font, "3er-Kombi: Menü / Abbruch", (135, 160, 180), max_width=max_tw)
    surface.blit(s_m, (mid_cx - s_m.get_width() // 2, cy - s_m.get_height() // 2))

    r_act = (redo_cnt > 0)
    rx = sx + 2 * (cw + pad)
    surface.blit(_get_bar_box("grey", r_act), (rx, bar_y))
    s_r = _render_text_cached(bar_font, f"WURF VOR ({redo_cnt})  ▶", (255, 255, 255) if r_act else (140, 152, 166), max_width=max_tw)
    surface.blit(s_r, (rx + (cw - s_r.get_width()) // 2, cy - s_r.get_height() // 2 - (1 if r_act else 0)))


def _get_cached_sound(path):
    key = f"snd_{path}"
    if key not in _ASSET_CACHE:
        if os.path.exists(path):
            try:
                _ASSET_CACHE[key] = pygame.mixer.Sound(path)
            except Exception:
                _ASSET_CACHE[key] = None
        else:
            _ASSET_CACHE[key] = None
    return _ASSET_CACHE[key]


def _get_cached_font(size):
    key = f"font_{size}"
    if key not in _ASSET_CACHE:
        _ASSET_CACHE[key] = pygame.font.SysFont("arial", size, bold=True)
    return _ASSET_CACHE[key]


def _render_text_cached(font, text, color, max_width=None):
    key = (id(font), text, color, max_width)
    surf = _lru_get(_text_cache, key)
    if surf is None:
        surf = font.render(text, True, color)
        if max_width is not None and surf.get_width() > max_width:
            new_h = max(12, int(surf.get_height() * (max_width / float(surf.get_width()))))
            surf = pygame.transform.smoothscale(surf, (max_width, new_h))
        surf = _to_display_alpha(surf)
        _lru_put(_text_cache, key, surf, 240)
    return surf


def _get_cached_banner(font, text, color):
    key = (id(font), text, color)
    surf = _lru_get(_banner_cache, key)
    if surf is None:
        txt_surf = _render_text_cached(font, text, color)
        bw = txt_surf.get_width() + 40
        bh = txt_surf.get_height() + 16
        surf = pygame.Surface((bw, bh), pygame.SRCALPHA)
        pygame.draw.rect(surf, (0, 0, 0, 235), (0, 0, bw, bh), border_radius=12)
        pygame.draw.rect(surf, color, (0, 0, bw, bh), 3, border_radius=12)
        surf.blit(txt_surf, (20, 8))
        surf = _to_display_alpha(surf)
        _lru_put(_banner_cache, key, surf, 64)
    return surf


def _get_cached_overlay(sw, sh, alpha):
    key = (sw, sh, alpha)
    surf = _lru_get(_overlay_cache, key)
    if surf is None:
        surf = pygame.Surface((sw, sh))
        surf.fill((4, 10, 18))
        surf = _to_display_opaque(surf)
        surf.set_alpha(alpha)
        _lru_put(_overlay_cache, key, surf, 4)
    return surf


def _get_particle_surface(color, radius):
    key = (color, radius)
    surf = _lru_get(_particle_cache, key)
    if surf is None:
        d = radius * 2 + 2
        surf = pygame.Surface((d, d), pygame.SRCALPHA)
        c = radius + 1
        pygame.draw.circle(surf, color, (c, c), radius)
        pygame.draw.circle(surf, (255, 255, 255), (c - 2, c - 2), max(1, radius // 3))
        surf = _to_display_alpha(surf)
        _lru_put(_particle_cache, key, surf, 160)
    return surf


def _get_cached_bg(sw, sh, is_16_9):
    key = f"bg_{sw}_{sh}_{is_16_9}"
    if key not in _ASSET_CACHE:
        bg_candidates = ["background_16_9.jpg", "background_16_9.png"] if is_16_9 else ["background.jpg", "background.png"]
        bg_img = None
        for bf in bg_candidates:
            if os.path.exists(bf):
                try:
                    raw_bg = pygame.image.load(bf).convert()
                    bg_img = pygame.transform.scale(raw_bg, (sw, sh))
                    darker_overlay = pygame.Surface((sw, sh))
                    darker_overlay.set_alpha(165)
                    darker_overlay.fill((4, 12, 20))
                    bg_img.blit(darker_overlay, (0, 0))
                    bg_img = _to_display_opaque(bg_img)
                    break
                except Exception:
                    pass
        _ASSET_CACHE[key] = bg_img
    return _ASSET_CACHE[key]


def _get_node_surface(w, h, num_val, hp, max_hp, num_font):
    """Rendert und cacht einen Cyber-Circuit Power-Node (0=Offline, 1..max_hp=Aktiv mit Integritätsbalken)."""
    key = (w, h, num_val, hp, max_hp)
    surf = _lru_get(_node_cache, key)
    if surf is None:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        cut = max(6, min(12, h // 5))
        r = w - 2
        b = h - 2
        pts = [
            (cut, 1), (r - cut, 1), (r, cut), (r, b - cut),
            (r - cut, b), (cut, b), (1, b - cut), (1, cut)
        ]

        is_bull = (num_val == 25)

        if hp <= 0:
            pygame.draw.polygon(surf, (10, 18, 28, 110), pts)
            pygame.draw.polygon(surf, (45, 65, 80, 140), pts, 2)
            # Feines X für offline-Slot
            pygame.draw.line(surf, (45, 65, 80, 120), (cut + 6, 8), (w - cut - 6, h - 8), 1)
            pygame.draw.line(surf, (45, 65, 80, 120), (w - cut - 6, 8), (cut + 6, h - 8), 1)
        else:
            if is_bull:
                if hp == 2:
                    edge_col = (210, 80, 255)
                    bg_col = (40, 14, 58, 235)
                    txt_col = (255, 225, 110)
                else:
                    edge_col = (255, 56, 76)
                    bg_col = (58, 12, 24, 240)
                    txt_col = (255, 190, 195)
            else:
                if hp == 3:
                    edge_col = (0, 216, 255)
                    bg_col = (10, 32, 48, 235)
                    txt_col = (255, 255, 255)
                elif hp == 2:
                    edge_col = (255, 205, 45)
                    bg_col = (46, 36, 10, 235)
                    txt_col = (255, 235, 140)
                else:
                    edge_col = (255, 56, 76)
                    bg_col = (58, 14, 22, 240)
                    txt_col = (255, 185, 190)

            pygame.draw.polygon(surf, bg_col, pts)
            pygame.draw.polygon(surf, (edge_col[0], edge_col[1], edge_col[2], 85), pts, 5)
            pygame.draw.polygon(surf, edge_col, pts, 2)

            # Kleine Kontakt-Nieten oben
            pygame.draw.circle(surf, edge_col, (cut + 4, 6), 2)
            pygame.draw.circle(surf, edge_col, (r - cut - 4, 6), 2)

            lbl = "BULL" if is_bull else str(num_val)
            t_surf = _render_text_cached(num_font, lbl, txt_col, max_width=w - 14)
            surf.blit(t_surf, ((w - t_surf.get_width()) // 2, int(h * 0.14)))

            # Integritäts-Segmente unten (3 Balken für Zahlen, 2 für Bullseye)
            seg_count = max_hp
            bar_pad = max(8, int(w * 0.14))
            gap = 4
            total_bar_w = w - 2 * bar_pad
            seg_w = max(6, (total_bar_w - (seg_count - 1) * gap) // seg_count)
            seg_h = max(5, int(h * 0.14))
            seg_y = h - seg_h - max(6, int(h * 0.12))
            start_x = (w - (seg_count * seg_w + (seg_count - 1) * gap)) // 2

            for s in range(seg_count):
                sx = start_x + s * (seg_w + gap)
                if s < hp:
                    pygame.draw.rect(surf, edge_col, (sx, seg_y, seg_w, seg_h), border_radius=2)
                else:
                    pygame.draw.rect(surf, (25, 38, 50), (sx, seg_y, seg_w, seg_h), border_radius=2)
                    pygame.draw.rect(surf, (70, 90, 105), (sx, seg_y, seg_w, seg_h), 1, border_radius=2)

        surf = _to_display_alpha(surf)
        _lru_put(_node_cache, key, surf, 256)
    return surf


def _create_pyramid(rng=None):
    """Erzeugt eine 6-reihige Pyramide (21 Nodes: Zahlen 1..20 + Bullseye 25)."""
    r_gen = rng if rng is not None else random
    nums = list(range(1, 21)) + [25]
    r_gen.shuffle(nums)
    pyramid = []
    idx = 0
    for row in range(6):
        row_nodes = []
        for col in range(row + 1):
            val = nums[idx]
            idx += 1
            max_hp = 2 if val == 25 else 3
            row_nodes.append({
                "val": val,
                "hp": max_hp,
                "max_hp": max_hp,
                "row": row,
                "col": col
            })
        pyramid.append(row_nodes)
    return pyramid


def _clone_pyramid(pyramid):
    return [[dict(n) for n in row] for row in pyramid]


def _get_bot_hit(pyramid, mode, rng=None):
    """Bot wählt bevorzugt aktive Nodes in unteren Reihen (für Kaskaden-Bonus)."""
    r_gen = rng if rng is not None else random
    diff = 1 if "Stufe 1" in mode else (2 if "Stufe 2" in mode else 3)
    alive_nodes = []
    for r in range(5, -1, -1):
        for n in pyramid[r]:
            if n["hp"] > 0:
                alive_nodes.append(n)
    if not alive_nodes:
        return str(r_gen.randint(1, 20))

    # Gewichtung: untere Reihen & bereits angeschlagene Nodes bevorzugen
    if diff >= 2:
        bottom_pool = [n for n in alive_nodes if n["row"] >= 3]
        target_node = r_gen.choice(bottom_pool if bottom_pool else alive_nodes)
    else:
        target_node = r_gen.choice(alive_nodes)

    target = target_node["val"]
    if diff == 1:
        if r_gen.random() < 0.45:
            return "b" if target == 25 else str(target)
        return str(r_gen.randint(1, 20))
    elif diff == 2:
        r = r_gen.random()
        if target == 25:
            return "db" if r < 0.25 else ("b" if r < 0.65 else str(r_gen.randint(1, 20)))
        return f"t{target}" if r < 0.22 else (f"d{target}" if r < 0.48 else (str(target) if r < 0.82 else str(r_gen.randint(1, 20))))
    else:
        r = r_gen.random()
        if target == 25:
            return "db" if r < 0.50 else ("b" if r < 0.85 else str(r_gen.randint(1, 20)))
        return f"t{target}" if r < 0.48 else (f"d{target}" if r < 0.78 else (str(target) if r < 0.94 else "b"))


class ScreenSaver:
    def __init__(self, width, height):
        self.width, self.height, self.active, self.last_activity = width, height, False, pygame.time.get_ticks()
        if "ss_avatars" not in _ASSET_CACHE:
            imgs = []
            for file in ["Bullseye-Berry_Original.png", "Bullseye-Berry_Cyber.png", "Bullseye-Berry_Ninja.png", "Bullseye-Berry_Champ.png"]:
                if os.path.exists(file):
                    try:
                        imgs.append(pygame.transform.smoothscale(pygame.image.load(file).convert_alpha(), (100, 100)))
                    except Exception:
                        pass
            _ASSET_CACHE["ss_avatars"] = imgs

        self.avatars = []
        for img in _ASSET_CACHE["ss_avatars"]:
            self.avatars.append({
                "img": img,
                "x": random.randint(50, max(60, width - 150)),
                "y": random.randint(50, max(60, height - 150)),
                "vx": random.choice([-2, 2]),
                "vy": random.choice([-2, 2])
            })

    def reset_timer(self):
        self.last_activity = pygame.time.get_ticks()
        if self.active:
            self.active = False
            return True
        return False

    def check(self):
        if not self.active and pygame.time.get_ticks() - self.last_activity > 600000:
            self.active = True
        return self.active

    def update_and_draw(self, screen, font):
        if not self.active:
            return
        screen.fill((0, 0, 0))
        for av in self.avatars:
            av["x"] += av["vx"]
            av["y"] += av["vy"]
            if av["x"] <= 0 or av["x"] >= self.width - 100:
                av["vx"] *= -1
            if av["y"] <= 0 or av["y"] >= self.height - 100:
                av["vy"] *= -1
            screen.blit(av["img"], (av["x"], av["y"]))
        hint_surf = _render_text_cached(font, "STANDBY – Beliebige Taste drücken zum Fortfahren", (120, 120, 120))
        screen.blit(hint_surf, hint_surf.get_rect(center=(self.width // 2, self.height - 40)))


def run_game(screen, ser, display, players, game_name, option, mode):
    is_berry_game = "Bullseye-Berry" in mode
    total_players = min(8, players + 1 if is_berry_game else players)

    game_rng = random.Random(random.randrange(1, 2**31))
    max_rounds = 5 if "5 Runden" in option else (10 if "10 Runden" in option else 7)

    sw, sh = screen.get_width(), screen.get_height()
    screensaver = ScreenSaver(sw, sh)

    if hasattr(display, 'clear_all'):
        display.clear_all()

    is_16_9 = (sw / float(sh)) > 1.5
    bg_img = _get_cached_bg(sw, sh, is_16_9)

    avatar_path = {
        "Bullseye-Berry (Stufe 1)": "Bullseye-Berry_Original.png",
        "Bullseye-Berry (Stufe 2)": "Bullseye-Berry_Cyber.png",
        "Bullseye-Berry (Stufe 3)": "Bullseye-Berry_Ninja.png"
    }.get(mode, "")
    av_key = f"av_{avatar_path}_{sh}"
    if avatar_path and av_key not in _ASSET_CACHE:
        frames = []
        if os.path.exists(avatar_path):
            try:
                raw_av = pygame.image.load(avatar_path).convert_alpha()
                base_sz = int(sh * 0.25)
                for offset in [-8, -4, 0, 4, 8]:
                    sz = base_sz + offset
                    frames.append(pygame.transform.smoothscale(raw_av, (sz, sz)))
            except Exception:
                pass
        _ASSET_CACHE[av_key] = frames
    avatar_frames = _ASSET_CACHE.get(av_key, [])

    sound_click = _get_cached_sound("sounds/click.wav")
    sound_champ = _get_cached_sound("sounds/champ.wav")
    sound_single = _get_cached_sound("sounds/hit_single.wav")
    sound_double = _get_cached_sound("sounds/hit_double.wav")
    sound_triple = _get_cached_sound("sounds/hit_triple.wav")
    sound_switch = _get_cached_sound("sounds/switch_player.wav")
    sound_miss = _get_cached_sound("sounds/miss.wav")
    sound_victory = _get_cached_sound("sounds/victory.wav")

    hint_font = _get_cached_font(int(sh * 0.018))
    undo_bar_font = _get_cached_font(int(sh * 0.025))
    small_font = _get_cached_font(int(sh * 0.021))
    node_font = _get_cached_font(int(sh * 0.028))

    sb_font_size = int(sh * 0.026) if total_players <= 4 else (int(sh * 0.021) if total_players <= 6 else int(sh * 0.017))
    scoreboard_font = _get_cached_font(sb_font_size)
    score_val_font = _get_cached_font(int(sh * 0.036) if total_players <= 4 else int(sh * 0.028))

    title_font = _get_cached_font(int(sh * 0.026))
    big_font = _get_cached_font(int(sh * 0.038))
    win_font_size = int(sh * 0.11) if sh <= 768 else int(sh * 0.15)
    win_font = _get_cached_font(win_font_size)

    HIGHLIGHT, WHITE, RED_COL, NEON_GREEN, NEON_CYAN = (255, 205, 45), (255, 255, 255), (255, 56, 76), (0, 255, 157), (0, 216, 255)

    # Layout-Konstanten
    top_w = int(sw * 0.90)
    top_x = (sw - top_w) // 2
    top_y = int(sh * 0.014)
    top_h = int(sh * 0.160)

    # Pyramiden-Bereich (6 Reihen)
    pyr_top_y = int(sh * 0.188)
    pyr_h = int(sh * 0.510)
    node_gap_x = int(sw * 0.012)
    node_gap_y = int(sh * 0.010)
    node_h = (pyr_h - 5 * node_gap_y) // 6
    node_w = min(int(sw * 0.125), (top_w - 5 * node_gap_x) // 6)

    # Scoreboard unten
    sb_y = int(sh * 0.720)
    box_h = int(sh * 0.182)
    sb_gap = 10
    p_box_w = (top_w - (total_players - 1) * sb_gap) // total_players if total_players > 1 else top_w

    # Vorwärmen der Rahmen & Partikel
    _get_cyber_frame_surface(top_w, top_h, cut=16)
    for col in [NEON_CYAN, NEON_GREEN, HIGHLIGHT, RED_COL, (210, 80, 255)]:
        for pr in PARTICLE_RADII:
            _get_particle_surface(col, pr)
    for i in range(total_players):
        px = top_x + i * (p_box_w + sb_gap)
        cur_pw = (top_x + top_w - px) if i == total_players - 1 else p_box_w
        p_col = BERRY_COLOR if (is_berry_game and i == total_players - 1) else PLAYER_COLORS[i % len(PLAYER_COLORS)]
        _get_cyber_player_card_surface(cur_pw, box_h, p_col, True, cut=10, div_ratio=0.34)
        _get_cyber_player_card_surface(cur_pw, box_h, p_col, False, cut=10, div_ratio=0.34)

    def _node_rect(row, col):
        row_count = row + 1
        row_w = row_count * node_w + (row_count - 1) * node_gap_x
        rx = (sw - row_w) // 2 + col * (node_w + node_gap_x)
        ry = pyr_top_y + row * (node_h + node_gap_y)
        return rx, ry

    scene_surf = _to_display_opaque(pygame.Surface((sw, sh)))
    scene_dirty = True
    just_rebuilt_scene = False
    pulse_nodes = []

    pyramid = _create_pyramid(game_rng)
    scores = [0] * total_players
    particles = []
    banner_text = ""
    banner_col = HIGHLIGHT
    banner_until = 0

    def spawn_burst(cx, cy, color, count=24):
        if len(particles) > 64:
            del particles[:-28]
        for _ in range(count):
            ang = game_rng.uniform(0, math.pi * 2)
            spd = game_rng.uniform(3.2, 12.5)
            rad = game_rng.choice(PARTICLE_RADII)
            p_surf = _get_particle_surface(color, rad)
            particles.append([
                float(cx), float(cy),
                math.cos(ang) * spd,
                math.sin(ang) * spd - 1.8,
                rad + 1, p_surf,
                float(game_rng.randint(16, 28))
            ])

    darts_thrown, active_player = 0, 1
    round_num, round_points, switch_delay_timer = 1, 0, 0
    piezo_block_until = 0
    winner_idx = 0
    win_blink_step = -1
    win_blink_next_ms = 0

    undo_stack = []
    redo_stack = []
    pending_undo_cmd = None
    pending_undo_at = 0
    combo_guard_until = 0

    def _capture_turn_snapshot():
        return (
            scores[:],
            _clone_pyramid(pyramid),
            darts_thrown,
            round_points
        )

    def _restore_turn_snapshot(snap):
        nonlocal scores, pyramid, darts_thrown, round_points
        nonlocal switch_delay_timer, banner_until, scene_dirty
        scores = snap[0][:]
        pyramid = _clone_pyramid(snap[1])
        darts_thrown = snap[2]
        round_points = snap[3]
        switch_delay_timer = 0
        banner_until = 0
        particles.clear()
        scene_dirty = True
        if ser:
            try:
                ser.write(b"LAMP:PLAYER:2\n" if darts_thrown >= 3 else b"LAMP:PLAYER:1\n")
                ser.flush()
            except Exception:
                pass
        sync_hw_display()

    def _count_alive():
        return sum(1 for row in pyramid for n in row if n["hp"] > 0)

    def _apply_cascade():
        """Prüft von unten nach oben, welche Nodes ihren Halt verloren haben und mitstürzen."""
        cascade_bonus = 0
        fallen_list = []
        changed = True
        while changed:
            changed = False
            for r in range(4, -1, -1):
                for c in range(r + 1):
                    node = pyramid[r][c]
                    if node["hp"] > 0:
                        left_sup = pyramid[r + 1][c]["hp"] > 0
                        right_sup = pyramid[r + 1][c + 1]["hp"] > 0
                        if not left_sup or not right_sup:
                            node["hp"] = 0
                            cascade_bonus += node["val"]
                            fallen_list.append(node)
                            changed = True
        return cascade_bonus, fallen_list

    if ser:
        try:
            ser.write(b"LAMP:PLAYER:1\n")
            ser.write(b"LAMP:START:0\n")
            ser.flush()
        except Exception:
            pass

    def sync_hw_display(force_full=False, show_winner=False):
        if not display:
            return
        try:
            if force_full:
                if hasattr(display, 'clear_all'):
                    display.clear_all()
                for attr in ('last_buffer', 'prev_buffer', '_last_sent', 'sent_buffer'):
                    if hasattr(display, attr):
                        val = getattr(display, attr)
                        if isinstance(val, list):
                            setattr(display, attr, [[-1] * len(row) if isinstance(row, list) else -1 for row in val])
                        elif isinstance(val, dict):
                            val.clear()

            display.clear_buffer()
            display.set_active_player(winner_idx if show_winner else (active_player - 1))
            bull_alive = any(n["val"] == 25 and n["hp"] > 0 for row in pyramid for n in row)
            display.set_bullseye_icon(bull_alive)

            for i in range(8):
                display.set_score(i, scores[i] if i < total_players else None)

            display.set_temp_score(round_points)
            display.set_turn(round_num)
            display.set_dart_arrows(0 if show_winner else (3 - darts_thrown))
            display.update()
        except Exception:
            pass

    def rebuild_static_scene(is_berry_turn_flag):
        nonlocal pulse_nodes
        pulse_nodes = []

        if bg_img:
            scene_surf.blit(bg_img, (0, 0))
        else:
            scene_surf.fill((6, 17, 28))

        draw_cyber_frame(scene_surf, top_x, top_y, top_w, top_h, cut=16)

        alive_cnt = _count_alive()
        head_str = f"CIRCUIT STACK   •   {option.upper()}   •   RUNDE {round_num}/{max_rounds}   •   NODES: {alive_cnt}/21"
        head_surf = _render_text_cached(title_font, head_str, HIGHLIGHT, max_width=top_w - 50)
        scene_surf.blit(head_surf, ((sw - head_surf.get_width()) // 2, top_y + int(sh * 0.012)))

        line_y = top_y + int(sh * 0.048)
        pygame.draw.line(scene_surf, NEON_GREEN, (top_x + 30, line_y), (top_x + top_w - 30, line_y), 2)
        pygame.draw.circle(scene_surf, HIGHLIGHT, (sw // 2, line_y), 4)

        p_col = BERRY_COLOR if is_berry_turn_flag else PLAYER_COLORS[(active_player - 1) % len(PLAYER_COLORS)]
        p_title = "Bullseye-Berry" if is_berry_turn_flag else f"Spieler {active_player}"
        name_surf = _render_text_cached(big_font, f"▶  {p_title}  ◀", p_col)
        scene_surf.blit(name_surf, ((sw - name_surf.get_width()) // 2, top_y + int(sh * 0.056)))

        sub_str = f"Runden-Punkte: {round_points}   •   3 Treffer = Node fällt (Bull: 2)   •   Pfeile: {darts_thrown}/3"
        sub_surf = _render_text_cached(small_font, sub_str, NEON_CYAN, max_width=top_w - 40)
        scene_surf.blit(sub_surf, ((sw - sub_surf.get_width()) // 2, top_y + int(sh * 0.114)))

        # Verbindungs-Leiterbahnen zwischen aktiven gestapelten Nodes
        for r in range(5):
            for c in range(r + 1):
                node = pyramid[r][c]
                if node["hp"] > 0:
                    x0, y0 = _node_rect(r, c)
                    cx0, cy0 = x0 + node_w // 2, y0 + node_h
                    for dc in (0, 1):
                        if pyramid[r + 1][c + dc]["hp"] > 0:
                            x1, y1 = _node_rect(r + 1, c + dc)
                            cx1, cy1 = x1 + node_w // 2, y1
                            pygame.draw.line(scene_surf, (0, 130, 110), (cx0, cy0 - 2), (cx1, cy1 + 2), 2)

        # 21 Power-Nodes zeichnen
        for r in range(6):
            for c in range(r + 1):
                node = pyramid[r][c]
                nx, ny = _node_rect(r, c)
                n_surf = _get_node_surface(node_w, node_h, node["val"], node["hp"], node["max_hp"], node_font)
                scene_surf.blit(n_surf, (nx, ny))
                if node["hp"] == 1:
                    pulse_nodes.append((nx, ny, node_w, node_h))

        # Spieler-Scoreboard unten
        for i in range(total_players):
            px = top_x + i * (p_box_w + sb_gap)
            cur_pw = (top_x + top_w - px) if i == total_players - 1 else p_box_w
            col = BERRY_COLOR if (is_berry_game and i == total_players - 1) else PLAYER_COLORS[i % len(PLAYER_COLORS)]
            is_act = (i == active_player - 1)

            draw_cyber_player_card(scene_surf, px, sb_y, cur_pw, box_h, col, is_act, cut=10, div_ratio=0.34)

            p_name = "Berry" if (is_berry_game and i == total_players - 1) else f"Spieler {i + 1}"
            pn_surf = _render_text_cached(scoreboard_font, p_name, col, max_width=cur_pw - 14)
            scene_surf.blit(pn_surf, (px + (cur_pw - pn_surf.get_width()) // 2, sb_y + int(box_h * 0.08)))

            sc_surf = _render_text_cached(score_val_font, str(scores[i]), HIGHLIGHT if is_act else WHITE)
            scene_surf.blit(sc_surf, (px + (cur_pw - sc_surf.get_width()) // 2, sb_y + int(box_h * 0.44)))

        if darts_thrown >= 3 and not is_berry_turn_flag and current_state == "GAME":
            block_hint = _render_text_cached(title_font, "Bitte Pfeile ziehen  ▶  IR-Sensor oder Spielerwechsel drücken!", RED_COL)
            bh_w = block_hint.get_width() + 36
            bh_h = block_hint.get_height() + 8
            bh_x = (sw - bh_w) // 2
            bh_y = int(sh * 0.692)
            pygame.draw.rect(scene_surf, (42, 14, 22), (bh_x, bh_y, bh_w, bh_h), border_radius=8)
            pygame.draw.rect(scene_surf, RED_COL, (bh_x, bh_y, bh_w, bh_h), 2, border_radius=8)
            scene_surf.blit(block_hint, (bh_x + 18, bh_y + 4))

        if current_state == "GAME" and not is_berry_turn_flag:
            draw_undo_redo_bar(scene_surf, sw, sh, len(undo_stack), len(redo_stack), undo_bar_font, hint_font)

    def start_win_sequence():
        nonlocal current_state, win_blink_step, win_blink_next_ms, scene_dirty, pending_undo_cmd
        current_state = "WIN"
        undo_stack.clear()
        redo_stack.clear()
        pending_undo_cmd = None
        scene_dirty = True
        if sound_victory:
            try:
                sound_victory.play()
            except Exception:
                pass
        if ser or display:
            win_blink_step = 0
            win_blink_next_ms = pygame.time.get_ticks()
        else:
            sync_hw_display(force_full=True, show_winner=True)

    sync_hw_display()

    running, clock, current_state = True, pygame.time.Clock(), "GAME"
    bot_timer = 0
    combo_press_start = 0
    was_animating = False
    last_flip_ms = 0

    while running:
        dt_ms = clock.tick(60)
        if just_rebuilt_scene:
            dt_ms = min(dt_ms, 20)
            just_rebuilt_scene = False
        step = min(dt_ms / 33.333, 1.5)
        now_ms = pygame.time.get_ticks()

        raw_data = ser.readline().decode('utf-8', 'ignore').strip() if ser and ser.in_waiting > 0 else None
        is_berrys_turn = (is_berry_game and active_player == total_players)

        for event in pygame.event.get():
            if event.type in [pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN]:
                if screensaver.reset_timer():
                    scene_dirty = True
                    raw_data = None
                    continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    raw_data = "BTN:PLAYER"
                elif event.key == pygame.K_SPACE:
                    raw_data = "BTN:START"
                elif event.key == pygame.K_i:
                    raw_data = "IR:DETECT"
                elif event.key == pygame.K_r:
                    raw_data = "BTN:RED"
                elif event.key == pygame.K_b:
                    raw_data = "BTN:BLUE"
                elif event.key == pygame.K_g:
                    raw_data = "BTN:GREY"
                elif event.key == pygame.K_ESCAPE:
                    running = False

        if raw_data and screensaver.reset_timer():
            scene_dirty = True
            raw_data = None
            continue

        keys = pygame.key.get_pressed()
        if raw_data == "BTN:COMBO":
            pending_undo_cmd = None
            current_state = "ABORT_MENU"
            scene_dirty = True
            raw_data = None
        elif keys[pygame.K_r] and keys[pygame.K_b] and keys[pygame.K_g]:
            pending_undo_cmd = None
            combo_guard_until = now_ms + 300
            if combo_press_start == 0:
                combo_press_start = now_ms
            elif now_ms - combo_press_start >= 3000:
                current_state = "ABORT_MENU"
                scene_dirty = True
                combo_press_start = 0
                raw_data = None
        else:
            combo_press_start = 0

        # Nicht-blockierende Sieges-Blink-Sequenz
        if current_state == "WIN" and win_blink_step >= 0 and now_ms >= win_blink_next_ms:
            try:
                if win_blink_step < 12:
                    turn_on = (win_blink_step % 2 == 0)
                    if display:
                        display.set_light(turn_on)
                    if ser:
                        ser.write(b"TEST:ON\n" if turn_on else b"TEST:OFF\n")
                        ser.flush()
                    win_blink_step += 1
                    win_blink_next_ms = now_ms + 250
                else:
                    if display:
                        display.set_light(True)
                    if ser:
                        ser.write(b"LAMP:PLAYER:2\n")
                        ser.write(b"LAMP:START:2\n")
                        ser.flush()
                    win_blink_step = -1
                    sync_hw_display(force_full=True, show_winner=True)
            except Exception:
                win_blink_step = -1

        if current_state == "ABORT_MENU":
            if raw_data == "BTN:START":
                current_state = "GAME"
                scene_dirty = True
                raw_data = None
            elif raw_data == "BTN:PLAYER":
                if sound_switch:
                    sound_switch.play()
                display.clear_all()
                return "menu"

        elif current_state == "GAME":
            if raw_data == "BTN:BLUE":
                pending_undo_cmd = None
                combo_guard_until = now_ms + 300
                raw_data = None
            elif raw_data in ("BTN:RED", "BTN:GREY") and not is_berrys_turn:
                if now_ms < combo_guard_until:
                    pending_undo_cmd = None
                elif pending_undo_cmd is not None and pending_undo_cmd != raw_data:
                    pending_undo_cmd = None
                    combo_guard_until = now_ms + 300
                else:
                    pending_undo_cmd = raw_data
                    pending_undo_at = now_ms + 140
                raw_data = None

            if pending_undo_cmd is not None and now_ms >= pending_undo_at:
                cmd_exec = pending_undo_cmd
                pending_undo_cmd = None
                if not (keys[pygame.K_b] or (keys[pygame.K_r] and keys[pygame.K_g])):
                    if cmd_exec == "BTN:RED" and undo_stack:
                        redo_stack.append(_capture_turn_snapshot())
                        _restore_turn_snapshot(undo_stack.pop())
                        if sound_click:
                            sound_click.play()
                    elif cmd_exec == "BTN:GREY" and redo_stack:
                        undo_stack.append(_capture_turn_snapshot())
                        _restore_turn_snapshot(redo_stack.pop())
                        if sound_click:
                            sound_click.play()

            if raw_data == "BTN:PLAYER":
                pending_undo_cmd = None
                switch_delay_timer = now_ms
                raw_data = None
            elif raw_data == "IR:DETECT":
                if darts_thrown >= 3 and not is_berrys_turn:
                    switch_delay_timer = now_ms + 1000
                raw_data = None

            if is_berrys_turn and darts_thrown >= 3 and switch_delay_timer == 0:
                if bot_timer == 0:
                    bot_timer = now_ms + 1000
                elif now_ms > bot_timer:
                    switch_delay_timer = now_ms + 1000
                    bot_timer = 0

            if switch_delay_timer > 0 and now_ms >= switch_delay_timer:
                switch_delay_timer, darts_thrown, round_points = 0, 0, 0
                undo_stack.clear()
                redo_stack.clear()
                pending_undo_cmd = None
                piezo_block_until = now_ms + 1500
                if active_player == total_players:
                    if round_num >= max_rounds:
                        winner_idx = max(range(total_players), key=lambda i: scores[i])
                        start_win_sequence()
                        continue
                    round_num += 1
                active_player = (active_player % total_players) + 1
                scene_dirty = True
                if sound_switch:
                    sound_switch.play()
                if ser:
                    try:
                        ser.write(b"LAMP:PLAYER:1\n")
                        ser.flush()
                    except Exception:
                        pass
                sync_hw_display()
                bot_timer = 0
                is_berrys_turn = (is_berry_game and active_player == total_players)

            if is_berrys_turn and switch_delay_timer == 0 and darts_thrown < 3 and current_state == "GAME":
                if bot_timer == 0:
                    bot_timer = now_ms + game_rng.randint(1100, 1650)
                elif now_ms > bot_timer:
                    raw_data = f"HIT:{_get_bot_hit(pyramid, mode, game_rng)}"
                    bot_timer = 0

            if raw_data == "MISS:1" and now_ms < piezo_block_until:
                raw_data = None
            elif raw_data and (raw_data.startswith("HIT:") or raw_data == "MISS:1") and darts_thrown < 3:
                if not is_berrys_turn:
                    undo_stack.append(_capture_turn_snapshot())
                    redo_stack.clear()
                    pending_undo_cmd = None

                hit_segment = raw_data.split(":")[1] if raw_data.startswith("HIT:") else "MISS"
                p_idx = active_player - 1

                if hit_segment == "MISS":
                    if sound_miss:
                        sound_miss.play()
                elif hit_segment != "-":
                    seg = int(hit_segment.replace("t", "").replace("d", "").replace("b", "25")) if hit_segment != "db" else 25
                    mult = 3 if "t" in hit_segment else (2 if ("d" in hit_segment or hit_segment == "db") else 1)

                    target_node = None
                    for row in pyramid:
                        for n in row:
                            if n["val"] == seg and n["hp"] > 0:
                                target_node = n
                                break
                        if target_node:
                            break

                    if target_node is not None:
                        hit_pts = seg * mult
                        target_node["hp"] = max(0, target_node["hp"] - mult)
                        nx, ny = _node_rect(target_node["row"], target_node["col"])
                        ncx, ncy = nx + node_w // 2, ny + node_h // 2

                        if target_node["hp"] == 0:
                            cascade_bonus, fallen_nodes = _apply_cascade()
                            total_gain = hit_pts + cascade_bonus
                            scores[p_idx] += total_gain
                            round_points += total_gain

                            spawn_burst(ncx, ncy, NEON_GREEN, count=26)
                            for fn in fallen_nodes:
                                fnx, fny = _node_rect(fn["row"], fn["col"])
                                spawn_burst(fnx + node_w // 2, fny + node_h // 2, HIGHLIGHT, count=14)

                            if cascade_bonus > 0:
                                banner_text = f"CASCADE! +{hit_pts} + {cascade_bonus} BONUS = +{total_gain} PKT!"
                                banner_col = HIGHLIGHT
                            else:
                                banner_text = f"NODE OFFLINE! +{hit_pts} PKT"
                                banner_col = NEON_GREEN
                            banner_until = now_ms + 2000

                            if sound_champ:
                                sound_champ.play()
                            elif sound_triple:
                                sound_triple.play()

                            # Falls komplette Pyramide abgeräumt wurde -> neue Pyramide spawnen!
                            if _count_alive() == 0:
                                pyramid = _create_pyramid(game_rng)
                                banner_text = f"GRID CLEARED! NEUE PYRAMIDE! (+{total_gain} PKT)"
                                banner_col = NEON_CYAN
                                banner_until = now_ms + 2400
                        else:
                            scores[p_idx] += hit_pts
                            round_points += hit_pts
                            spawn_burst(ncx, ncy, NEON_CYAN if target_node["hp"] == 2 else RED_COL, count=12)
                            if mult == 3 and sound_triple:
                                sound_triple.play()
                            elif mult == 2 and sound_double:
                                sound_double.play()
                            elif sound_single:
                                sound_single.play()
                    else:
                        if sound_miss:
                            sound_miss.play()

                darts_thrown += 1
                scene_dirty = True
                if darts_thrown >= 3 and round_num >= max_rounds and active_player == total_players:
                    winner_idx = max(range(total_players), key=lambda i: scores[i])
                    start_win_sequence()
                elif current_state == "GAME":
                    if darts_thrown == 3 and ser:
                        try:
                            ser.write(b"LAMP:PLAYER:2\n")
                            ser.flush()
                        except Exception:
                            pass
                    sync_hw_display()

        elif current_state == "WIN" and (raw_data in ["BTN:PLAYER", "BTN:START"]):
            if win_blink_step >= 0:
                win_blink_step = -1
                if ser:
                    try:
                        ser.write(b"TEST:OFF\n")
                        ser.flush()
                    except Exception:
                        pass
                if display:
                    try:
                        display.set_light(True)
                    except Exception:
                        pass

            if raw_data == "BTN:PLAYER":
                if sound_switch:
                    sound_switch.play()
                display.clear_all()
                return "menu"
            elif raw_data == "BTN:START":
                if sound_switch:
                    sound_switch.play()
                pyramid = _create_pyramid(game_rng)
                scores = [0] * total_players
                particles.clear()
                undo_stack.clear()
                redo_stack.clear()
                pending_undo_cmd = None
                banner_text = ""
                banner_until = 0
                darts_thrown, active_player, round_num, round_points, switch_delay_timer = 0, 1, 1, 0, 0
                piezo_block_until = 0
                current_state = "GAME"
                scene_dirty = True
                if ser:
                    try:
                        ser.write(b"LAMP:PLAYER:1\n")
                        ser.write(b"LAMP:START:0\n")
                        ser.flush()
                    except Exception:
                        pass
                sync_hw_display(force_full=True)
                raw_data = None

        if screensaver.check():
            screensaver.update_and_draw(screen, title_font)
            pygame.display.flip()
            was_animating = True
            last_flip_ms = now_ms
            continue

        if scene_dirty:
            rebuild_static_scene(is_berrys_turn)
            just_rebuilt_scene = True

        banner_active = (now_ms < banner_until and bool(banner_text))
        avatar_active = (is_berrys_turn and bool(avatar_frames))
        animating = bool(particles) or bool(pulse_nodes) or banner_active or avatar_active

        if not scene_dirty and not animating and not was_animating and (now_ms - last_flip_ms < 500):
            continue

        screen.blit(scene_surf, (0, 0))

        if current_state in ["GAME", "ABORT_MENU", "WIN"]:
            if pulse_nodes:
                pulse_a = int(abs(math.sin(now_ms * 0.012)) * 3) + 1
                for nx, ny, nw, nh in pulse_nodes:
                    pygame.draw.rect(screen, RED_COL, (nx - pulse_a, ny - pulse_a, nw + 2 * pulse_a, nh + 2 * pulse_a), 2, border_radius=8)

            if particles:
                alive_particles = []
                blit_seq = []
                for pt in particles:
                    pt[0] += pt[2] * step
                    pt[1] += pt[3] * step
                    pt[3] += 0.45 * step
                    pt[6] -= step
                    if pt[6] > 0:
                        alive_particles.append(pt)
                        half = pt[4]
                        blit_seq.append((pt[5], (int(pt[0]) - half, int(pt[1]) - half)))
                particles = alive_particles
                if blit_seq:
                    screen.blits(blit_seq, doreturn=False)

            if banner_active:
                b_box = _get_cached_banner(big_font, banner_text, banner_col)
                screen.blit(b_box, ((sw - b_box.get_width()) // 2, int(sh * 0.62)))

            if avatar_active:
                idx_anim = int((math.sin(now_ms * 0.005) + 1.0) * 2.49)
                idx_anim = max(0, min(len(avatar_frames) - 1, idx_anim))
                screen.blit(avatar_frames[idx_anim], (int(sw * 0.78), int(sh * 0.25)))

            if current_state == "ABORT_MENU":
                screen.blit(_get_cached_overlay(sw, sh, 210), (0, 0))
                pop_w, pop_h = int(sw * 0.66), int(sh * 0.46)
                pop_x, pop_y = (sw - pop_w) // 2, (sh - pop_h) // 2
                draw_cyber_frame(screen, pop_x, pop_y, pop_w, pop_h, cut=22)

                txt_head = _render_text_cached(big_font, "SPIEL ABBRECHEN?", HIGHLIGHT)
                screen.blit(txt_head, ((sw - txt_head.get_width()) // 2, pop_y + int(pop_h * 0.14)))
                pygame.draw.line(screen, NEON_GREEN, (pop_x + 40, pop_y + int(pop_h * 0.32)), (pop_x + pop_w - 40, pop_y + int(pop_h * 0.32)), 2)

                txt_start = _render_text_cached(title_font, "▶  START = Weiterspielen  ◀", NEON_GREEN)
                screen.blit(txt_start, ((sw - txt_start.get_width()) // 2, pop_y + int(pop_h * 0.48)))

                txt_end = _render_text_cached(title_font, "▶  SPIELERWECHSEL = Beenden  ◀", RED_COL)
                screen.blit(txt_end, ((sw - txt_end.get_width()) // 2, pop_y + int(pop_h * 0.68)))

            if current_state == "WIN":
                screen.blit(_get_cached_overlay(sw, sh, 215), (0, 0))
                pop_w, pop_h = int(sw * 0.78), int(sh * 0.66)
                pop_x, pop_y = (sw - pop_w) // 2, (sh - pop_h) // 2
                draw_cyber_frame(screen, pop_x, pop_y, pop_w, pop_h, cut=24)

                txt_head = _render_text_cached(win_font, "GRID BREAKER!", NEON_GREEN)
                screen.blit(txt_head, ((sw - txt_head.get_width()) // 2, pop_y + int(pop_h * 0.08)))

                win_col = BERRY_COLOR if (is_berry_game and winner_idx == total_players - 1) else PLAYER_COLORS[winner_idx % len(PLAYER_COLORS)]
                winner_name = "Bullseye-Berry" if (is_berry_game and winner_idx == total_players - 1) else f"Spieler {winner_idx + 1}"
                txt_winner = _render_text_cached(big_font, f"{winner_name} gewinnt ({scores[winner_idx]} Pkt)!", win_col)
                screen.blit(txt_winner, ((sw - txt_winner.get_width()) // 2, pop_y + int(pop_h * 0.42)))
                pygame.draw.line(screen, NEON_GREEN, (pop_x + 50, pop_y + int(pop_h * 0.56)), (pop_x + pop_w - 50, pop_y + int(pop_h * 0.56)), 2)

                txt_start = _render_text_cached(title_font, "▶  START = Spiel neu starten  ◀", NEON_GREEN)
                screen.blit(txt_start, ((sw - txt_start.get_width()) // 2, pop_y + int(pop_h * 0.66)))

                txt_end = _render_text_cached(title_font, "▶  SPIELERWECHSEL = Hauptmenü  ◀", RED_COL)
                screen.blit(txt_end, ((sw - txt_end.get_width()) // 2, pop_y + int(pop_h * 0.80)))

        pygame.display.flip()
        scene_dirty = False
        was_animating = animating
        last_flip_ms = now_ms
