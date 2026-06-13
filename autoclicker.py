import tkinter as tk
from tkinter import ttk
import threading
import time
import json
import os
from PIL import Image, ImageTk
import pynput.mouse as mouse_controller
from pynput import keyboard as kb

# ── Assets ──────────────────────────────────
assets = {}
if os.path.exists("assets.json"):
    with open("assets.json", "r", encoding="utf-8") as f:
        assets = json.load(f)

def get_asset(key):
    p = assets.get(key, "")
    return p if p and os.path.exists(p) else None

# ── Cores ────────────────────────────────────
BG      = "#0e0c0a"
CARD    = "#1a1610"
BORDER  = "#2e2416"
ACCENT  = "#e8922a"
SUCCESS = "#d47c1a"
DANGER  = "#c0392b"
TEXT    = "#f0dfc0"
MUTED   = "#6b5a3e"
FN      = ("Consolas", 9)
FB      = ("Consolas", 10, "bold")

# ── Lógica ───────────────────────────────────
class AutoClicker:
    def __init__(self):
        self.running     = False
        self.interval    = 0.1
        self.button      = "left"
        self.click_type  = "single"
        self.click_count = 0
        self._mouse = mouse_controller.Controller()
        self._lock  = threading.Lock()

    def start(self):
        with self._lock:
            if self.running: return
            self.running = True
            self.click_count = 0
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        with self._lock:
            self.running = False

    def _loop(self):
        btn = {"left":   mouse_controller.Button.left,
               "right":  mouse_controller.Button.right,
               "middle": mouse_controller.Button.middle}.get(self.button)
        while True:
            with self._lock:
                if not self.running: break
            self._mouse.click(btn, 2 if self.click_type == "double" else 1)
            with self._lock:
                if not self.running: break
                self.click_count += 1
            time.sleep(self.interval)

    @property
    def cps(self):
        return round(1 / self.interval, 1) if self.interval > 0 else 0


