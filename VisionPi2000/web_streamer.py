# Datei: web_streamer.py
# Version: 1.1.12
# Ultra-leichter HTTP-Streamer (Hybrid, Double-Buffered, Auto-Reconnect, Keep-Alive & Dynamische Web-Remote-Priorität)

import http.server
import socketserver
import socket
import threading
import time
import io
import os
from collections import deque
from urllib.parse import urlparse, parse_qs
import pygame

VERSION = "1.1.12"
PORT = 8080

FRAME_INTERVAL_NORMAL = 0.09   # ~11 FPS im Spiel & bei Animationen
FRAME_INTERVAL_REMOTE = 0.16   # ~6 FPS für 5 Sekunden nach einem Remote-Tastendruck
REMOTE_PRIORITY_WINDOW = 5.0   # Sekunden mit gedrosseltem Stream für flüssige Bedienung
MAX_CLIENTS = 2

latest_jpeg = None
frame_id = 0
frame_condition = threading.Condition()

active_clients = 0
clients_lock = threading.Lock()

_write_surface = None
_read_surface = None
_raw_event = threading.Event()
_raw_lock = threading.Lock()
_last_capture_time = 0.0
_last_remote_press_time = 0.0
_force_next_frame = False

_cached_header_bytes = None

# Virtuelle Tasten-Queue für die Web-Fernbedienung (100% Thread-sicher)
VALID_REMOTE_BUTTONS = {"RED", "BLUE", "GREY", "START", "PLAYER", "COMBO"}
_remote_btn_queue = deque(maxlen=16)
_remote_btn_lock = threading.Lock()


def push_remote_button(key_name):
    global _last_remote_press_time, _force_next_frame
    k = str(key_name or "").strip().upper()
    if k not in VALID_REMOTE_BUTTONS:
        return False
    with _remote_btn_lock:
        _remote_btn_queue.append(f"BTN:{k}")
    _last_remote_press_time = time.time()
    _force_next_frame = True
    return True


def has_remote_buttons():
    with _remote_btn_lock:
        return len(_remote_btn_queue) > 0


def pop_remote_button():
    with _remote_btn_lock:
        if _remote_btn_queue:
            return _remote_btn_queue.popleft()
    return None


def clear_remote_buttons():
    with _remote_btn_lock:
        _remote_btn_queue.clear()


def get_header_bytes():
    global _cached_header_bytes
    if _cached_header_bytes is not None:
        return _cached_header_bytes
    for name in ["header.png", "Header.png", "HEADER.png"]:
        if os.path.exists(name):
            try:
                with open(name, "rb") as f:
                    _cached_header_bytes = f.read()
                return _cached_header_bytes
            except Exception:
                pass
    try:
        for f in os.listdir("."):
            if f.lower() == "header.png":
                with open(f, "rb") as fp:
                    _cached_header_bytes = fp.read()
                return _cached_header_bytes
    except Exception:
        pass
    return None


def _encoder_worker():
    """Hintergrund-Thread mit Keep-Alive und optimierter Stream-Auflösung gegen WLAN-Bufferbloat."""
    global latest_jpeg, frame_id, _read_surface
    scaled_surface = None
    jpeg_buffer = io.BytesIO()

    while True:
        # Timeout von 1 Sekunde: Falls die Lobby blockiert, schickt er das letzte Bild als Keep-Alive
        _raw_event.wait(timeout=1.0)
        _raw_event.clear()

        if active_clients <= 0:
            continue

        with _raw_lock:
            src = _read_surface

        if src is None:
            continue

        try:
            sw, sh = src.get_width(), src.get_height()
            is_16_9 = (sw / float(sh)) > 1.5

            # Kompakte Stream-Auflösung halbiert CPU- & WLAN-Last und verhindert träge Remote-Klicks
            if is_16_9 and (sw > 960 or sh > 540):
                target_size = (960, 540)
            elif (not is_16_9) and (sw > 800 or sh > 600):
                target_size = (800, 600)
            else:
                target_size = None

            if target_size is not None:
                if scaled_surface is None or scaled_surface.get_size() != target_size:
                    scaled_surface = pygame.Surface(target_size, 0, 24)
                pygame.transform.scale(src, target_size, scaled_surface)
                encode_surf = scaled_surface
            else:
                encode_surf = src

            jpeg_buffer.seek(0)
            jpeg_buffer.truncate(0)
            pygame.image.save(encode_surf, jpeg_buffer, "frame.jpg")
            jpg_bytes = jpeg_buffer.getvalue()

            with frame_condition:
                latest_jpeg = jpg_bytes
                frame_id += 1
                frame_condition.notify_all()
        except Exception:
            pass


