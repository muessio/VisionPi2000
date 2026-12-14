# Datei: game_cyber_rallye.py
# Version: 1.2.2
# VisionPi2000 - Cyber Rallye (Static-Layer-Compositing, LRU-Caching, Wurfkorrektur ROT/GRAU & Non-Blocking Win-Refresh)

import pygame
import math
import os
import random
import time
from collections import OrderedDict

VERSION = "1.2.2"
GAMES = ["Cyber Rallye"]
OPTIONS = [
    "Sprint (500 km)",
    "Grand Prix (900 km)",
    "Battle-Rallye (600 km)"
]

RACER_COLORS = [
    (255, 0, 90),     # Spieler 1: Raspberry Pink
    (0, 180, 255),    # Spieler 2: Blueberry Cyan
    (235, 245, 255),  # Spieler 3: Snowberry White-Blue
    (255, 45, 45),    # Spieler 4: Strawberry Red
    (160, 50, 255),   # Spieler 5: Dewberry Purple
    (220, 0, 70),     # Spieler 6: Cherry
    (70, 100, 255),   # Spieler 7: Huckleberry Blue
    (210, 0, 180)     # Spieler 8: Mulberry Magenta
]
BERRY_COLOR = (255, 215, 0)

CHECKPOINT_TASKS = [
    {"id": "DOUBLE", "label": "Beliebiges DOUBLE treffen", "short": "DOUBLE"},
    {"id": "TRIPLE", "label": "Beliebiges TRIPLE treffen", "short": "TRIPLE"},
    {"id": "HIGH",   "label": "Zahl 15 bis 20 treffen",    "short": "15 - 20"},
    {"id": "ODD",    "label": "Ungerade Zahl treffen",     "short": "UNGERADE"}
]

SLOT_SYMBOLS = [
    {"id": "NITRO", "label": "NITRO",    "color": (0, 255, 157)},
    {"id": "TURBO", "label": "2x TURBO", "color": (0, 216, 255)},
    {"id": "EMP",   "label": "EMP",      "color": (255, 56, 76)},
    {"id": "PANNE", "label": "PANNE",    "color": (255, 165, 0)}
]

if not hasattr(pygame, "_vp2000_cache"):
    pygame._vp2000_cache = {}
_ASSET_CACHE = pygame._vp2000_cache
_frame_cache = OrderedDict()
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


def check_task_fulfilled(task_id, seg, mult):
    if task_id == "DOUBLE":
        return mult == 2
    elif task_id == "TRIPLE":
        return mult == 3
    elif task_id == "HIGH":
        return 15 <= seg <= 20
    elif task_id == "ODD":
        return (1 <= seg <= 20) and (seg % 2 == 1)
    return False


