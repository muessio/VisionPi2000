# Datei: game_fruit_splasher.py
# Version: 1.4.2
# VisionPi2000 - Fruit Splasher (Cyber-Circuit Design, Static-Layer-Compositing, LRU-Caching & Smooth Particle-Blitting)

import pygame
import math
import os
import random
import time
import json
from collections import OrderedDict

VERSION = "1.4.2"
GAMES = ["Fruit Splasher"]
OPTIONS = [
    "Juice Press (Standard - 3 Beeren)",
    "Juice Press (Party - 5 Beeren)",
    "Juice Press (Battle - Bull klaut)",
    "Berry Hunt (10 Runden)",
    "Berry Hunt (15 Runden)"
]

BERRY_PROFILES = [
    {"name": "Bullseye-Berry",     "fruit": "Raspberry",   "color": (255, 0, 90),    "hi": (255, 130, 170), "style": "cluster"},
    {"name": "Bouncer-Blueberry",  "fruit": "Blueberry",   "color": (0, 160, 255),   "hi": (150, 225, 255), "style": "round"},
    {"name": "Scoring-Snowberry",  "fruit": "Snowberry",   "color": (225, 240, 255), "hi": (255, 255, 255), "style": "round"},
    {"name": "Triple-Strawberry",  "fruit": "Strawberry",  "color": (255, 35, 55),   "hi": (255, 160, 170), "style": "strawberry"},
    {"name": "Double-Dewberry",    "fruit": "Dewberry",    "color": (150, 40, 255),  "hi": (215, 170, 255), "style": "cluster"},
    {"name": "Checkout-Cherry",    "fruit": "Cherry",      "color": (220, 0, 55),    "hi": (255, 150, 175), "style": "cherry"},
    {"name": "Flight-Huckleberry", "fruit": "Huckleberry", "color": (60, 90, 255),   "hi": (170, 190, 255), "style": "round"},
    {"name": "Master-Mulberry",    "fruit": "Mulberry",    "color": (200, 0, 175),   "hi": (255, 150, 240), "style": "cluster"}
]

GOLDEN_BERRY = {"name": "Golden-Raspberry", "fruit": "Golden-Berry", "color": (255, 215, 0), "hi": (255, 255, 190), "style": "cluster"}
PARTICLE_RADII = (4, 6, 8, 10)

if not hasattr(pygame, "_vp2000_cache"):
    pygame._vp2000_cache = {}
_ASSET_CACHE = pygame._vp2000_cache
_frame_cache = OrderedDict()
_berry_icon_cache = OrderedDict()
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


def _get_cyber_player_card_surface(w, h, p_col, is_act, cut=12, div_ratio=0.30):
    key = ("cyber_card_v3", w, h, p_col, is_act, cut, div_ratio)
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
            pygame.draw.line(card_surf, line_col, (12, div_y), (w - 12, div_y), 2)

        dot_col = (255, 205, 45) if is_act else (140, 115, 40)
        for cx, cy in [(cut + 6, 8), (r - cut - 6, 8), (cut + 6, b - 6), (r - cut - 6, b - 6)]:
            pygame.draw.circle(card_surf, dot_col, (cx, cy), 3)

        card_surf = _to_display_alpha(card_surf)
        _lru_put(_frame_cache, key, card_surf, 96)
    return card_surf


def draw_cyber_player_card(surface, x, y, w, h, p_col, is_act, cut=12, div_ratio=0.30):
    surface.blit(_get_cyber_player_card_surface(w, h, p_col, is_act, cut=cut, div_ratio=div_ratio), (x, y))



def draw_undo_redo_bar(surface, sw, sh, undo_cnt, redo_cnt, bar_font, mid_font):
    """Zeichnet die 3-Spalten-Wurfkorrektur-Leiste exakt über den Automaten-Tastern ROT (links) & GRAU (rechts)."""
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


def _shade(col, factor):
    return (
        max(0, min(255, int(col[0] * factor))),
        max(0, min(255, int(col[1] * factor))),
        max(0, min(255, int(col[2] * factor)))
    )