class StreamHandler(http.server.BaseHTTPRequestHandler):
    timeout = 5.0

    def setup(self):
        super().setup()
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except Exception:
            pass

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        global active_clients
        try:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path.startswith("/stream.html"):
                html = """<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>VisionPi2000 • Live &amp; Web-Remote</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <style>
        :root {
            --bg-deep: #06111c;
            --neon-green: #00ff9d;
            --neon-cyan: #00d8ff;
            --neon-red: #ff384c;
            --gold-bright: #ffe066;
        }
        * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
        body {
            background-color: var(--bg-deep);
            background-image:
                radial-gradient(circle at 50% 45%, rgba(0, 180, 120, 0.16) 0%, rgba(6, 17, 28, 0.96) 70%),
                repeating-linear-gradient(0deg, rgba(0, 255, 157, 0.03) 0px, rgba(0, 255, 157, 0.03) 1px, transparent 1px, transparent 40px),
                repeating-linear-gradient(90deg, rgba(0, 216, 255, 0.03) 0px, rgba(0, 216, 255, 0.03) 1px, transparent 1px, transparent 40px);
            color: #ffffff;
            font-family: 'Segoe UI', Arial, sans-serif;
            margin: 0;
            padding: 10px 14px 20px 14px;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            align-items: center;
        }
        .header-wrap {
            width: 100%;
            max-width: 1280px;
            display: flex;
            flex-direction: column;
            align-items: center;
            margin-bottom: 8px;
        }
        .header-logo {
            max-height: 85px;
            max-width: 85vw;
            width: auto;
            height: auto;
            filter: drop-shadow(0 4px 14px rgba(0, 255, 157, 0.35));
        }
        .header-fallback {
            display: none;
            font-size: 1.5rem;
            font-weight: 900;
            letter-spacing: 1.5px;
            color: #ffffff;
            text-shadow: 0 2px 10px rgba(0, 216, 255, 0.45);
        }
        .live-pill {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            margin-top: 6px;
            padding: 4px 14px;
            border-radius: 999px;
            background: rgba(8, 28, 44, 0.85);
            border: 2px solid var(--neon-green);
            box-shadow: 0 0 14px rgba(0, 255, 157, 0.35);
            font-weight: 800;
            font-size: 0.8rem;
            letter-spacing: 1px;
            color: var(--gold-bright);
        }
        .live-dot {
            width: 9px;
            height: 9px;
            border-radius: 50%;
            background: var(--neon-red);
            box-shadow: 0 0 10px var(--neon-red);
            animation: pulse 1.2s infinite ease-in-out;
        }
        @keyframes pulse {
            0%, 100% { transform: scale(1); opacity: 1; }
            50% { transform: scale(1.35); opacity: 0.55; }
        }
        .cyber-frame {
            position: relative;
            padding: 8px;
            background: linear-gradient(135deg, var(--neon-red) 0%, var(--neon-green) 28%, var(--neon-cyan) 72%, var(--neon-red) 100%);
            clip-path: polygon(
                18px 0, calc(100% - 18px) 0,
                100% 18px, 100% calc(100% - 18px),
                calc(100% - 18px) 100%, 18px 100%,
                0 calc(100% - 18px), 0 18px
            );
            box-shadow: 0 0 30px rgba(0, 255, 157, 0.30);
            max-width: 96vw;
        }
        .cyber-inner {
            background: #050c14;
            padding: 6px;
            clip-path: polygon(
                14px 0, calc(100% - 14px) 0,
                100% 14px, 100% calc(100% - 14px),
                calc(100% - 14px) 100%, 14px 100%,
                0 calc(100% - 14px), 0 14px
            );
        }
        img.stream-view {
            display: block;
            max-width: 92vw;
            max-height: 75vh;
            width: auto;
            height: auto;
            border-radius: 6px;
            transition: max-height 0.2s ease;
        }
        body:not(.tv-mode) img.stream-view {
            max-height: 54vh;
        }
        body.tv-mode .remote-panel {
            display: none;
        }
        body.stream-paused .cyber-frame {
            display: none;
        }
        .mode-bar {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 8px;
            margin-top: 10px;
        }
        .toggle-remote-btn {
            padding: 6px 16px;
            border-radius: 999px;
            border: 1px solid rgba(0, 216, 255, 0.65);
            background: rgba(8, 28, 44, 0.88);
            color: var(--neon-cyan);
            font-size: 0.76rem;
            font-weight: 800;
            letter-spacing: 0.8px;
            cursor: pointer;
            touch-action: manipulation;
            transition: background 0.12s ease, transform 0.08s ease;
        }
        .toggle-remote-btn:active {
            transform: scale(0.96);
        }
        .remote-panel {
            width: 100%;
            max-width: 640px;
            margin-top: 14px;
            padding: 12px;
            background: rgba(8, 22, 36, 0.90);
            border: 2px solid rgba(0, 255, 157, 0.55);
            border-radius: 14px;
            box-shadow: 0 0 20px rgba(0, 216, 255, 0.18);
        }
        .remote-title {
            text-align: center;
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 1.2px;
            color: var(--gold-bright);
            margin-bottom: 10px;
        }
        .btn-grid-top {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
            margin-bottom: 10px;
        }
        .btn-grid-bottom {
            display: grid;
            grid-template-columns: 1.2fr 1.2fr 0.8fr;
            gap: 10px;
        }
        .arc-btn {
            border: 2px solid rgba(255, 255, 255, 0.25);
            border-radius: 10px;
            padding: 13px 6px;
            font-size: 0.92rem;
            font-weight: 800;
            color: #ffffff;
            cursor: pointer;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            transition: transform 0.06s ease, filter 0.06s ease;
            user-select: none;
            touch-action: manipulation;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            line-height: 1.15;
        }
        .arc-btn small {
            font-size: 0.65rem;
            font-weight: 600;
            opacity: 0.88;
            margin-top: 3px;
            text-transform: none;
        }
        .arc-btn:active, .arc-btn.pressed {
            transform: scale(0.95);
            filter: brightness(1.3);
        }
        .btn-red    { background: linear-gradient(180deg, #d92638 0%, #8f1421 100%); border-color: #ff6b7a; }
        .btn-blue   { background: linear-gradient(180deg, #1f6feb 0%, #11408a 100%); border-color: #6cb0ff; }
        .btn-grey   { background: linear-gradient(180deg, #64707d 0%, #3a424a 100%); border-color: #aeb8c2; }
        .btn-start  { background: linear-gradient(180deg, #00b86b 0%, #006e40 100%); border-color: var(--neon-green); }
        .btn-player { background: linear-gradient(180deg, #d48806 0%, #875200 100%); border-color: var(--gold-bright); }
        .btn-combo  { background: linear-gradient(180deg, #2d3e50 0%, #15202b 100%); border-color: var(--neon-cyan); font-size: 0.78rem; }
        .remote-status {
            text-align: center;
            margin-top: 8px;
            font-size: 0.72rem;
            color: var(--neon-cyan);
            min-height: 16px;
        }
    </style>
</head>
<body class="tv-mode">
    <header class="header-wrap">
        <img class="header-logo" src="/header.png" alt="VisionPi2000"
             onerror="this.style.display='none'; document.getElementById('fb-title').style.display='block';" />
        <div id="fb-title" class="header-fallback">VisionPi2000 • Live &amp; Remote</div>
        <div class="live-pill">
            <span class="live-dot"></span>
            <span>LIVE-STREAM &amp; FERNBEDIENUNG</span>
        </div>
    </header>

    <main class="cyber-frame">
        <div class="cyber-inner">
            <img id="stream-img" class="stream-view" src="/stream.mjpg" alt="VisionPi2000 Live Stream" />
        </div>
    </main>

    <div class="mode-bar">
        <button id="toggle-remote-btn" class="toggle-remote-btn" onclick="toggleRemote()">Fernbedienung einblenden (Steuerung)</button>
        <button id="toggle-stream-btn" class="toggle-remote-btn" onclick="toggleStream()">Stream pausieren (Nur Remote)</button>
    </div>

    <section class="remote-panel">
        <div class="remote-title">AUTOMATEN-TASTEN (WEB-REMOTE)</div>
        <div class="btn-grid-top">
            <button class="arc-btn btn-red" onpointerdown="sendBtn('RED', this, event)">Rot<small>Spiel</small></button>
            <button class="arc-btn btn-blue" onpointerdown="sendBtn('BLUE', this, event)">Blau<small>Option</small></button>
            <button class="arc-btn btn-grey" onpointerdown="sendBtn('GREY', this, event)">Grau<small>Modus</small></button>
        </div>
        <div class="btn-grid-bottom">
            <button class="arc-btn btn-start" onpointerdown="sendBtn('START', this, event)">Start<small>Bestätigen</small></button>
            <button class="arc-btn btn-player" onpointerdown="sendBtn('PLAYER', this, event)">Spieler<small>Wechsel / Zurück</small></button>
            <button class="arc-btn btn-combo" onpointerdown="sendBtn('COMBO', this, event)">Menü<small>3er-Kombi</small></button>
        </div>
        <div id="remote-status" class="remote-status">Bereit</div>
    </section>

    <script>
        const img = document.getElementById('stream-img');
        let streamPaused = false;

        function updateRemoteToggleUi() {
            const hidden = document.body.classList.contains('tv-mode');
            const btn = document.getElementById('toggle-remote-btn');
            if (btn) {
                btn.textContent = hidden
                    ? 'Fernbedienung einblenden (Steuerung)'
                    : 'Fernbedienung ausblenden (TV-Modus)';
            }
        }
        function toggleRemote() {
            const hidden = document.body.classList.toggle('tv-mode');
            updateRemoteToggleUi();
            try { localStorage.setItem('vp2000_remote_open', hidden ? '0' : '1'); } catch (e) {}
        }
        function toggleStream() {
            streamPaused = !streamPaused;
            document.body.classList.toggle('stream-paused', streamPaused);
            const sbtn = document.getElementById('toggle-stream-btn');
            if (streamPaused) {
                img.src = '';
                if (sbtn) sbtn.textContent = 'Stream wieder einschalten';
            } else {
                img.src = '/stream.mjpg?t=' + Date.now();
                if (sbtn) sbtn.textContent = 'Stream pausieren (Nur Remote)';
            }
        }

        try {
            if (localStorage.getItem('vp2000_remote_open') === '1') {
                document.body.classList.remove('tv-mode');
            }
        } catch (e) {}
        updateRemoteToggleUi();

        img.onerror = function() {
            if (streamPaused) return;
            setTimeout(() => {
                if (!streamPaused) {
                    img.src = '/stream.mjpg?t=' + Date.now();
                }
            }, 1500);
        };

        let statusTimer = null;
        let lastTapTime = 0;
        function sendBtn(key, el, ev) {
            if (ev) ev.preventDefault();
            const now = Date.now();
            if (now - lastTapTime < 120) return;
            lastTapTime = now;

            if (el) {
                el.classList.add('pressed');
                setTimeout(() => el.classList.remove('pressed'), 100);
            }
            const st = document.getElementById('remote-status');
            fetch('/api/btn?key=' + encodeURIComponent(key) + '&t=' + now, {
                cache: 'no-store',
                keepalive: true
            })
                .then(r => {
                    if (r.ok) {
                        st.textContent = 'Taste gesendet: ' + key;
                    } else {
                        st.textContent = 'Fehler beim Senden';
                    }
                })
                .catch(() => {
                    st.textContent = 'Keine Verbindung zum Automaten';
                });
            if (statusTimer) clearTimeout(statusTimer);
            statusTimer = setTimeout(() => { st.textContent = 'Bereit'; }, 1200);
        }
    </script>
</body>
</html>"""
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(html.encode("utf-8"))

            elif path == "/api/btn":
                qs = parse_qs(parsed.query)
                key = qs.get("key", [""])[0]
                if push_remote_button(key):
                    body = f'{{"ok":true,"btn":"BTN:{key.upper()}"}}'.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Cache-Control", "no-store, no-cache, max-age=0")
                    self.send_header("Connection", "close")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(400)
                    self.send_header("Connection", "close")
                    self.end_headers()

            elif path == "/header.png":
                data = get_header_bytes()
                if data:
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=3600")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                self.send_response(404)
                self.end_headers()

            elif path == "/stream.mjpg":
                with clients_lock:
                    if active_clients >= MAX_CLIENTS:
                        self.send_response(503)
                        self.end_headers()
                        return
                    active_clients += 1

                try:
                    self.connection.settimeout(5.0)
                    self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

                    self.send_response(200)
                    self.send_header("Age", "0")
                    self.send_header("Cache-Control", "no-cache, private")
                    self.send_header("Pragma", "no-cache")
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
                    self.end_headers()

                    my_last_id = -1
                    while True:
                        with frame_condition:
                            if frame_id == my_last_id:
                                frame_condition.wait(timeout=0.5)
                            if latest_jpeg is None:
                                continue
                            frame = latest_jpeg
                            my_last_id = frame_id

                        header = (
                            f"--FRAME\r\n"
                            f"Content-Type: image/jpeg\r\n"
                            f"Content-Length: {len(frame)}\r\n\r\n"
                        ).encode("ascii")
                        self.wfile.write(header + frame + b"\r\n")
                        self.wfile.flush()
                except Exception:
                    pass
                finally:
                    with clients_lock:
                        active_clients = max(0, active_clients - 1)
            else:
                self.send_response(404)
                self.end_headers()
        except Exception:
            pass


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def background_server():
    try:
        server = ThreadedHTTPServer(("0.0.0.0", PORT), StreamHandler)
        server.serve_forever()
    except Exception as e:
        print(f"Web-Streamer Fehler auf Port {PORT}: {e}")