def get_bot_hit(cp_task, mode, rng=None):
    r_gen = rng if rng is not None else random
    diff = 1 if "Stufe 1" in mode else (2 if "Stufe 2" in mode else 3)
    hit_chance = 0.45 if diff == 1 else (0.70 if diff == 2 else 0.88)

    if cp_task is not None:
        tid = cp_task["id"]
        if r_gen.random() < hit_chance:
            if tid == "DOUBLE":
                return f"d{r_gen.choice([20, 16, 18, 12, 10])}"
            elif tid == "TRIPLE":
                return f"t{r_gen.choice([20, 19, 18])}"
            elif tid == "HIGH":
                return str(r_gen.randint(15, 20))
            elif tid == "ODD":
                return str(r_gen.choice([19, 17, 15, 13, 11, 9, 7, 5, 3, 1]))
        return str(r_gen.randint(1, 20))

    r = r_gen.random()
    if diff == 1:
        if r < 0.08:
            return "b"
        return str(r_gen.choice([20, 19, 18, 12, 5, 1, 7, 14]))
    elif diff == 2:
        if r < 0.12:
            return "b"
        elif r < 0.30:
            return f"t{r_gen.choice([20, 19, 18])}"
        elif r < 0.55:
            return f"d{r_gen.choice([20, 19, 18])}"
        return str(r_gen.choice([20, 19, 18, 17, 16]))
    else:
        if r < 0.14:
            return "db"
        elif r < 0.52:
            return f"t{r_gen.choice([20, 19])}"
        elif r < 0.78:
            return f"d{r_gen.choice([20, 19, 18])}"
        return "20"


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

    if "900" in option:
        target_km, stage_step, num_stages = 900, 150, 6
    elif "600" in option:
        target_km, stage_step, num_stages = 600, 100, 6
    else:
        target_km, stage_step, num_stages = 500, 100, 5
    is_battle = "Battle" in option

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
    sound_bust = _get_cached_sound("sounds/bust.wav")
    sound_victory = _get_cached_sound("sounds/victory.wav")

    hint_font = _get_cached_font(int(sh * 0.018))
    undo_bar_font = _get_cached_font(int(sh * 0.025))
    tiny_font = _get_cached_font(int(sh * 0.018))
    small_font = _get_cached_font(int(sh * 0.022))
    sb_font_size = int(sh * 0.028) if total_players <= 4 else int(sh * 0.021)
    scoreboard_font = _get_cached_font(sb_font_size)
    title_font = _get_cached_font(int(sh * 0.028))
    big_font = _get_cached_font(int(sh * 0.042))
    win_font = _get_cached_font(int(sh * 0.12) if sh <= 768 else int(sh * 0.15))

    HIGHLIGHT, WHITE, RED_COL, NEON_GREEN, NEON_CYAN = (255, 205, 45), (255, 255, 255), (255, 56, 76), (0, 255, 157), (0, 216, 255)

    # Layout-Konstanten einmalig berechnen & Assets vorwärmen
    top_w = int(sw * 0.90)
    top_x = (sw - top_w) // 2
    top_y = int(sh * 0.015)
    top_h = int(sh * 0.18)

    track_y = int(sh * 0.208)
    track_h = int(sh * 0.292)
    road_x = top_x + int(top_w * 0.06)
    road_w = int(top_w * 0.88)
    road_cy = track_y + int(track_h * 0.56)
    road_h = int(track_h * 0.26)

    cols = min(4, total_players)
    rows = math.ceil(total_players / float(cols))
    gap_c = 12
    card_w = (top_w - (cols - 1) * gap_c) // cols if cols > 1 else top_w
    grid_y = int(sh * 0.518)
    card_h = int(sh * (0.35 if rows == 1 else 0.180))

    sw_box, sh_box = int(sw * 0.56), int(sh * 0.28)
    sx_box, sy_box = (sw - sw_box) // 2, (sh - sh_box) // 2

    # Alle Rahmen & Spielerkarten beim Start vorwärmen (0 Cache-Misses im Rennen!)
    _get_cyber_frame_surface(top_w, top_h, cut=16)
    _get_cyber_frame_surface(top_w, track_h, cut=16)
    _get_cyber_frame_surface(sw_box, sh_box, cut=18)
    for i in range(total_players):
        c_idx = i % cols
        cx = top_x + c_idx * (card_w + gap_c)
        cur_cw = (top_x + top_w - cx) if (c_idx == cols - 1) else card_w
        p_col = BERRY_COLOR if (is_berry_game and i == total_players - 1) else RACER_COLORS[i % len(RACER_COLORS)]
        _get_cyber_player_card_surface(cur_cw, card_h, p_col, True, cut=12, div_ratio=0.26)
        _get_cyber_player_card_surface(cur_cw, card_h, p_col, False, cut=12, div_ratio=0.26)

    # Opaker Hintergrund-Composite-Buffer (verhindert per-Frame Alpha-Overdraw auf dem Pi 4B)
    scene_surf = _to_display_opaque(pygame.Surface((sw, sh)))
    scene_dirty = True

    def reset_match_state():
        return (
            [0] * total_players,          # km_scores
            [0] * total_players,          # stages_cleared (0..num_stages-1)
            [None] * total_players,       # cp_tasks (None or dict)
            [False] * total_players,      # turbo_active (2x für aktuelle/nächste Aufnahme)
            0, 1, 1, 0, 0, 0, 0           # darts_thrown, active_player, round_num, round_points, switch_delay_timer, piezo_block_until, winner_idx
        )

    (km_scores, stages_cleared, cp_tasks, turbo_active,
     darts_thrown, active_player, round_num, round_points,
     switch_delay_timer, piezo_block_until, winner_idx) = reset_match_state()

    undo_stack = []
    redo_stack = []
    pending_undo_cmd = None
    pending_undo_at = 0
    combo_guard_until = 0

    banner_text, banner_col, banner_until = "", HIGHLIGHT, 0
    slot_anim_start, slot_anim_until = 0, 0
    slot_result_sym = None
    slot_result_text = ""

    win_blink_step = -1
    win_blink_next_ms = 0

    def _capture_turn_snapshot():
        return (
            km_scores[:],
            stages_cleared[:],
            [dict(t) if t is not None else None for t in cp_tasks],
            turbo_active[:],
            darts_thrown,
            round_points
        )

    def _restore_turn_snapshot(snap):
        nonlocal km_scores, stages_cleared, cp_tasks, turbo_active, darts_thrown, round_points
        nonlocal switch_delay_timer, slot_anim_until, banner_until, scene_dirty
        km_scores = snap[0][:]
        stages_cleared = snap[1][:]
        cp_tasks = [dict(t) if t is not None else None for t in snap[2]]
        turbo_active = snap[3][:]
        darts_thrown = snap[4]
        round_points = snap[5]
        switch_delay_timer = 0
        slot_anim_until = 0
        banner_until = 0
        scene_dirty = True
        if ser:
            try:
                ser.write(b"LAMP:PLAYER:2\n" if darts_thrown >= 3 else b"LAMP:PLAYER:1\n")
                ser.flush()
            except Exception:
                pass
        sync_hw_display()

    def set_banner(text, col, duration=2000):
        nonlocal banner_text, banner_col, banner_until
        banner_text, banner_col = text, col
        banner_until = pygame.time.get_ticks() + duration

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
            act_disp_idx = winner_idx if show_winner else (active_player - 1)
            display.set_active_player(act_disp_idx)
            if hasattr(display, 'set_cricket_active_player'):
                display.set_cricket_active_player(act_disp_idx)
            display.set_bullseye_icon(False)

            for i in range(8):
                display.set_score(i, km_scores[i] if i < total_players else None)

            hw_keys = [20, 19, 18, 17, 16, 15]

            # 1. Etappen-LEDs für ALLE Spieler gleichzeitig (Drittel-Fortschritt)
            for p_idx in range(total_players):
                p_km = km_scores[p_idx]
                p_cleared = stages_cleared[p_idx]

                for s_idx, hw_key in enumerate(hw_keys):
                    if s_idx < num_stages:
                        if s_idx < p_cleared or (s_idx == num_stages - 1 and p_km >= target_km):
                            marks = 3
                        elif s_idx == p_cleared:
                            stage_prog = p_km - (s_idx * stage_step)
                            if stage_prog >= (stage_step * 2) / 3.0:
                                marks = 2
                            elif stage_prog >= stage_step / 3.0:
                                marks = 1
                            else:
                                marks = 0
                        else:
                            marks = 0

                        display.set_cricket_marks(p_idx, hw_key, marks)

            # 2. Grüne Etappen-Nummern (1..5 bzw. 1..6) NACH set_cricket_marks setzen
            for s_idx, hw_key in enumerate(hw_keys):
                if hasattr(display, 'CRICKET_TARGET_DISP') and hw_key in display.CRICKET_TARGET_DISP:
                    d_ten, d_unit = display.CRICKET_TARGET_DISP[hw_key]
                    if s_idx < num_stages:
                        st_str = f"{s_idx + 1:2d}"
                        display.set_disp_char(d_ten, st_str[0])
                        display.set_disp_char(d_unit, st_str[1])
                    else:
                        display.set_disp_char(d_ten, " ")
                        display.set_disp_char(d_unit, " ")

            display.set_temp_score(round_points)
            display.set_turn(round_num)
            display.set_dart_arrows(0 if show_winner else (3 - darts_thrown))
            display.update()
        except Exception:
            pass

    def start_win_sequence():
        nonlocal current_state, win_blink_step, win_blink_next_ms, scene_dirty
        current_state = "WIN"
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

    def rebuild_static_scene(is_berry_turn_flag):
        """Zeichnet Hintergrund, Kopfzeile, Neon-Highway, Spieler-Karten & Hinweise genau einmal bei Zustandsänderung."""
        if bg_img:
            scene_surf.blit(bg_img, (0, 0))
        else:
            scene_surf.fill((0, 0, 0))

        # --- 1. TOP HEADER (90% BREITE) ---
        draw_cyber_frame(scene_surf, top_x, top_y, top_w, top_h, cut=16)

        head_str = f"CYBER RALLYE   •   {option.upper()}   •   RUNDE {round_num}"
        head_surf = _render_text_cached(title_font, head_str, HIGHLIGHT, max_width=top_w - 56)
        scene_surf.blit(head_surf, ((sw - head_surf.get_width()) // 2, top_y + int(sh * 0.012)))

        line_y = top_y + int(sh * 0.050)
        pygame.draw.line(scene_surf, NEON_GREEN, (top_x + 30, line_y), (top_x + top_w - 30, line_y), 2)
        pygame.draw.circle(scene_surf, HIGHLIGHT, (sw // 2, line_y), 4)

        act_idx = active_player - 1
        act_col = BERRY_COLOR if is_berry_turn_flag else RACER_COLORS[act_idx % len(RACER_COLORS)]
        p_title = "Bullseye-Berry" if is_berry_turn_flag else f"Spieler {active_player}"
        name_surf = _render_text_cached(big_font, f"▶  {p_title}  ◀", act_col)
        scene_surf.blit(name_surf, ((sw - name_surf.get_width()) // 2, top_y + int(sh * 0.060)))

        if cp_tasks[act_idx] is not None:
            sub_str = f"CHECKPOINT-AUFGABE: {cp_tasks[act_idx]['label']}   •   BULL = Cyber-Slot   •   Pfeile: {darts_thrown}/3"
            sub_col = RED_COL
        else:
            turbo_txt = "  [TURBO 2x AKTIV!]" if turbo_active[act_idx] else ""
            sub_str = f"Strecke frei! Punkte = km{turbo_txt}   •   BULL = Cyber-Slot   •   Pfeile: {darts_thrown}/3"
            sub_col = NEON_CYAN
        sub_surf = _render_text_cached(small_font, sub_str, sub_col, max_width=top_w - 40)
        scene_surf.blit(sub_surf, ((sw - sub_surf.get_width()) // 2, top_y + int(sh * 0.128)))

        # --- 2. NEON HIGHWAY STRECKENKARTE ---
        draw_cyber_frame(scene_surf, top_x, track_y, top_w, track_h, cut=16)

        pygame.draw.rect(scene_surf, (14, 28, 44), (road_x, road_cy - road_h // 2, road_w, road_h), border_radius=8)
        pygame.draw.rect(scene_surf, NEON_CYAN, (road_x, road_cy - road_h // 2, road_w, road_h), 2, border_radius=8)

        for dx in range(road_x + 15, road_x + road_w - 15, 32):
            pygame.draw.line(scene_surf, (50, 120, 140), (dx, road_cy), (min(dx + 16, road_x + road_w - 10), road_cy), 2)

        for cp_i in range(1, num_stages + 1):
            cp_km = cp_i * stage_step
            px = road_x + int(road_w * (cp_km / float(target_km)))
            is_finish = (cp_i == num_stages)
            cp_col = NEON_GREEN if is_finish else HIGHLIGHT
            pygame.draw.line(scene_surf, cp_col, (px, road_cy - road_h // 2 - 14), (px, road_cy + road_h // 2 + 10), 3 if is_finish else 2)
            lbl = "ZIEL" if is_finish else f"CP{cp_i}"
            lbl_s = _render_text_cached(tiny_font, lbl, cp_col)
            scene_surf.blit(lbl_s, (px - lbl_s.get_width() // 2, road_cy - road_h // 2 - 32))
            km_s = _render_text_cached(tiny_font, f"{cp_km}km", (150, 175, 195))
            scene_surf.blit(km_s, (px - km_s.get_width() // 2, road_cy + road_h // 2 + 14))

        for i in range(total_players):
            p_col = BERRY_COLOR if (is_berry_game and i == total_players - 1) else RACER_COLORS[i % len(RACER_COLORS)]
            prog = km_scores[i] / float(target_km)
            mx = road_x + int(road_w * prog)
            lane_off = ((i % 4) - 1.5) * int(road_h * 0.22)
            my = int(road_cy + lane_off)
            rad = 12 if i == act_idx else 9
            if i == act_idx:
                pygame.draw.circle(scene_surf, WHITE, (mx, my), rad + 3, 2)
            pygame.draw.circle(scene_surf, p_col, (mx, my), rad)
            tag = "B" if (is_berry_game and i == total_players - 1) else str(i + 1)
            tag_s = _render_text_cached(tiny_font, tag, (0, 0, 0))
            scene_surf.blit(tag_s, tag_s.get_rect(center=(mx, my)))

        # --- 3. SPIELER-KARTEN UNTEN ---
        for i in range(total_players):
            r_idx, c_idx = i // cols, i % cols
            cx = top_x + c_idx * (card_w + gap_c)
            cur_cw = (top_x + top_w - cx) if (c_idx == cols - 1) else card_w
            cy = grid_y + r_idx * (card_h + 12)
            p_col = BERRY_COLOR if (is_berry_game and i == total_players - 1) else RACER_COLORS[i % len(RACER_COLORS)]
            is_act = (i == act_idx)

            draw_cyber_player_card(scene_surf, cx, cy, cur_cw, card_h, p_col, is_act, cut=12, div_ratio=0.26)

            lbl = "Bullseye-Berry" if (is_berry_game and i == total_players - 1) else f"Spieler {i + 1}"
            n_s = _render_text_cached(scoreboard_font, lbl, p_col)
            scene_surf.blit(n_s, (cx + (cur_cw - n_s.get_width()) // 2, cy + int(card_h * 0.04)))

            km_s = _render_text_cached(big_font, f"{km_scores[i]} km", HIGHLIGHT if is_act else WHITE)
            scene_surf.blit(km_s, (cx + (cur_cw - km_s.get_width()) // 2, cy + int(card_h * 0.34)))

            if cp_tasks[i] is not None:
                st_txt, st_col = f"STOP: {cp_tasks[i]['short']}", RED_COL
            elif turbo_active[i]:
                st_txt, st_col = "TURBO 2x AKTIV", NEON_CYAN
            else:
                st_txt, st_col = f"Etappe {min(num_stages, stages_cleared[i] + 1)}/{num_stages}", NEON_GREEN
            st_s = _render_text_cached(tiny_font, st_txt, st_col)
            scene_surf.blit(st_s, (cx + (cur_cw - st_s.get_width()) // 2, cy + int(card_h * 0.74)))

        if darts_thrown >= 3 and not is_berry_turn_flag and current_state == "GAME":
            block_hint = _render_text_cached(title_font, "Bitte Pfeile ziehen  ▶  IR-Sensor oder Spielerwechsel drücken!", RED_COL)
            bh_w, bh_h = block_hint.get_width() + 36, block_hint.get_height() + 8
            bh_x, bh_y = (sw - bh_w) // 2, int(sh * 0.852)
            pygame.draw.rect(scene_surf, (42, 14, 22), (bh_x, bh_y, bh_w, bh_h), border_radius=8)
            pygame.draw.rect(scene_surf, RED_COL, (bh_x, bh_y, bh_w, bh_h), 2, border_radius=8)
            scene_surf.blit(block_hint, (bh_x + 18, bh_y + 4))

        if current_state == "GAME" and not is_berry_turn_flag:
            draw_undo_redo_bar(scene_surf, sw, sh, len(undo_stack), len(redo_stack), undo_bar_font, hint_font)

    sync_hw_display()

    running, clock, current_state = True, pygame.time.Clock(), "GAME"
    bot_timer, combo_press_start = 0, 0
    was_animating = False
    last_flip_ms = 0

    while running:
        clock.tick(60)
        now = pygame.time.get_ticks()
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
            combo_guard_until = now + 300
            if combo_press_start == 0:
                combo_press_start = now
            elif now - combo_press_start >= 3000:
                current_state = "ABORT_MENU"
                scene_dirty = True
                combo_press_start = 0
                raw_data = None
        else:
            combo_press_start = 0

        # Nicht-blockierende Sieges-Blink-Sequenz (12 Schritte = 6x AN/AUS à 250 ms)
        if current_state == "WIN" and win_blink_step >= 0 and now >= win_blink_next_ms:
            try:
                if win_blink_step < 12:
                    turn_on = (win_blink_step % 2 == 0)
                    if display:
                        display.set_light(turn_on)
                    if ser:
                        ser.write(b"TEST:ON\n" if turn_on else b"TEST:OFF\n")
                        ser.flush()
                    win_blink_step += 1
                    win_blink_next_ms = now + 250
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
            # 3er-Kombi-Schutz für Wurfkorrektur (ROT = Undo, GRAU = Redo; BLAU bricht laufende Erkennung sofort ab)
            if raw_data == "BTN:BLUE":
                pending_undo_cmd = None
                combo_guard_until = now + 300
                raw_data = None
            elif raw_data in ("BTN:RED", "BTN:GREY") and not is_berrys_turn:
                if now < combo_guard_until:
                    pending_undo_cmd = None
                elif pending_undo_cmd is not None and pending_undo_cmd != raw_data:
                    pending_undo_cmd = None
                    combo_guard_until = now + 300
                else:
                    pending_undo_cmd = raw_data
                    pending_undo_at = now + 140
                raw_data = None

            if pending_undo_cmd is not None and now >= pending_undo_at:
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
                switch_delay_timer = now
                raw_data = None
            elif raw_data == "IR:DETECT":
                if darts_thrown >= 3 and not is_berrys_turn:
                    switch_delay_timer = now + 1000
                raw_data = None

            if is_berrys_turn and darts_thrown >= 3 and switch_delay_timer == 0 and now >= slot_anim_until:
                if bot_timer == 0:
                    bot_timer = now + 1000
                elif now > bot_timer:
                    switch_delay_timer = now + 1000
                    bot_timer = 0

            if switch_delay_timer > 0 and now >= switch_delay_timer:
                prev_idx = active_player - 1
                if turbo_active[prev_idx] and darts_thrown > 0:
                    turbo_active[prev_idx] = False
                switch_delay_timer, darts_thrown, round_points = 0, 0, 0
                undo_stack.clear()
                redo_stack.clear()
                pending_undo_cmd = None
                piezo_block_until = now + 1500
                if active_player == total_players:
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

            if is_berrys_turn and switch_delay_timer == 0 and darts_thrown < 3 and now >= slot_anim_until:
                if bot_timer == 0:
                    bot_timer = now + game_rng.randint(1100, 1650)
                elif now > bot_timer:
                    raw_data = f"HIT:{get_bot_hit(cp_tasks[active_player - 1], mode, game_rng)}"
                    bot_timer = 0

            if raw_data == "MISS:1" and now < piezo_block_until:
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
                    seg = 25 if hit_segment in ("b", "db") else int(hit_segment.replace("t", "").replace("d", ""))
                    mult = 3 if "t" in hit_segment else (2 if ("d" in hit_segment or hit_segment == "db") else 1)

                    if seg == 25:
                        # BULLSEYE -> CYBER-SLOT (BOXENSTOPP)
                        picked = game_rng.choices(SLOT_SYMBOLS, weights=[35, 30, 20, 15], k=1)[0]
                        slot_result_sym = picked
                        slot_anim_start = now
                        slot_anim_until = now + 1800

                        if picked["id"] == "NITRO":
                            bonus = 100 if mult == 2 else 60
                            if cp_tasks[p_idx] is not None:
                                cp_tasks[p_idx] = None
                                stages_cleared[p_idx] += 1
                            km_scores[p_idx] = min(target_km, km_scores[p_idx] + bonus)
                            round_points += bonus
                            slot_result_text = f"NITRO-BOOST! +{bonus} km"
                            if sound_champ:
                                sound_champ.play()
                        elif picked["id"] == "TURBO":
                            turbo_active[p_idx] = True
                            slot_result_text = "TURBO 2x AKTIV!"
                            if sound_triple:
                                sound_triple.play()
                        elif picked["id"] == "EMP":
                            rivals = [i for i in range(total_players) if i != p_idx and km_scores[i] > 0]
                            if rivals:
                                leader = max(rivals, key=lambda i: km_scores[i])
                                km_scores[leader] = max(0, km_scores[leader] - 40)
                                slot_result_text = f"EMP! Spieler {leader + 1} -40 km"
                            else:
                                km_scores[p_idx] = min(target_km, km_scores[p_idx] + 40)
                                round_points += 40
                                slot_result_text = "EMP-SCHILD! +40 km"
                            if sound_double:
                                sound_double.play()
                        else:
                            slot_result_text = "MOTORSCHADEN! 0 Bonus"
                            if sound_bust:
                                sound_bust.play()

                        set_banner(slot_result_text, picked["color"], 2200)

                    else:
                        gained_km = 0
                        if cp_tasks[p_idx] is not None:
                            if check_task_fulfilled(cp_tasks[p_idx]["id"], seg, mult):
                                cp_tasks[p_idx] = None
                                stages_cleared[p_idx] += 1
                                gained_km = (seg * mult) * (2 if turbo_active[p_idx] else 1)
                                set_banner(f"CHECKPOINT GEKNACKT! +{gained_km} km", NEON_GREEN, 2000)
                                if sound_champ:
                                    sound_champ.play()
                            else:
                                set_banner(f"SCHRANKE ZU! ({cp_tasks[p_idx]['short']})", RED_COL, 1400)
                                if sound_miss:
                                    sound_miss.play()
                        else:
                            gained_km = (seg * mult) * (2 if turbo_active[p_idx] else 1)
                            if mult == 3 and sound_triple:
                                sound_triple.play()
                            elif mult == 2 and sound_double:
                                sound_double.play()
                            elif sound_single:
                                sound_single.play()

                        if gained_km > 0:
                            old_km = km_scores[p_idx]
                            new_km = old_km + gained_km
                            next_cp_km = (stages_cleared[p_idx] + 1) * stage_step

                            if next_cp_km < target_km and new_km >= next_cp_km:
                                km_scores[p_idx] = next_cp_km
                                round_points += (next_cp_km - old_km)
                                cp_tasks[p_idx] = game_rng.choice(CHECKPOINT_TASKS)
                                set_banner(f"CHECKPOINT {stages_cleared[p_idx] + 1}: {cp_tasks[p_idx]['short']}!", HIGHLIGHT, 2200)
                            else:
                                km_scores[p_idx] = min(target_km, new_km)
                                round_points += (km_scores[p_idx] - old_km)

                            if is_battle and total_players > 1:
                                for r_i in range(total_players):
                                    if r_i != p_idx and old_km < km_scores[r_i] <= km_scores[p_idx]:
                                        km_scores[r_i] = max(0, km_scores[r_i] - 30)
                                        set_banner(f"CRASH! Spieler {r_i + 1} -30 km!", RED_COL, 1800)

                    if km_scores[p_idx] >= target_km:
                        winner_idx = p_idx
                        undo_stack.clear()
                        redo_stack.clear()
                        start_win_sequence()

                darts_thrown += 1
                scene_dirty = True
                if current_state == "GAME":
                    if darts_thrown == 3 and ser:
                        try:
                            ser.write(b"LAMP:PLAYER:2\n")
                            ser.flush()
                        except Exception:
                            pass
                    sync_hw_display()

        elif current_state == "WIN" and raw_data in ["BTN:PLAYER", "BTN:START"]:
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
                (km_scores, stages_cleared, cp_tasks, turbo_active,
                 darts_thrown, active_player, round_num, round_points,
                 switch_delay_timer, piezo_block_until, winner_idx) = reset_match_state()
                undo_stack.clear()
                redo_stack.clear()
                pending_undo_cmd = None
                banner_text = ""
                banner_until = 0
                slot_anim_until = 0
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
            last_flip_ms = now
            continue

        if scene_dirty:
            rebuild_static_scene(is_berrys_turn)

        slot_active = (now < slot_anim_until and slot_result_sym is not None)
        banner_active = (now < banner_until and bool(banner_text) and not slot_active)
        avatar_active = (is_berrys_turn and bool(avatar_frames))
        animating = slot_active or banner_active or avatar_active

        if not scene_dirty and not animating and not was_animating and (now - last_flip_ms < 500):
            continue

        screen.blit(scene_surf, (0, 0))

        # --- 4. CYBER-SLOT ANIMATION BEI BULLSEYE ---
        if slot_active:
            draw_cyber_frame(screen, sx_box, sy_box, sw_box, sh_box, cut=18)

            sl_head = _render_text_cached(title_font, "CYBER-SLOT  •  BOXENSTOPP", HIGHLIGHT)
            screen.blit(sl_head, ((sw - sl_head.get_width()) // 2, sy_box + 14))

            elapsed = now - slot_anim_start
            reel_w = int(sw_box * 0.26)
            reel_h = int(sh_box * 0.38)
            reel_y = sy_box + int(sh_box * 0.28)
            for r_i in range(3):
                rx = sx_box + int(sw_box * (0.08 + r_i * 0.29))
                locked = elapsed > (450 + r_i * 300)
                sym = slot_result_sym if locked else SLOT_SYMBOLS[(now // 60 + r_i) % len(SLOT_SYMBOLS)]
                pygame.draw.rect(screen, (12, 26, 40), (rx, reel_y, reel_w, reel_h), border_radius=8)
                pygame.draw.rect(screen, sym["color"], (rx, reel_y, reel_w, reel_h), 3, border_radius=8)
                r_s = _render_text_cached(small_font, sym["label"], sym["color"])
                screen.blit(r_s, r_s.get_rect(center=(rx + reel_w // 2, reel_y + reel_h // 2)))

            if elapsed > 1100:
                res_s = _render_text_cached(title_font, slot_result_text, slot_result_sym["color"])
                screen.blit(res_s, ((sw - res_s.get_width()) // 2, sy_box + sh_box - int(sh_box * 0.22)))

        if banner_active:
            b_box = _get_cached_banner(big_font, banner_text, banner_col)
            screen.blit(b_box, ((sw - b_box.get_width()) // 2, int(sh * 0.825) - 8))

        if avatar_active:
            idx_anim = max(0, min(len(avatar_frames) - 1, int((math.sin(now * 0.005) + 1.0) * 2.49)))
            screen.blit(avatar_frames[idx_anim], (int(sw * 0.78), int(sh * 0.24)))

        # --- 6. ABORT & WIN OVERLAYS ---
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

            txt_head = _render_text_cached(win_font, "ZIEL ERREICHT!", NEON_GREEN)
            screen.blit(txt_head, ((sw - txt_head.get_width()) // 2, pop_y + int(pop_h * 0.08)))

            win_col = BERRY_COLOR if (is_berry_game and winner_idx == total_players - 1) else RACER_COLORS[winner_idx % len(RACER_COLORS)]
            winner_name = "Bullseye-Berry" if (is_berry_game and winner_idx == total_players - 1) else f"Spieler {winner_idx + 1}"
            txt_winner = _render_text_cached(big_font, f"{winner_name} gewinnt die Rallye!", win_col)
            screen.blit(txt_winner, ((sw - txt_winner.get_width()) // 2, pop_y + int(pop_h * 0.42)))
            pygame.draw.line(screen, NEON_GREEN, (pop_x + 50, pop_y + int(pop_h * 0.56)), (pop_x + pop_w - 50, pop_y + int(pop_h * 0.56)), 2)

            txt_start = _render_text_cached(title_font, "▶  START = Spiel neu starten  ◀", NEON_GREEN)
            screen.blit(txt_start, ((sw - txt_start.get_width()) // 2, pop_y + int(pop_h * 0.66)))
            txt_end = _render_text_cached(title_font, "▶  SPIELERWECHSEL = Hauptmenü  ◀", RED_COL)
            screen.blit(txt_end, ((sw - txt_end.get_width()) // 2, pop_y + int(pop_h * 0.80)))

        pygame.display.flip()
        scene_dirty = False
        was_animating = animating
        last_flip_ms = now