# ── GUI ──────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.clicker = AutoClicker()
        self.title("pancake's autoclicker")
        self.geometry("280x330")
        self.resizable(False, False)
        self.configure(bg=BG)

        icon = get_asset("window_icon")
        if icon:
            try:
                img = ImageTk.PhotoImage(Image.open(icon).resize((32, 32)))
                self.iconphoto(True, img); self._ico = img
            except: pass

        self._build()
        self._setup_hotkey()
        self._tick()

    def _build(self):
        # ── Header ──
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=14, pady=(12, 6))

        logo = get_asset("logo")
        if logo:
            try:
                img = ImageTk.PhotoImage(Image.open(logo).resize((24, 24)))
                lbl = tk.Label(top, image=img, bg=BG)
                lbl.image = img
                lbl.pack(side="left", padx=(0, 6))
            except: pass

        tk.Label(top, text="autoclicker", font=("Consolas", 12, "bold"),
                 fg=TEXT, bg=BG).pack(side="left")

        self._dot = tk.Label(top, text="●", font=("Consolas", 10), fg=MUTED, bg=BG)
        self._dot.pack(side="right")
        self._cps_lbl = tk.Label(top, text="", font=FN, fg=MUTED, bg=BG)
        self._cps_lbl.pack(side="right", padx=4)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=14)

        # ── Contador ──
        self._count_lbl = tk.Label(self, text="0", font=("Consolas", 28, "bold"),
                                   fg=ACCENT, bg=BG)
        self._count_lbl.pack(pady=(10, 0))
        tk.Label(self, text="cliques", font=FN, fg=MUTED, bg=BG).pack()

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=14, pady=8)

        # ── Botão + tipo ──
        row1 = tk.Frame(self, bg=BG)
        row1.pack(fill="x", padx=14, pady=(0, 4))

        self._btn_var  = tk.StringVar(value="Esquerdo")
        self._type_var = tk.StringVar(value="Simples")

        for var, opts, cb, label in [
            (self._btn_var,  ["Esquerdo", "Direito", "Meio"], self._on_btn,  "botão"),
            (self._type_var, ["Simples", "Duplo"],            self._on_type, "tipo"),
        ]:
            col = tk.Frame(row1, bg=BG)
            col.pack(side="left", expand=True, fill="x", padx=(0, 6))
            tk.Label(col, text=label, font=FN, fg=MUTED, bg=BG).pack(anchor="w")
            mb = tk.OptionMenu(col, var, *opts, command=cb)
            mb.config(font=FN, bg=CARD, fg=TEXT, activebackground=BORDER,
                      activeforeground=TEXT, relief="flat", bd=0,
                      highlightthickness=0, cursor="hand2")
            mb["menu"].config(bg=CARD, fg=TEXT, activebackground=BORDER,
                              activeforeground=TEXT, font=FN)
            mb.pack(fill="x")

        # ── Intervalo ──
        row2 = tk.Frame(self, bg=BG)
        row2.pack(fill="x", padx=14, pady=(4, 0))

        tk.Label(row2, text="intervalo (ms)", font=FN, fg=MUTED, bg=BG).pack(anchor="w")

        ctrl = tk.Frame(row2, bg=BG)
        ctrl.pack(fill="x")

        self._ms_var = tk.IntVar(value=100)

        tk.Button(ctrl, text="−", font=FB, fg=TEXT, bg=CARD, activebackground=BORDER,
                  activeforeground=TEXT, bd=0, cursor="hand2", width=2,
                  command=lambda: self._step(-10)).pack(side="left")

        style = ttk.Style(); style.theme_use("clam")
        style.configure("Horizontal.TScale", background=BG,
                        troughcolor=BORDER, sliderlength=14, sliderrelief="flat")
        ttk.Scale(ctrl, from_=10, to=2000, orient="horizontal",
                  variable=self._ms_var, command=self._on_slide
                  ).pack(side="left", fill="x", expand=True, padx=4)

        tk.Button(ctrl, text="+", font=FB, fg=TEXT, bg=CARD, activebackground=BORDER,
                  activeforeground=TEXT, bd=0, cursor="hand2", width=2,
                  command=lambda: self._step(10)).pack(side="left")

        self._ms_lbl = tk.Label(ctrl, text="100ms", font=FN, fg=ACCENT, bg=BG, width=7)
        self._ms_lbl.pack(side="left")

        # ── Toggle ──
        self._toggle_btn = tk.Button(self, text="iniciar", font=FB,
                                     fg=BG, bg=SUCCESS, activebackground=SUCCESS,
                                     activeforeground=BG, bd=0, pady=8,
                                     cursor="hand2", command=self._toggle)
        self._toggle_btn.pack(fill="x", padx=14, pady=(12, 4))

        # ── Hotkey ──
        hk_row = tk.Frame(self, bg=BG)
        hk_row.pack(fill="x", padx=14, pady=(0, 10))

        tk.Label(hk_row, text="hotkey", font=FN, fg=MUTED, bg=BG).pack(side="left")

        self._hk_hint = tk.Label(hk_row, text="", font=FN, fg=MUTED, bg=BG)
        self._hk_hint.pack(side="right", padx=4)

        self._hk_btn = tk.Button(hk_row, text="F6", font=FB,
                                 fg=ACCENT, bg=CARD, activebackground=BORDER,
                                 activeforeground=ACCENT, bd=0, padx=6, pady=2,
                                 cursor="hand2", command=self._start_capture)
        self._hk_btn.pack(side="right")

    # ── Hotkey ───────────────────────────────
    def _setup_hotkey(self):
        self._hotkey_key  = kb.Key.f6
        self._hotkey_type = "key"
        self._capturing   = False

        def on_key(key):
            if self._capturing:
                self._set_hotkey("key", key, self._key_name(key))
                return
            if self._hotkey_type == "key" and key == self._hotkey_key:
                self.after(0, self._toggle)

        def on_click(x, y, button, pressed):
            if not pressed: return
            if self._capturing:
                self._set_hotkey("mouse", button, self._btn_name(button))
                return
            if self._hotkey_type == "mouse" and button == self._hotkey_key:
                self.after(0, self._toggle)

        self._kb_listener    = kb.Listener(on_press=on_key, daemon=True)
        self._mouse_listener = mouse_controller.Listener(on_click=on_click, daemon=True)
        self._kb_listener.start()
        self._mouse_listener.start()

    def _start_capture(self):
        self._capturing = True
        self._hk_btn.config(text="...")
        self._hk_hint.config(text="tecla ou mouse")

    def _set_hotkey(self, htype, key, name):
        self._capturing   = False
        self._hotkey_type = htype
        self._hotkey_key  = key
        self.after(0, lambda: self._hk_btn.config(text=name))
        self.after(0, lambda: self._hk_hint.config(text=""))

    def _key_name(self, key):
        try:
            return key.char if key.char else key.name
        except AttributeError:
            return str(key).replace("Key.", "")

    def _btn_name(self, button):
        return {mouse_controller.Button.left:   "mouse esq",
                mouse_controller.Button.right:  "mouse dir",
                mouse_controller.Button.middle: "mouse meio"
                }.get(button, str(button).replace("Button.", "mouse "))

    # ── Callbacks ────────────────────────────
    def _on_btn(self, val):
        self.clicker.button = {"Esquerdo": "left", "Direito": "right", "Meio": "middle"}.get(val, "left")

    def _on_type(self, val):
        self.clicker.click_type = "double" if val == "Duplo" else "single"

    def _on_slide(self, val):
        ms = int(float(val))
        self._ms_var.set(ms)
        self._ms_lbl.config(text=f"{ms}ms")
        self.clicker.interval = ms / 1000

    def _step(self, d):
        new = max(10, min(2000, self._ms_var.get() + d))
        self._ms_var.set(new)
        self._ms_lbl.config(text=f"{new}ms")
        self.clicker.interval = new / 1000

    def _toggle(self):
        if self.clicker.running:
            self.clicker.stop()
            self._toggle_btn.config(text="iniciar", bg=SUCCESS, activebackground=SUCCESS)
            self._dot.config(fg=MUTED)
            self._cps_lbl.config(text="")
        else:
            self.clicker.start()
            self._toggle_btn.config(text="parar", bg=DANGER, activebackground=DANGER)
            self._dot.config(fg=ACCENT)
            self._cps_lbl.config(text=f"{self.clicker.cps} cps", fg=MUTED)

    def _tick(self):
        self._count_lbl.config(text=str(self.clicker.click_count))
        self.after(100, self._tick)

    def destroy(self):
        self.clicker.stop()
        try: self._kb_listener.stop()
        except: pass
        try: self._mouse_listener.stop()
        except: pass
        super().destroy()

if __name__ == "__main__":
    App().mainloop()