def start_streaming_thread():
    t_enc = threading.Thread(target=_encoder_worker, daemon=True)
    t_enc.start()
    t_srv = threading.Thread(target=background_server, daemon=True)
    t_srv.start()


def update_stream_frame(screen):
    global _write_surface, _read_surface, _last_capture_time, _force_next_frame
    if active_clients <= 0 or screen is None:
        return

    now = time.time()
    in_remote_window = (now - _last_remote_press_time) < REMOTE_PRIORITY_WINDOW
    interval = FRAME_INTERVAL_REMOTE if in_remote_window else FRAME_INTERVAL_NORMAL

    if (not _force_next_frame) and (now - _last_capture_time < interval):
        return
    _last_capture_time = now
    _force_next_frame = False

    try:
        sw, sh = screen.get_width(), screen.get_height()
        if _write_surface is None or _write_surface.get_size() != (sw, sh):
            _write_surface = pygame.Surface((sw, sh), 0, 24)
        
        _write_surface.blit(screen, (0, 0))

        with _raw_lock:
            if _read_surface is None or _read_surface.get_size() != (sw, sh):
                _read_surface = pygame.Surface((sw, sh), 0, 24)
            _write_surface, _read_surface = _read_surface, _write_surface

        _raw_event.set()
    except Exception:
        pass