def _render_berry_surface(radius, profile, pump_stage, max_stage):
    scale = 1.0 + (pump_stage / float(max(1, max_stage))) * 0.55
    r = max(10, int(radius * scale))
    pad = max(10, int(r * 0.45))
    size = (r + pad) * 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2

    col = profile["color"]
    hi = profile["hi"]
    dark_col = _shade(col, 0.52)
    deep_col = _shade(col, 0.28)
    style = profile["style"]

    leaf_col = (25, 215, 95)
    leaf_dark = (10, 135, 55)
    leaf_hi = (130, 250, 165)
    stem_col = (95, 175, 65)

    if style == "strawberry":
        pts = []
        pts_inner = []
        for i in range(36):
            t = (i / 36.0) * 2.0 * math.pi
            sin_t = math.sin(t)
            cos_t = math.cos(t)
            width_mod = 0.72 + 0.26 * (-cos_t) - 0.08 * (cos_t ** 2)
            x = cx + int(r * 1.05 * sin_t * width_mod)
            y_norm = -cos_t
            if y_norm < 0:
                y = cy + int(r * (0.68 * y_norm + 0.10 * (1.0 - abs(sin_t))))
            else:
                y = cy + int(r * (1.08 * y_norm))
            pts.append((x, y))
            pts_inner.append((cx + int((x - cx) * 0.86) - 1, cy + int((y - cy) * 0.86) - 1))

        pygame.draw.polygon(surf, dark_col, pts)
        pygame.draw.polygon(surf, col, pts_inner)
        pygame.draw.polygon(surf, deep_col, pts, 2)

        gloss_pts = [
            (cx - int(r * 0.52), cy - int(r * 0.30)),
            (cx - int(r * 0.25), cy - int(r * 0.42)),
            (cx - int(r * 0.32), cy + int(r * 0.12)),
            (cx - int(r * 0.56), cy - int(r * 0.02))
        ]
        pygame.draw.polygon(surf, hi, gloss_pts)

        seed_rows = [
            (-0.48, -0.22), (-0.16, -0.26), (0.16, -0.26), (0.48, -0.22),
            (-0.56,  0.04), (-0.28,  0.02), (0.00,  0.02), (0.28,  0.02), (0.56,  0.04),
            (-0.42,  0.30), (-0.14,  0.32), (0.14,  0.32), (0.42,  0.30),
            (-0.24,  0.58), (0.00,   0.62), (0.24,  0.58),
            (0.00,   0.84)
        ]
        sr = max(2, r // 11)
        for sx, sy in seed_rows:
            px = cx + int(r * sx)
            py = cy + int(r * sy)
            pygame.draw.circle(surf, dark_col, (px, py + 1), sr + 1)
            pygame.draw.polygon(surf, (255, 230, 95), [
                (px, py - sr),
                (px + sr, py + 1),
                (px, py + sr + 1),
                (px - sr, py + 1)
            ])

        top_y = cy - int(r * 0.58)
        pygame.draw.line(surf, stem_col, (cx, top_y), (cx + int(r * 0.14), top_y - int(r * 0.38)), max(3, r // 6))
        sepal_angles = [-1.15, -0.58, 0.0, 0.58, 1.15]
        for ang in sepal_angles:
            tip_x = cx + int(math.sin(ang) * r * 0.72)
            tip_y = top_y + int(math.cos(ang) * r * 0.34)
            left_x = cx + int(math.sin(ang - 0.35) * r * 0.25)
            right_x = cx + int(math.sin(ang + 0.35) * r * 0.25)
            base_y = top_y - int(r * 0.04)
            poly = [(cx, base_y), (left_x, top_y + int(r * 0.08)), (tip_x, tip_y), (right_x, top_y + int(r * 0.08))]
            pygame.draw.polygon(surf, leaf_col, poly)
            pygame.draw.polygon(surf, leaf_dark, poly, 1)
        pygame.draw.circle(surf, leaf_hi, (cx, top_y), max(2, r // 7))

    elif style == "cluster":
        top_y = cy - int(r * 0.72)
        pygame.draw.line(surf, stem_col, (cx, top_y), (cx + int(r * 0.15), top_y - int(r * 0.36)), max(3, r // 6))
        for side in (-1, 1):
            l_poly = [
                (cx, top_y + 2),
                (cx + side * int(r * 0.28), top_y - int(r * 0.24)),
                (cx + side * int(r * 0.62), top_y - int(r * 0.08)),
                (cx + side * int(r * 0.25), top_y + int(r * 0.10))
            ]
            pygame.draw.polygon(surf, leaf_col, l_poly)
            pygame.draw.polygon(surf, leaf_dark, l_poly, 1)

        sub_r = max(4, int(r * 0.29))
        drupelets = [
            (-0.36, -0.56), (0.0, -0.62), (0.36, -0.56),
            (-0.56, -0.26), (-0.19, -0.30), (0.19, -0.30), (0.56, -0.26),
            (-0.60,  0.06), (-0.22,  0.04), (0.22,  0.04), (0.60,  0.06),
            (-0.46,  0.38), (0.0,    0.36), (0.46,  0.38),
            (-0.24,  0.66), (0.24,   0.66),
            (0.0,    0.82)
        ]
        for ox, oy in drupelets:
            dx = cx + int(r * ox)
            dy = cy + int(r * oy)
            pygame.draw.circle(surf, deep_col, (dx, dy + 1), sub_r + 1)
            pygame.draw.circle(surf, dark_col, (dx, dy), sub_r)
            pygame.draw.circle(surf, col, (dx - 1, dy - 1), max(2, int(sub_r * 0.85)))
            pygame.draw.circle(surf, hi, (dx - sub_r // 3, dy - sub_r // 3), max(2, int(sub_r * 0.36)))
            pygame.draw.circle(surf, (255, 255, 255), (dx - sub_r // 3 - 1, dy - sub_r // 3 - 1), max(1, int(sub_r * 0.16)))

    elif style == "cherry":
        r_ch = max(6, int(r * 0.56))
        c1 = (cx - int(r * 0.46), cy + int(r * 0.30))
        c2 = (cx + int(r * 0.44), cy + int(r * 0.36))
        knot = (cx + int(r * 0.06), cy - int(r * 0.78))

        mid1 = (cx - int(r * 0.26), cy - int(r * 0.25))
        mid2 = (cx + int(r * 0.30), cy - int(r * 0.22))
        pygame.draw.lines(surf, stem_col, False, [knot, mid1, (c1[0], c1[1] - r_ch + 3)], max(2, r // 8))
        pygame.draw.lines(surf, stem_col, False, [knot, mid2, (c2[0], c2[1] - r_ch + 3)], max(2, r // 8))

        leaf_poly = [
            knot,
            (knot[0] + int(r * 0.35), knot[1] - int(r * 0.18)),
            (knot[0] + int(r * 0.68), knot[1] + int(r * 0.04)),
            (knot[0] + int(r * 0.30), knot[1] + int(r * 0.16))
        ]
        pygame.draw.polygon(surf, leaf_col, leaf_poly)
        pygame.draw.polygon(surf, leaf_dark, leaf_poly, 1)
        pygame.draw.circle(surf, leaf_hi, knot, max(2, r // 9))

        for c_pos in (c1, c2):
            kx, ky = c_pos
            pygame.draw.circle(surf, deep_col, (kx, ky + 1), r_ch + 1)
            pygame.draw.circle(surf, dark_col, (kx, ky), r_ch)
            pygame.draw.circle(surf, col, (kx - 1, ky - 1), int(r_ch * 0.88))
            pygame.draw.arc(surf, deep_col, (kx - r_ch // 3, ky - r_ch + 1, (r_ch * 2) // 3, r_ch // 3), 3.4, 6.0, 2)
            pygame.draw.circle(surf, hi, (kx - int(r_ch * 0.34), ky - int(r_ch * 0.32)), max(2, int(r_ch * 0.28)))
            pygame.draw.circle(surf, (255, 255, 255), (kx - int(r_ch * 0.38), ky - int(r_ch * 0.36)), max(1, int(r_ch * 0.14)))

    else:
        pygame.draw.circle(surf, deep_col, (cx, cy + 1), r + 1)
        pygame.draw.circle(surf, dark_col, (cx, cy), r)
        pygame.draw.circle(surf, col, (cx - int(r * 0.06), cy - int(r * 0.06)), int(r * 0.88))
        pygame.draw.circle(surf, _shade(col, 1.15), (cx - int(r * 0.18), cy - int(r * 0.18)), int(r * 0.62))

        pygame.draw.circle(surf, hi, (cx - int(r * 0.34), cy - int(r * 0.32)), max(3, int(r * 0.26)))
        pygame.draw.circle(surf, (255, 255, 255), (cx - int(r * 0.38), cy - int(r * 0.36)), max(2, int(r * 0.12)))

        crown_y = cy - int(r * 0.78)
        crown_pts = [
            (cx - int(r * 0.36), crown_y + int(r * 0.12)),
            (cx - int(r * 0.28), crown_y - int(r * 0.14)),
            (cx - int(r * 0.10), crown_y + int(r * 0.04)),
            (cx,                 crown_y - int(r * 0.18)),
            (cx + int(r * 0.10), crown_y + int(r * 0.04)),
            (cx + int(r * 0.28), crown_y - int(r * 0.14)),
            (cx + int(r * 0.36), crown_y + int(r * 0.12))
        ]
        pygame.draw.polygon(surf, deep_col, crown_pts)
        pygame.draw.lines(surf, hi, False, crown_pts, 1)

    surf = _to_display_alpha(surf)
    return surf, r


def _get_berry_icon(radius, profile, pump_stage=0, max_stage=7):
    key = (profile["name"], radius, pump_stage, max_stage)
    cached = _lru_get(_berry_icon_cache, key)
    if cached is None:
        cached = _render_berry_surface(radius, profile, pump_stage, max_stage)
        _lru_put(_berry_icon_cache, key, cached, 128)
    return cached


def draw_berry_icon(surface, cx, cy, radius, profile, pump_stage=0, max_stage=7, draw_pulse=True):
    berry_surf, r = _get_berry_icon(radius, profile, pump_stage, max_stage)
    if draw_pulse and pump_stage >= max_stage - 1:
        pulse = int(abs(math.sin(pygame.time.get_ticks() * 0.015)) * 8)
        pygame.draw.circle(surface, (255, 255, 255), (cx, cy), r + 7 + pulse, 2)
        pygame.draw.circle(surface, profile["color"], (cx, cy), r + 4 + pulse, 2)

    surface.blit(berry_surf, (cx - berry_surf.get_width() // 2, cy - berry_surf.get_height() // 2))
    return r


def get_bot_hit(target_nums, mode, rng=None):
    r_gen = rng if rng is not None else random
    diff = 1 if "Stufe 1" in mode else (2 if "Stufe 2" in mode else 3)
    valid = [t for t in target_nums if t is not None]
    target = r_gen.choice(valid) if valid else 20

    if diff == 1:
        if r_gen.random() < 0.45:
            return "b" if target == 25 else str(target)
        return str(r_gen.randint(1, 20))
    elif diff == 2:
        r = r_gen.random()
        if target == 25:
            return "db" if r < 0.25 else ("b" if r < 0.65 else str(r_gen.randint(1, 20)))
        return f"t{target}" if r < 0.22 else (f"d{target}" if r < 0.45 else (str(target) if r < 0.8 else str(r_gen.randint(1, 20))))
    else:
        r = r_gen.random()
        if target == 25:
            return "db" if r < 0.5 else ("b" if r < 0.85 else str(r_gen.randint(1, 20)))
        return f"t{target}" if r < 0.5 else (f"d{target}" if r < 0.78 else (str(target) if r < 0.92 else "b"))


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

    is_hunt_mode = "Berry Hunt" in option
    is_battle_press = "Battle" in option
    target_splashes = 5 if "5 Beeren" in option else 3
    max_rounds = 15 if "15 Runden" in option else (10 if "10 Runden" in option else 99)
    max_pump = 7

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

    champ_key = f"champ_{sh}"
    if champ_key not in _ASSET_CACHE:
        if os.path.exists("Bullseye-Berry_Champ.png"):
            try:
                _ASSET_CACHE[champ_key] = pygame.transform.smoothscale(
                    pygame.image.load("Bullseye-Berry_Champ.png").convert_alpha(),
                    (int(sh * 0.42), int(sh * 0.42))
                )
            except Exception:
                _ASSET_CACHE[champ_key] = None
        else:
            _ASSET_CACHE[champ_key] = None
    champ_img = _ASSET_CACHE[champ_key]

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
    tiny_font = _get_cached_font(int(sh * 0.018))
    small_font = _get_cached_font(int(sh * 0.022))

    sb_font_size = int(sh * 0.030) if total_players <= 4 else (int(sh * 0.025) if total_players <= 6 else int(sh * 0.020))
    scoreboard_font = _get_cached_font(sb_font_size)

    title_font = _get_cached_font(int(sh * 0.028))
    big_font = _get_cached_font(int(sh * 0.042))
    win_font_size = int(sh * 0.12) if sh <= 768 else int(sh * 0.16)
    win_font = _get_cached_font(win_font_size)

    HIGHLIGHT, WHITE, RED_COL, NEON_GREEN, NEON_CYAN = (255, 205, 45), (255, 255, 255), (255, 56, 76), (0, 255, 157), (0, 216, 255)

    # Layout-Konstanten einmalig berechnen
    top_w = int(sw * 0.90)
    top_x = (sw - top_w) // 2
    top_y = int(sh * 0.015)
    top_h = int(sh * 0.185)
    hunt_y = int(sh * 0.212)
    hunt_gap = int(sw * 0.012)
    hunt_card_w = (top_w - 6 * hunt_gap) // 7
    hunt_card_h = int(sh * 0.365)

    cols = min(4, total_players)
    rows = math.ceil(total_players / float(cols))
    gap_jp = 16
    card_w = (top_w - (cols - 1) * gap_jp) // cols if cols > 1 else top_w
    card_h = int(sh * (0.56 if rows == 1 else 0.322))
    grid_x = top_x
    grid_y = int(sh * 0.214)

    sb_y = int(sh * 0.642)
    box_h = int(sh * 0.252)
    sb_gap = 10
    p_box_w = (top_w - (total_players - 1) * sb_gap) // total_players if total_players > 1 else top_w

    # Alle Partikel-, Beeren- und Karten-Surfaces einmalig beim Spielstart vorwärmen (0 Cache-Misses beim Zerplatzen!)
    _get_cyber_frame_surface(top_w, top_h, cut=16)
    all_profiles = list(BERRY_PROFILES) + [GOLDEN_BERRY]
    for prof in all_profiles:
        col = prof["color"]
        for pr in PARTICLE_RADII:
            _get_particle_surface(col, pr)

    if not is_hunt_mode:
        for i in range(total_players):
            c_idx = i % cols
            cx = grid_x + c_idx * (card_w + gap_jp)
            cur_cw = (top_x + top_w - cx) if (c_idx == cols - 1) else card_w
            prof = GOLDEN_BERRY if (is_berry_game and i == total_players - 1) else BERRY_PROFILES[i % len(BERRY_PROFILES)]
            _get_cyber_player_card_surface(cur_cw, card_h, prof["color"], True, cut=14, div_ratio=0.135)
            _get_cyber_player_card_surface(cur_cw, card_h, prof["color"], False, cut=14, div_ratio=0.135)
            base_rad = int(min(cur_cw, card_h) * 0.135)
            for stg in range(max_pump):
                _get_berry_icon(base_rad, prof, stg, max_pump)
    else:
        hunt_last_w = top_w - 6 * (hunt_card_w + hunt_gap)
        for prof in BERRY_PROFILES:
            _get_cyber_player_card_surface(hunt_card_w, hunt_card_h, prof["color"], False, cut=10, div_ratio=0.22)
            _get_berry_icon(int(hunt_card_w * 0.25), prof, 2, 7)
        _get_cyber_player_card_surface(hunt_last_w, hunt_card_h, HIGHLIGHT, True, cut=10, div_ratio=0.22)
        _get_berry_icon(int(hunt_last_w * 0.25), GOLDEN_BERRY, 2, 7)
        for i in range(total_players):
            px = top_x + i * (p_box_w + sb_gap)
            cur_pw = (top_x + top_w - px) if i == total_players - 1 else p_box_w
            prof = GOLDEN_BERRY if (is_berry_game and i == total_players - 1) else BERRY_PROFILES[i % len(BERRY_PROFILES)]
            _get_cyber_player_card_surface(cur_pw, box_h, prof["color"], True, cut=12, div_ratio=0.30)
            _get_cyber_player_card_surface(cur_pw, box_h, prof["color"], False, cut=12, div_ratio=0.30)

    # Opaker Hintergrund-Composite-Buffer: hält alle statischen Karten/Beeren/Texte ohne per-Frame-Alpha-Overdraw
    scene_surf = _to_display_opaque(pygame.Surface((sw, sh)))
    scene_dirty = True
    just_rebuilt_scene = False
    pulse_targets = []

    game_rng = random.Random(random.randrange(1, 2**31))
    scores = [0] * total_players
    pump_levels = [0] * total_players
    player_targets = []
    used_t = []
    for _ in range(total_players):
        avail = [n for n in range(1, 21) if n not in used_t]
        pick = game_rng.choice(avail) if avail else game_rng.randint(1, 20)
        used_t.append(pick)
        player_targets.append(pick)

    hunt_targets = game_rng.sample(range(1, 21), 6) + [25]
    hunt_profiles = [BERRY_PROFILES[i % len(BERRY_PROFILES)] for i in range(6)] + [GOLDEN_BERRY]

    # Partikel-Format: [x, y, vx, vy, half, surf, life] (Surface direkt hinterlegt -> 0 Dict-Lookups pro Frame)
    particles = []
    splash_banner_text = ""
    splash_banner_col = HIGHLIGHT
    splash_banner_until = 0

    def spawn_splash(cx, cy, color, count=28):
        # Partikel-Cap hält Animationen auf dem Pi 4B dauerhaft butterweich
        if len(particles) > 64:
            del particles[:-28]
        for _ in range(count):
            ang = game_rng.uniform(0, math.pi * 2)
            spd = game_rng.uniform(3.5, 13.5)
            rad = game_rng.choice(PARTICLE_RADII)
            p_surf = _get_particle_surface(color, rad)
            particles.append([
                float(cx),
                float(cy),
                math.cos(ang) * spd,
                math.sin(ang) * spd - 2.0,
                rad + 1,
                p_surf,
                float(game_rng.randint(18, 30))
            ])

    darts_thrown, active_player = 0, 1
    round_num, round_points, switch_delay_timer = 1, 0, 0
    piezo_block_until = 0
    winner_idx = 0

    # Nicht-blockierende Sieges-Blink-Steuerung (hält Animationen flüssig & resettet 7-Segment-Cache sauber)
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
            pump_levels[:],
            player_targets[:],
            hunt_targets[:],
            hunt_profiles[:],
            darts_thrown,
            round_points
        )

    def _restore_turn_snapshot(snap):
        nonlocal scores, pump_levels, player_targets, hunt_targets, hunt_profiles
        nonlocal darts_thrown, round_points, switch_delay_timer, splash_banner_until, champ_display_until, scene_dirty
        scores = snap[0][:]
        pump_levels = snap[1][:]
        player_targets = snap[2][:]
        hunt_targets = snap[3][:]
        hunt_profiles = snap[4][:]
        darts_thrown = snap[5]
        round_points = snap[6]
        switch_delay_timer = 0
        splash_banner_until = 0
        champ_display_until = 0
        particles.clear()
        scene_dirty = True
        if ser:
            try:
                ser.write(b"LAMP:PLAYER:2\n" if darts_thrown >= 3 else b"LAMP:PLAYER:1\n")
                ser.flush()
            except Exception:
                pass
        sync_hw_display()

    if display:
        try:
            display.set_bullseye_icon(True)
        except Exception:
            pass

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
            # Nach TEST:ON/TEST:OFF am Arduino Delta-Cache des Mappers vollständig zurücksetzen,
            # damit ALLE 7-Segment-Stellen garantiert neu an den Arduino gesendet werden!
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
            display.set_bullseye_icon(True)

            for i in range(8):
                display.set_score(i, scores[i] if i < total_players else None)

            hw_keys = [20, 19, 18, 17, 16, 15]
            if not is_hunt_mode:
                act_p_idx = winner_idx if show_winner else (active_player - 1)
                act_target = player_targets[act_p_idx]

                marks_led = min(3, int((pump_levels[act_p_idx] / float(max_pump)) * 3.99))
                display.set_cricket_marks(act_p_idx, 20, marks_led)

                for hw_key in hw_keys:
                    if hasattr(display, 'CRICKET_TARGET_DISP') and hw_key in display.CRICKET_TARGET_DISP:
                        d_ten, d_unit = display.CRICKET_TARGET_DISP[hw_key]
                        if hw_key == 20:
                            t_str = f"{act_target:2d}"
                            display.set_disp_char(d_ten, t_str[0])
                            display.set_disp_char(d_unit, t_str[1])
                        else:
                            display.set_disp_char(d_ten, " ")
                            display.set_disp_char(d_unit, " ")
            else:
                for s_idx, hw_key in enumerate(hw_keys):
                    if s_idx < len(hunt_targets) - 1:
                        t_val = hunt_targets[s_idx]
                        if hasattr(display, 'CRICKET_TARGET_DISP') and hw_key in display.CRICKET_TARGET_DISP:
                            d_ten, d_unit = display.CRICKET_TARGET_DISP[hw_key]
                            t_str = f"{t_val:2d}"
                            display.set_disp_char(d_ten, t_str[0])
                            display.set_disp_char(d_unit, t_str[1])
                if 25 in hunt_targets:
                    display.set_bullseye_icon(True)

            display.set_temp_score(round_points)
            display.set_turn(round_num)
            display.set_dart_arrows(0 if show_winner else (3 - darts_thrown))
            display.update()
        except Exception:
            pass

    def rebuild_static_scene(is_berry_turn_flag):
        """Zeichnet Hintergrund, Kopfzeile, alle Karten, Beeren und Texte genau einmal bei Zustandsänderung."""
        nonlocal pulse_targets
        pulse_targets = []

        if bg_img:
            scene_surf.blit(bg_img, (0, 0))
        else:
            scene_surf.fill((0, 0, 0))

        draw_cyber_frame(scene_surf, top_x, top_y, top_w, top_h, cut=16)

        rnd_txt = f"Runde {round_num}/{max_rounds}" if is_hunt_mode else f"Runde {round_num} (Ziel: {target_splashes} Splashes)"
        head_str = f"FRUIT SPLASHER   •   {option.upper()}   •   {rnd_txt.upper()}"
        head_surf = _render_text_cached(title_font, head_str, HIGHLIGHT, max_width=top_w - 56)
        scene_surf.blit(head_surf, ((sw - head_surf.get_width()) // 2, top_y + int(sh * 0.013)))

        line_y = top_y + int(sh * 0.052)
        pygame.draw.line(scene_surf, NEON_GREEN, (top_x + 30, line_y), (top_x + top_w - 30, line_y), 2)
        pygame.draw.circle(scene_surf, HIGHLIGHT, (sw // 2, line_y), 4)

        active_prof = GOLDEN_BERRY if is_berry_turn_flag else BERRY_PROFILES[(active_player - 1) % len(BERRY_PROFILES)]
        p_title = "Bullseye-Berry" if is_berry_turn_flag else f"Spieler {active_player}"
        name_surf = _render_text_cached(big_font, f"▶  {p_title}  ◀", active_prof["color"])
        scene_surf.blit(name_surf, ((sw - name_surf.get_width()) // 2, top_y + int(sh * 0.062)))

        if not is_hunt_mode:
            sub_str = f"Triff Segment [ {player_targets[active_player - 1]} ] oder [ BULL ] zum Aufpumpen!   •   Pfeile: {darts_thrown}/3"
        else:
            sub_str = f"Runden-Punkte: {round_points}   •   Triff die markierten Beeren-Segmente!   •   Pfeile: {darts_thrown}/3"
        sub_surf = _render_text_cached(small_font, sub_str, NEON_CYAN)
        scene_surf.blit(sub_surf, ((sw - sub_surf.get_width()) // 2, top_y + int(sh * 0.132)))

        if not is_hunt_mode:
            for i in range(total_players):
                r_idx = i // cols
                c_idx = i % cols
                cx = grid_x + c_idx * (card_w + gap_jp)
                cur_cw = (top_x + top_w - cx) if (c_idx == cols - 1) else card_w
                cy = grid_y + r_idx * (card_h + 14)
                prof = GOLDEN_BERRY if (is_berry_game and i == total_players - 1) else BERRY_PROFILES[i % len(BERRY_PROFILES)]
                is_act = (i == active_player - 1)

                draw_cyber_player_card(scene_surf, cx, cy, cur_cw, card_h, prof["color"], is_act, cut=14, div_ratio=0.135)

                lbl = "Bullseye-Berry" if (is_berry_game and i == total_players - 1) else f"Spieler {i + 1}"
                t_s = _render_text_cached(scoreboard_font, lbl, prof["color"])
                scene_surf.blit(t_s, (cx + (cur_cw - t_s.get_width()) // 2, cy + int(card_h * 0.025)))

                badge_txt1 = _render_text_cached(tiny_font, f"ZIEL: {player_targets[i]}", HIGHLIGHT)
                badge_txt2 = _render_text_cached(tiny_font, "BULLSEYE AKTIV", (0, 220, 255))

                scene_surf.blit(badge_txt1, (cx + (cur_cw - badge_txt1.get_width()) // 2, cy + int(card_h * 0.16)))
                scene_surf.blit(badge_txt2, (cx + (cur_cw - badge_txt2.get_width()) // 2, cy + int(card_h * 0.24)))

                base_rad = int(min(cur_cw, card_h) * 0.135)
                bcx = cx + cur_cw // 2
                bcy = cy + int(card_h * 0.50)
                drawn_r = draw_berry_icon(scene_surf, bcx, bcy, base_rad, prof, pump_levels[i], max_pump, draw_pulse=False)
                if pump_levels[i] >= max_pump - 1:
                    pulse_targets.append((bcx, bcy, drawn_r, prof["color"]))

                bar_w = int(cur_cw * 0.80)
                bar_h = int(card_h * 0.075)
                bar_x = cx + (cur_cw - bar_w) // 2
                bar_y = cy + card_h - bar_h - int(card_h * 0.20)
                pygame.draw.rect(scene_surf, (30, 30, 40), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
                fill_w = int(bar_w * (pump_levels[i] / float(max_pump)))
                if fill_w > 0:
                    pygame.draw.rect(scene_surf, prof["color"], (bar_x, bar_y, fill_w, bar_h), border_radius=6)
                pygame.draw.rect(scene_surf, WHITE, (bar_x, bar_y, bar_w, bar_h), 1, border_radius=6)

                score_str = _render_text_cached(
                    tiny_font,
                    f"Splashes: {scores[i]}/{target_splashes}  |  Juice: {pump_levels[i]}/{max_pump}",
                    NEON_GREEN if scores[i] > 0 else (190, 190, 190)
                )
                scene_surf.blit(score_str, (cx + (cur_cw - score_str.get_width()) // 2, cy + card_h - int(card_h * 0.115)))
        else:
            for h_i in range(7):
                hx = top_x + h_i * (hunt_card_w + hunt_gap)
                cur_hw = (top_x + top_w - hx) if h_i == 6 else hunt_card_w
                t_num = hunt_targets[h_i]
                h_prof = hunt_profiles[h_i]
                is_gold = (t_num == 25)

                draw_cyber_player_card(scene_surf, hx, hunt_y, cur_hw, hunt_card_h, HIGHLIGHT if is_gold else h_prof["color"], is_gold, cut=10, div_ratio=0.22)

                num_lbl = "BULL" if is_gold else str(t_num)
                n_surf = _render_text_cached(big_font, num_lbl, HIGHLIGHT if is_gold else WHITE)
                scene_surf.blit(n_surf, (hx + (cur_hw - n_surf.get_width()) // 2, hunt_y + 8))

                draw_berry_icon(scene_surf, hx + cur_hw // 2, hunt_y + int(hunt_card_h * 0.54), int(cur_hw * 0.25), h_prof, 2, 7, draw_pulse=False)

                pts_lbl = "50/100" if is_gold else f"{t_num} Pkt"
                p_surf = _render_text_cached(small_font, pts_lbl, h_prof["color"])
                scene_surf.blit(p_surf, (hx + (cur_hw - p_surf.get_width()) // 2, hunt_y + hunt_card_h - int(sh * 0.05)))

            for i in range(total_players):
                px = top_x + i * (p_box_w + sb_gap)
                cur_pw = (top_x + top_w - px) if i == total_players - 1 else p_box_w
                prof = GOLDEN_BERRY if (is_berry_game and i == total_players - 1) else BERRY_PROFILES[i % len(BERRY_PROFILES)]
                is_act = (i == active_player - 1)

                draw_cyber_player_card(scene_surf, px, sb_y, cur_pw, box_h, prof["color"], is_act, cut=12, div_ratio=0.30)

                p_name = "Berry" if (is_berry_game and i == total_players - 1) else f"Spieler {i + 1}"
                pn_surf = _render_text_cached(scoreboard_font, p_name, prof["color"])
                scene_surf.blit(pn_surf, (px + (cur_pw - pn_surf.get_width()) // 2, sb_y + 10))

                sc_surf = _render_text_cached(big_font, str(scores[i]), HIGHLIGHT if is_act else WHITE)
                scene_surf.blit(sc_surf, (px + (cur_pw - sc_surf.get_width()) // 2, sb_y + int(box_h * 0.40)))

        if darts_thrown >= 3 and not is_berry_turn_flag and current_state == "GAME":
            block_hint = _render_text_cached(title_font, "Bitte Pfeile ziehen  ▶  IR-Sensor oder Spielerwechsel drücken!", RED_COL)
            bh_w = block_hint.get_width() + 36
            bh_h = block_hint.get_height() + 8
            bh_x = (sw - bh_w) // 2
            bh_y = int(sh * 0.586) if is_hunt_mode else int(sh * 0.848)
            pygame.draw.rect(scene_surf, (42, 14, 22), (bh_x, bh_y, bh_w, bh_h), border_radius=8)
            pygame.draw.rect(scene_surf, RED_COL, (bh_x, bh_y, bh_w, bh_h), 2, border_radius=8)
            scene_surf.blit(block_hint, (bh_x + 18, bh_y + 4))

        if current_state == "GAME" and not is_berry_turn_flag:
            draw_undo_redo_bar(scene_surf, sw, sh, len(undo_stack), len(redo_stack), undo_bar_font, hint_font)

    def start_win_sequence():
        nonlocal current_state, win_blink_step, win_blink_next_ms, scene_dirty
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
    champ_display_until, bot_timer = 0, 0
    combo_press_start = 0
    was_animating = False
    last_flip_ms = 0

    while running:
        dt_ms = clock.tick(60)
        if just_rebuilt_scene:
            # Verhindert Partikel-Sprung im ersten Frame direkt nach Treffer / Serial-Sync / Scene-Rebuild
            dt_ms = min(dt_ms, 20)
            just_rebuilt_scene = False
        # Physik auf 30-FPS-Einheiten normieren (gleich schnell, aber doppelt so flüssig & ohne Teleports)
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

        # Nicht-blockierende Sieges-Blink-Sequenz abarbeiten (12 Schritte = 6x AN/AUS à 250 ms)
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
                    # Nach Abschluss von TEST:OFF: Licht an, Lampen setzen & 7-Segment-Display komplett neu schreiben!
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
                    if is_hunt_mode and round_num >= max_rounds:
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
                    bot_targets = hunt_targets if is_hunt_mode else [player_targets[active_player - 1], 25]
                    raw_data = f"HIT:{get_bot_hit(bot_targets, mode, game_rng)}"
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
                p_profile = GOLDEN_BERRY if is_berrys_turn else BERRY_PROFILES[p_idx % len(BERRY_PROFILES)]

                if hit_segment == "MISS":
                    if sound_miss:
                        sound_miss.play()
                elif hit_segment != "-":
                    seg = int(hit_segment.replace("t", "").replace("d", "").replace("b", "25")) if hit_segment != "db" else 25
                    mult = 3 if "t" in hit_segment else (2 if ("d" in hit_segment or hit_segment == "db") else 1)

                    if not is_hunt_mode:
                        my_target = player_targets[p_idx]
                        pumped = 0

                        if seg == my_target:
                            pumped = mult
                        elif seg == 25:
                            pumped = mult
                            if is_battle_press and total_players > 1:
                                rivals = [i for i in range(total_players) if i != p_idx and pump_levels[i] > 0]
                                if rivals:
                                    victim = max(rivals, key=lambda i: (scores[i], pump_levels[i]))
                                    stolen = min(pump_levels[victim], mult)
                                    pump_levels[victim] -= stolen
                                    splash_banner_text = f"BERRY STEAL! -{stolen} bei Spieler {victim + 1}!"
                                    splash_banner_col = GOLDEN_BERRY["color"]
                                    splash_banner_until = now_ms + 2000

                        if pumped > 0:
                            pump_levels[p_idx] += pumped
                            round_points += pumped

                            if pump_levels[p_idx] >= max_pump:
                                pump_levels[p_idx] = 0
                                scores[p_idx] += 1
                                avail = [n for n in range(1, 21) if n not in player_targets]
                                player_targets[p_idx] = game_rng.choice(avail) if avail else game_rng.randint(1, 20)

                                spawn_splash(sw // 2, int(sh * 0.52), p_profile["color"], count=38)
                                splash_banner_text = "SPLASH! (+1)"
                                splash_banner_col = p_profile["color"]
                                splash_banner_until = now_ms + 2200
                                champ_display_until = now_ms + 1600
                                if sound_champ:
                                    sound_champ.play()
                            else:
                                spawn_splash(sw // 2, int(sh * 0.52), p_profile["color"], count=10 * mult)
                                if mult == 3 and sound_triple:
                                    sound_triple.play()
                                elif mult == 2 and sound_double:
                                    sound_double.play()
                                elif sound_single:
                                    sound_single.play()
                        else:
                            if sound_single:
                                sound_single.play()

                        if scores[p_idx] >= target_splashes:
                            winner_idx = p_idx
                            start_win_sequence()

                    else:
                        if seg in hunt_targets:
                            h_idx = hunt_targets.index(seg)
                            hit_prof = hunt_profiles[h_idx]
                            base_pts = 50 if seg == 25 else seg
                            pts = base_pts * mult
                            scores[p_idx] += pts
                            round_points += pts

                            # Bläschen direkt aus der getroffenen Beeren-Karte oben explodieren lassen
                            splash_x = top_x + h_idx * (hunt_card_w + hunt_gap) + hunt_card_w // 2
                            splash_y = hunt_y + int(hunt_card_h * 0.54)
                            spawn_splash(splash_x, splash_y, hit_prof["color"], count=32)
                            splash_banner_text = f"CRUSHED! +{pts} PTS"
                            splash_banner_col = hit_prof["color"]
                            splash_banner_until = now_ms + 1800

                            if seg != 25:
                                free_nums = [n for n in range(1, 21) if n not in hunt_targets]
                                if free_nums:
                                    hunt_targets[h_idx] = game_rng.choice(free_nums)
                                hunt_profiles[h_idx] = game_rng.choice(BERRY_PROFILES)

                            if seg == 25 or mult == 3:
                                if sound_champ:
                                    sound_champ.play()
                            elif mult == 2 and sound_double:
                                sound_double.play()
                            elif sound_single:
                                sound_single.play()
                        else:
                            if sound_single:
                                sound_single.play()

                darts_thrown += 1
                scene_dirty = True
                if is_hunt_mode and darts_thrown >= 3 and round_num >= max_rounds and active_player == total_players:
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
            # Falls noch im Blink-Zyklus abgebrochen/neu gestartet wird, TEST:OFF sauber beenden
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
                scores = [0] * total_players
                pump_levels = [0] * total_players
                used_reset = []
                player_targets = []
                for _ in range(total_players):
                    avail_r = [n for n in range(1, 21) if n not in used_reset]
                    pk_r = game_rng.choice(avail_r) if avail_r else game_rng.randint(1, 20)
                    used_reset.append(pk_r)
                    player_targets.append(pk_r)
                hunt_targets = game_rng.sample(range(1, 21), 6) + [25]
                particles.clear()
                undo_stack.clear()
                redo_stack.clear()
                pending_undo_cmd = None
                splash_banner_text = ""
                splash_banner_until = 0
                champ_display_until = 0
                darts_thrown, active_player, round_num, round_points, switch_delay_timer = 0, 1, 1, 0, 0
                piezo_block_until = 0
                current_state = "GAME"
                scene_dirty = True
                if display:
                    try:
                        display.set_bullseye_icon(True)
                    except Exception:
                        pass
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

        banner_active = (now_ms < splash_banner_until and bool(splash_banner_text))
        champ_active = (now_ms < champ_display_until and champ_img is not None)
        avatar_active = (is_berrys_turn and bool(avatar_frames))
        animating = bool(particles) or bool(pulse_targets) or banner_active or champ_active or avatar_active

        # Im statischen Zustand CPU & Web-Streamer entlasten (nur bei Änderung, Animation oder 500ms-Heartbeat zeichnen)
        if not scene_dirty and not animating and not was_animating and (now_ms - last_flip_ms < 500):
            continue

        screen.blit(scene_surf, (0, 0))

        if current_state in ["GAME", "ABORT_MENU", "WIN"]:
            if pulse_targets:
                pulse = int(abs(math.sin(now_ms * 0.015)) * 8)
                for bcx, bcy, drawn_r, p_col in pulse_targets:
                    pygame.draw.circle(screen, WHITE, (bcx, bcy), drawn_r + 7 + pulse, 2)
                    pygame.draw.circle(screen, p_col, (bcx, bcy), drawn_r + 4 + pulse, 2)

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
                b_box = _get_cached_banner(big_font, splash_banner_text, splash_banner_col)
                screen.blit(b_box, ((sw - b_box.get_width()) // 2, int(sh * 0.825) - 8))

            if avatar_active:
                idx_anim = int((math.sin(now_ms * 0.005) + 1.0) * 2.49)
                idx_anim = max(0, min(len(avatar_frames) - 1, idx_anim))
                screen.blit(avatar_frames[idx_anim], (int(sw * 0.78), int(sh * 0.38)))

            if champ_active:
                screen.blit(champ_img, ((sw - champ_img.get_width()) // 2, (sh - champ_img.get_height()) // 2))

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

                txt_head = _render_text_cached(win_font, "BERRY SPLASH!", NEON_GREEN)
                screen.blit(txt_head, ((sw - txt_head.get_width()) // 2, pop_y + int(pop_h * 0.08)))

                win_prof = GOLDEN_BERRY if (is_berry_game and winner_idx == total_players - 1) else BERRY_PROFILES[winner_idx % len(BERRY_PROFILES)]
                winner_name = "Bullseye-Berry" if (is_berry_game and winner_idx == total_players - 1) else f"Spieler {winner_idx + 1}"
                txt_winner = _render_text_cached(big_font, f"{winner_name} gewinnt!", win_prof["color"])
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
