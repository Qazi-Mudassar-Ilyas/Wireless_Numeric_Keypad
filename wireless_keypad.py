"""
Wireless Numeric Keypad
-----------------------
A Windows desktop controller and mobile-browser keypad.

Requirements:
    pip install "qrcode[pil]"

Run this file on the Windows computer. Connect the phone to the same Wi-Fi
network, start the server, then scan the QR code or enter the displayed address.

Security note:
    This version uses HTTP without authentication. Use it only on a trusted,
    private Wi-Fi network. Anyone who can reach the server may be able to send
    keystrokes to the active Windows application.
"""

import ctypes
import json
import socket
import threading
import time
import tkinter as tk
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tkinter import ttk
from urllib.parse import urlparse

try:
    import qrcode
    from PIL import ImageTk
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False


# ---------------------------------------------------------------------------
# Configuration and virtual-key mappings
# ---------------------------------------------------------------------------

HOST = "0.0.0.0"
PORT = 8765
APP_TITLE = "Wireless Numeric Keypad"
VERSION = "4.3.1"

VK_CODES = {
    **{str(n): 0x30 + n for n in range(10)},
    "decimal": 0x6E,
    "add": 0x6B,
    "subtract": 0x6D,
    "multiply": 0x6A,
    "divide": 0x6F,
    "equals": 0xBB,
    "backspace": 0x08,
    "delete": 0x2E,
    "escape": 0x1B,
    "tab": 0x09,
    "enter": 0x0D,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
}

BG = "#F5F7FA"
PANEL = "#FFFFFF"
TEXT = "#17212B"
MUTED = "#697586"
BORDER = "#E3E8EF"
ACCENT = "#2864DC"
ACCENT_DARK = "#1F53BB"
GREEN = "#16845B"
PALE_BLUE = "#EEF4FF"


def get_local_ip():
    """Find the local IPv4 address used for the active network interface."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # UDP connect selects the outbound interface; it sends no data.
        sock.connect(("192.0.2.1", 80))
        address = sock.getsockname()[0]
        if address and not address.startswith("127."):
            return address
    except OSError:
        pass
    finally:
        sock.close()
    return "127.0.0.1"


def send_windows_key(key_name):
    """Send a key press to the currently focused Windows application."""
    if key_name not in VK_CODES:
        raise ValueError("Unsupported key")
    if not hasattr(ctypes, "windll"):
        raise OSError("This application is designed to run on Windows.")

    user32 = ctypes.windll.user32
    vk = VK_CODES[key_name]
    KEYEVENTF_KEYUP = 0x0002

    user32.keybd_event(vk, 0, 0, 0)
    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)


# ---------------------------------------------------------------------------
# Mobile keypad page
# ---------------------------------------------------------------------------

HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="en">

<head>
<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1,
maximum-scale=1, user-scalable=no">

<meta name="theme-color" content="#17243b">

<title>Wireless Numeric Keypad</title>

<style>

* {
    box-sizing: border-box;
    -webkit-tap-highlight-color: transparent;
}

body {
    margin: 0;
    padding: 14px;
    min-height: 100vh;
    background: #edf1f7;
    font-family: Arial, sans-serif;
    color: #1c293b;
}

.container {
    width: 100%;
    max-width: 430px;
    margin: 0 auto;
    padding: 20px;
    background: white;
    border-radius: 20px;
    box-shadow: 0 5px 25px rgba(0,0,0,.07);
}

.header {
    text-align: center;
    margin-bottom: 18px;
}

.header h2 {
    margin: 0 0 7px;
    font-size: 23px;
}

.subtitle {
    font-size: 13px;
    color: #8490a0;
}

.connection {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 8px;
    padding: 11px;
    margin-bottom: 18px;
    border-radius: 10px;
    background: #f2f5f9;
    font-size: 13px;
}

.dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #d64545;
}

.dot.online {
    background: #20a568;
}

/* Mode toggle */

.mode-toggle {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5px;
    padding: 5px;
    margin-bottom: 18px;
    background: #edf1f6;
    border-radius: 12px;
}

.mode-toggle button {
    height: 43px;
    border: none;
    border-radius: 9px;
    background: transparent;
    color: #64748b;
    font-size: 14px;
    font-weight: 600;
}

.mode-toggle button.active {
    background: white;
    color: #205eaa;
    box-shadow: 0 2px 6px rgba(0,0,0,.09);
}

/* Utility keys */

.utility-row {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 9px;
    margin-bottom: 12px;
}

/* Numeric layouts */

.simple-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
}

.calculator-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 9px;
}

/* General buttons */

.key {
    width: 100%;
    min-width: 0;
    height: clamp(58px, 15vw, 70px);
    border: none;
    border-radius: 12px;
    background: #edf1f6;
    color: #26364b;
    font-size: clamp(20px, 6vw, 26px);
    font-weight: 600;
    cursor: pointer;
    touch-action: manipulation;
    white-space: nowrap;
}

.key:active {
    filter: brightness(.91);
    transform: scale(.96);
}

.utility {
    background: #fbeaea;
    color: #b34444;
    font-size: clamp(14px, 4vw, 19px);
}

.operator {
    background: #e3edfc;
    color: #2463ad;
}

.equals {
    background: #207b52;
    color: white;
}

.enter {
    margin-top: 11px;
    height: 60px;
    background: #207b52;
    color: white;
    font-size: 19px;
}

.hidden {
    display: none !important;
}

/* Navigation controls */

.section-title {
    margin: 23px 0 12px;
    text-align: left;
    font-size: 12px;
    font-weight: bold;
    color: #8490a0;
    letter-spacing: .8px;
}

.arrows {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 9px;
    max-width: 210px;
    margin: 0 auto;
}

.arrows button {
    height: 53px;
    font-size: 20px;
}

.empty {
    visibility: hidden;
}

.footer {
    text-align: center;
    margin-top: 20px;
    font-size: 11px;
    color: #9aa3b0;
}

@media (max-width: 350px) {

    body {
        padding: 8px;
    }

    .container {
        padding: 13px;
    }

    .simple-grid,
    .calculator-grid,
    .utility-row {
        gap: 7px;
    }

    .key {
        border-radius: 9px;
    }
}

</style>
</head>

<body>

<div class="container">

    <div class="header">
        <h2>Numeric Keypad</h2>
        <div class="subtitle">
            Wireless Windows Keyboard
        </div>
    </div>

    <div class="connection">
        <span class="dot" id="dot"></span>
        <span id="status">Checking connection...</span>
    </div>

    <!-- Mode selection -->

    <div class="mode-toggle">

        <button id="simpleBtn" class="active" type="button">
            Simple
        </button>

        <button id="calculatorBtn" type="button">
            Calculator
        </button>

    </div>

    <!-- Common utility keys -->

    <div class="utility-row">

        <button class="key utility" data-key="escape">ESC</button>
        <button class="key utility" data-key="tab">TAB</button>
        <button class="key utility" data-key="delete">DEL</button>
        <button class="key utility" data-key="backspace">⌫</button>

    </div>

    <!-- SIMPLE MODE -->

    <div id="simpleLayout">

        <div class="simple-grid">

            <button class="key" data-key="7">7</button>
            <button class="key" data-key="8">8</button>
            <button class="key" data-key="9">9</button>

            <button class="key" data-key="4">4</button>
            <button class="key" data-key="5">5</button>
            <button class="key" data-key="6">6</button>

            <button class="key" data-key="1">1</button>
            <button class="key" data-key="2">2</button>
            <button class="key" data-key="3">3</button>

            <button class="key" style="grid-column:span 2"
                    data-key="0">0</button>

            <button class="key" data-key="decimal">.</button>

        </div>

        <button class="key enter" data-key="enter">
            ENTER
        </button>

    </div>

    <!-- CALCULATOR MODE -->

    <div id="calculatorLayout" class="hidden">

        <div class="calculator-grid">

            <button class="key" data-key="7">7</button>
            <button class="key" data-key="8">8</button>
            <button class="key" data-key="9">9</button>
            <button class="key operator" data-key="divide">÷</button>

            <button class="key" data-key="4">4</button>
            <button class="key" data-key="5">5</button>
            <button class="key" data-key="6">6</button>
            <button class="key operator" data-key="multiply">×</button>

            <button class="key" data-key="1">1</button>
            <button class="key" data-key="2">2</button>
            <button class="key" data-key="3">3</button>
            <button class="key operator" data-key="subtract">−</button>

            <button class="key" data-key="0">0</button>
            <button class="key" data-key="decimal">.</button>
            <button class="key equals" data-key="equals">=</button>
            <button class="key operator" data-key="add">+</button>

        </div>
        <!-- Enter key -->

        <button class="key enter" data-key="enter">
            ENTER
        </button>

        <!-- Navigation controls -->

        <div class="section-title">
            NAVIGATION CONTROLS
        </div>

        <div class="arrows">

            <button class="empty"></button>

            <button class="key operator" data-key="up">▲</button>

            <button class="empty"></button>

            <button class="key operator" data-key="left">◀</button>

            <button class="key operator" data-key="down">▼</button>

            <button class="key operator" data-key="right">▶</button>

        </div>

    </div>

    <div class="footer">
        Wireless Numeric Keypad · Version 4.3.1<br>Developed by Qazi Mudassar Ilyas + ChatGPT
    </div>

</div>

<script>

const simpleBtn = document.getElementById("simpleBtn");
const calculatorBtn = document.getElementById("calculatorBtn");

const simpleLayout = document.getElementById("simpleLayout");
const calculatorLayout = document.getElementById("calculatorLayout");

const statusText = document.getElementById("status");
const dot = document.getElementById("dot");


/* Switch layouts */

function setMode(mode) {

    const calculator = mode === "calculator";

    simpleLayout.classList.toggle("hidden", calculator);
    calculatorLayout.classList.toggle("hidden", !calculator);

    simpleBtn.classList.toggle("active", !calculator);
    calculatorBtn.classList.toggle("active", calculator);

}

simpleBtn.addEventListener("click", () => {
    setMode("simple");
});

calculatorBtn.addEventListener("click", () => {
    setMode("calculator");
});


/* Connection monitoring */

function updateStatus(online) {

    statusText.textContent = online
        ? "Connected to Windows"
        : "Disconnected - checking...";

    dot.classList.toggle("online", online);

}

async function checkConnection() {

    try {

        const response = await fetch("/health", {
            cache: "no-store",
            signal: AbortSignal.timeout(2500)
        });

        updateStatus(response.ok);

    } catch (error) {

        updateStatus(false);

    }

}


/* Send keys to Windows */

async function sendKey(key) {

    if (navigator.vibrate) {
        navigator.vibrate(15);
    }

    try {

        const response = await fetch("/key", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({key: key}),

            signal: AbortSignal.timeout(4000)

        });

        if (!response.ok) {
            throw new Error("Server error");
        }

        updateStatus(true);

    } catch (error) {

        updateStatus(false);

    }

}


/* Register all keypad buttons */

document.querySelectorAll("[data-key]").forEach(button => {

    button.addEventListener("click", () => {
        sendKey(button.dataset.key);
    });

});


/* Initialize */

setMode("simple");

checkConnection();

setInterval(checkConnection, 5000);

</script>

</body>
</html>
"""


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

class KeypadRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format_string, *args):
        # Keep routine HTTP requests out of the console.
        return

    def _send(self, status, body, content_type="text/plain; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        app = self.server.app
        app.last_phone_seen = time.time()

        if path == "/":
            self._send(200, HTML_PAGE, "text/html; charset=utf-8")
        elif path == "/health":
            self._send(200, '{"status":"ok"}', "application/json")
        else:
            self._send(404, "Not found")

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/key":
            self._send(404, "Not found")
            return

        app = self.server.app
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 2048:
                raise ValueError("Invalid request size")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            key_name = payload.get("key")
            if not isinstance(key_name, str) or key_name not in VK_CODES:
                raise ValueError("Unsupported key")
            send_windows_key(key_name)
            app.last_phone_seen = time.time()
            app.last_key_activity = time.time()
            self._send(200, '{"ok":true}', "application/json")
        except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, '{"ok":false,"error":"Invalid key request"}',
                       "application/json")
        except OSError as exc:
            self._send(500, json.dumps({"ok": False, "error": str(exc)}),
                       "application/json")


class KeypadHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


# ---------------------------------------------------------------------------
# Desktop interface
# ---------------------------------------------------------------------------

class WirelessKeypadApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.configure(bg=BG)
        self.root.geometry("940x650")
        self.root.minsize(820, 590)

        self.server = None
        self.server_thread = None
        self.server_running = False
        self.last_phone_seen = 0
        self.last_key_activity = 0
        self.qr_photo = None

        self._configure_styles()
        self._build_interface()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(1000, self.update_activity)

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 9), padding=(12, 7),
                        borderwidth=0, relief="flat")
        style.configure("Primary.TButton", background=ACCENT, foreground="white")
        style.map("Primary.TButton",
                  background=[("active", ACCENT_DARK), ("disabled", "#A9BDEB")],
                  foreground=[("disabled", "#FFFFFF")])
        style.configure("Secondary.TButton", background="#EDF1F5", foreground=TEXT)
        style.map("Secondary.TButton", background=[("active", "#E1E7EE")])

    def _build_interface(self):
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill="both", expand=True, padx=28, pady=22)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 18))
        title_group = tk.Frame(header, bg=BG)
        title_group.pack(side="left", anchor="w")

        tk.Label(title_group, text=APP_TITLE, font=("Segoe UI", 17, "normal"),
                 fg=TEXT, bg=BG).pack(anchor="w")
        tk.Label(title_group,
                 text="Use your phone as a wireless keypad for this computer",
                 font=("Segoe UI", 9), fg=MUTED, bg=BG).pack(anchor="w", pady=(3, 0))
        tk.Label(header, text="WIRELESS CONNECTION",
                 font=("Segoe UI", 8, "bold"), fg=MUTED, bg=BG
                 ).pack(side="right", anchor="center", padx=(10, 0))

        content = tk.Frame(outer, bg=BG)
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=11, uniform="columns")
        content.grid_columnconfigure(1, weight=9, uniform="columns")
        content.grid_rowconfigure(0, weight=1)

        left = tk.Frame(content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 9))
        right = tk.Frame(content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        right.grid(row=0, column=1, sticky="nsew", padx=(9, 0))

        self._build_connection_panel(left)
        self._build_instructions_panel(right)

        footer = tk.Frame(outer, bg=BG)
        footer.pack(fill="x", pady=(13, 0))
        tk.Label(footer, text="Developed by Qazi Mudassar Ilyas + ChatGPT",
                 font=("Segoe UI", 8), fg=MUTED, bg=BG).pack(side="left")
        tk.Label(footer, text=f"Version {VERSION}",
                 font=("Segoe UI", 8), fg=MUTED, bg=BG).pack(side="right")

    def _build_connection_panel(self, parent):
        body = tk.Frame(parent, bg=PANEL)
        body.pack(fill="both", expand=True, padx=20, pady=18)

        tk.Label(body, text="Connection", font=("Segoe UI", 12, "bold"),
                 fg=TEXT, bg=PANEL).pack(anchor="w")

        status_row = tk.Frame(body, bg=PANEL)
        status_row.pack(fill="x", pady=(13, 16))
        self.status_dot = tk.Canvas(status_row, width=9, height=9, bg=PANEL,
                                    highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0, 7))
        self.status_dot_id = self.status_dot.create_oval(
            1, 1, 8, 8, fill="#B7C0CB", outline=""
        )
        self.server_status = tk.Label(status_row, text="Server stopped",
                                      font=("Segoe UI", 9), fg=MUTED, bg=PANEL)
        self.server_status.pack(side="left")

        self.qr_area = tk.Frame(body, bg="#F8FAFC",
                                highlightbackground=BORDER, highlightthickness=1)
        self.qr_area.pack(fill="x", pady=(0, 15))
        self.qr_area.configure(height=190)
        self.qr_area.pack_propagate(False)

        self.qr_label = tk.Label(
            self.qr_area, text="QR code will appear\nwhen the server is running",
            font=("Segoe UI", 9), fg=MUTED, bg="#F8FAFC", justify="center"
        )
        self.qr_label.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(body, text="Connection address", font=("Segoe UI", 9, "bold"),
                 fg=TEXT, bg=PANEL).pack(anchor="w")
        address_row = tk.Frame(body, bg=PANEL)
        address_row.pack(fill="x", pady=(6, 15))

        self.address_entry = tk.Entry(
            address_row, font=("Consolas", 10), relief="flat", bg="#F3F5F8",
            fg=MUTED, insertbackground=TEXT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BORDER
        )
        self.address_entry.insert(0, "Start the server to see the address")
        self.address_entry.configure(state="readonly")
        self.address_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 7))

        self.copy_button = ttk.Button(
            address_row, text="Copy address", style="Secondary.TButton",
            command=self.copy_address, state="disabled"
        )
        self.copy_button.pack(side="right")

        controls = tk.Frame(body, bg=PANEL)
        controls.pack(fill="x")
        controls.grid_columnconfigure(0, weight=1, uniform="actions")
        controls.grid_columnconfigure(1, weight=1, uniform="actions")

        self.start_button = ttk.Button(
            controls, text="Start server", style="Primary.TButton",
            command=self.start_server
        )
        self.start_button.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.stop_button = ttk.Button(
            controls, text="Stop", style="Secondary.TButton",
            command=self.stop_server, state="disabled"
        )
        self.stop_button.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        tk.Label(body, text="Phone activity", font=("Segoe UI", 9, "bold"),
                 fg=TEXT, bg=PANEL).pack(anchor="w", pady=(18, 5))
        self.activity_label = tk.Label(
            body, text="Waiting for the server to start",
            font=("Segoe UI", 9), fg=MUTED, bg=PANEL
        )
        self.activity_label.pack(anchor="w")

    def _build_instructions_panel(self, parent):
        body = tk.Frame(parent, bg=PANEL)
        body.pack(fill="both", expand=True, padx=18, pady=14)

        tk.Label(body, text="How to use", font=("Segoe UI", 12, "bold"),
                 fg=TEXT, bg=PANEL).pack(anchor="w")
        tk.Label(
            body, text="Connect your phone and computer to the same Wi-Fi network.",
            font=("Segoe UI", 10), fg=MUTED, bg=PANEL,
            justify="left", wraplength=285
        ).pack(anchor="w", pady=(5, 10))

        steps = [
            ("1", "Start the server",
             "Select Start server. The address and QR code will appear."),
            ("2", "Connect your phone",
             "Scan the QR code, or open the address in your phone browser."),
            ("3", "Use the keypad",
             "Keep this window open while using the keypad on your phone."),
            ("4", "Enter data",
             "Select a cell or text field on your computer before pressing keys."),
        ]

        for number, heading, description in steps:
            row = tk.Frame(body, bg=PANEL)
            row.pack(fill="x", anchor="w", pady=(0, 9))
            marker = tk.Label(row, text=number, font=("Segoe UI", 9, "bold"),
                              fg=ACCENT, bg=PALE_BLUE, width=2, height=1)
            marker.pack(side="left", anchor="n", padx=(0, 10), ipady=3)
            text_group = tk.Frame(row, bg=PANEL)
            text_group.pack(side="left", fill="x", expand=True)
            tk.Label(text_group, text=heading, font=("Segoe UI", 10, "bold"),
                     fg=TEXT, bg=PANEL).pack(anchor="w")
            tk.Label(text_group, text=description, font=("Segoe UI", 9),
                     fg=MUTED, bg=PANEL, justify="left", wraplength=265
                     ).pack(anchor="w", pady=(3, 0))

        note = tk.Frame(body, bg="#F8FAFC",
                        highlightbackground=BORDER, highlightthickness=1)
        note.pack(fill="x", pady=(4, 0))
        tk.Label(
            note,
            text="Note: Keystrokes go to the application currently active on your computer.",
            font=("Segoe UI", 9), fg=MUTED, bg="#F8FAFC",
            justify="left", wraplength=285
        ).pack(anchor="w", padx=10, pady=8)

    def _set_address(self, address):
        self.address_entry.configure(state="normal")
        self.address_entry.delete(0, tk.END)
        self.address_entry.insert(0, address)
        self.address_entry.configure(state="readonly")

    def _set_server_indicator(self, running):
        color = GREEN if running else "#B7C0CB"
        self.status_dot.itemconfigure(self.status_dot_id, fill=color)
        self.server_status.configure(
            text="Server running" if running else "Server stopped",
            fg=GREEN if running else MUTED
        )

    def _show_qr(self, url):
        if not QR_AVAILABLE:
            self.qr_label.configure(
                image="", text='QR code unavailable.\nInstall with:\npip install "qrcode[pil]"'
            )
            self.qr_photo = None
            return

        qr = qrcode.QRCode(box_size=5, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        image = qr.make_image(fill_color="#17212B", back_color="#FFFFFF")
        image = image.convert("RGB").resize((150, 150))
        self.qr_photo = ImageTk.PhotoImage(image)
        self.qr_label.configure(image=self.qr_photo, text="")
        self.qr_label.place(relx=0.5, rely=0.5, anchor="center")

    def _hide_qr(self):
        self.qr_photo = None
        self.qr_label.configure(image="", text="QR code will appear\nwhen the server is running")
        self.qr_label.place(relx=0.5, rely=0.5, anchor="center")

    def start_server(self):
        if self.server_running:
            return
        try:
            ip_address = get_local_ip()
            if ip_address == "127.0.0.1":
                raise OSError("No active network connection was detected.")

            server = KeypadHTTPServer((HOST, PORT), KeypadRequestHandler)
            server.app = self
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            self.server = server
            self.server_thread = thread
            self.server_running = True
            self.last_phone_seen = 0
            self.last_key_activity = 0

            url = f"http://{ip_address}:{PORT}"
            self._set_address(url)
            self._show_qr(url)
            self._set_server_indicator(True)
            self.activity_label.configure(text="Waiting for a phone to connect")
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="normal")
            self.copy_button.configure(state="normal")
        except OSError as exc:
            tk.messagebox.showerror(
                "Unable to start server",
                f"The server could not be started.\n\n{exc}\n\n"
                "Check that the port is not already in use and that Wi-Fi is connected."
            )

    def stop_server(self):
        if not self.server_running:
            return
        server = self.server
        self.server_running = False
        self.server = None
        if server is not None:
            threading.Thread(target=self._shutdown_server, args=(server,),
                             daemon=True).start()

        self._set_server_indicator(False)
        self._set_address("Start the server to see the address")
        self._hide_qr()
        self.activity_label.configure(text="Waiting for the server to start")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.copy_button.configure(state="disabled")

    @staticmethod
    def _shutdown_server(server):
        try:
            server.shutdown()
            server.server_close()
        except OSError:
            pass

    def copy_address(self):
        if not self.server_running:
            return
        address = self.address_entry.get()
        self.root.clipboard_clear()
        self.root.clipboard_append(address)
        self.root.update()
        self.activity_label.configure(text="Connection address copied")

    def update_activity(self):
        if self.server_running:
            now = time.time()
            if self.last_key_activity and now - self.last_key_activity < 15:
                self.activity_label.configure(text="Keypad activity detected")
            elif self.last_phone_seen and now - self.last_phone_seen < 15:
                self.activity_label.configure(text="Phone connected")
            else:
                self.activity_label.configure(text="Waiting for a phone to connect")
        self.root.after(1000, self.update_activity)

    def on_close(self):
        self.stop_server()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    # messagebox is imported lazily here to keep the main imports compact.
    from tkinter import messagebox
    tk.messagebox = messagebox
    app = WirelessKeypadApp(window)
    window.mainloop()
