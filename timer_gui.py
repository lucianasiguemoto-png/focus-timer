#!/usr/bin/env python3
"""Focus Timer — versao estavel."""

import tkinter as tk
import math, threading, time, json, os, subprocess
from datetime import datetime

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sessions.json")

BG      = "#111113"
SURFACE = "#1C1C1F"
CARD    = "#28282C"
BORDER  = "#38383D"
TEXT    = "#F2F2F7"
SUB     = "#8E8E99"
DIM     = "#48484F"

C_FOCUS = "#FF6B6B"
C_SHORT = "#51CF66"
C_LONG  = "#4DABF7"
C_FREE  = "#FFD43B"

MODES = {
    "Foco":        (25, C_FOCUS),
    "Pausa curta": ( 5, C_SHORT),
    "Pausa longa": (15, C_LONG),
    "Livre":       (25, C_FREE),
}


def notify(title, msg):
    subprocess.Popen(["osascript", "-e",
        f'display notification "{msg}" with title "{title}" sound name "Glass"'])

def play_alarm(n=3):
    def _r():
        for _ in range(n):
            subprocess.run(["afplay", "/System/Library/Sounds/Funk.aiff"])
            time.sleep(0.35)
    threading.Thread(target=_r, daemon=True).start()

def load_log():
    try:
        with open(LOG_FILE) as f: return json.load(f)
    except: return []

def save_session(label, minutes, completed):
    log = load_log()
    log.append({"date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                 "label": label, "minutes": minutes, "completed": completed})
    with open(LOG_FILE, "w") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)


def btn(parent, text, bg, fg, cmd, w=120, h=40):
    return tk.Button(parent, text=text, bg=bg, fg=fg,
                     activebackground=bg, activeforeground=fg,
                     font=("Helvetica", 12, "bold"), relief="flat",
                     bd=0, width=w, height=h, cursor="hand2", command=cmd)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Focus Timer")
        self.configure(bg=BG)
        self.resizable(False, False)
        W, H = 420, 660
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")

        self._mode     = "Foco"
        self._color    = C_FOCUS
        self._running  = False
        self._paused   = False
        self._stop     = threading.Event()
        self._total    = 25 * 60
        self._elapsed  = 0
        self._rounds   = 4
        self._done     = 0
        self._free_min = 25
        self._hist_open = False

        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        # Cabecalho
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=28, pady=(24, 0))
        tk.Label(top, text="Focus Timer", bg=BG, fg=TEXT,
                 font=("Helvetica", 15, "bold")).pack(side="left")
        tk.Label(top, text="Pomodoro", bg=BG, fg=DIM,
                 font=("Helvetica", 11)).pack(side="right", pady=(2, 0))

        # Abas
        tab_bg = tk.Frame(self, bg=SURFACE)
        tab_bg.pack(fill="x", padx=28, pady=(16, 0))
        self._tabs = {}
        for name in MODES:
            b = tk.Label(tab_bg, text=name, font=("Helvetica", 10, "bold"),
                         bg=SURFACE, fg=DIM, padx=6, pady=8, cursor="hand2")
            b.pack(side="left", expand=True, fill="x")
            b.bind("<Button-1>", lambda e, n=name: self._select_mode(n))
            self._tabs[name] = b
        self._refresh_tabs()

        # Canvas com anel + relogio
        self._cv = tk.Canvas(self, width=280, height=280,
                             bg=BG, highlightthickness=0)
        self._cv.pack(pady=(24, 0))
        self._draw_ring(0)

        # Status
        self._svar = tk.StringVar(value="Pronto para comecar")
        tk.Label(self, textvariable=self._svar, bg=BG, fg=SUB,
                 font=("Helvetica", 11)).pack(pady=(6, 0))

        # Opcoes
        self._opts = tk.Frame(self, bg=BG)
        self._opts.pack(pady=(14, 0))
        self._build_opts_foco()

        # Dots
        self._df = tk.Frame(self, bg=BG)
        self._df.pack(pady=(10, 0))
        self._dots = []
        self._rebuild_dots(4)

        # Botoes
        brow = tk.Frame(self, bg=BG)
        brow.pack(pady=(22, 0))

        self._b_start = tk.Button(brow, text="Iniciar",
                                  bg=C_FOCUS, fg=BG,
                                  activebackground=C_FOCUS, activeforeground=BG,
                                  font=("Helvetica", 13, "bold"),
                                  relief="flat", bd=0, padx=28, pady=10,
                                  cursor="hand2", command=self._on_start)
        self._b_start.pack(side="left", padx=5)

        self._b_pause = tk.Button(brow, text="Pausar",
                                  bg=CARD, fg=SUB,
                                  activebackground=CARD, activeforeground=TEXT,
                                  font=("Helvetica", 12),
                                  relief="flat", bd=0, padx=22, pady=10,
                                  cursor="hand2", state="disabled",
                                  command=self._on_pause)
        self._b_pause.pack(side="left", padx=5)

        self._b_reset = tk.Button(brow, text="Resetar",
                                  bg=CARD, fg=SUB,
                                  activebackground=CARD, activeforeground=TEXT,
                                  font=("Helvetica", 12),
                                  relief="flat", bd=0, padx=22, pady=10,
                                  cursor="hand2", command=self._on_reset)
        self._b_reset.pack(side="left", padx=5)

        # Separador
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=28, pady=(24, 0))

        # Historico
        hl = tk.Label(self, text="Historico  v", bg=BG, fg=DIM,
                      font=("Helvetica", 10), cursor="hand2")
        hl.pack(pady=(10, 0))
        hl.bind("<Button-1>", self._toggle_hist)

        self._hf = tk.Frame(self, bg=SURFACE)
        self._ht = tk.Text(self._hf, bg=SURFACE, fg=SUB,
                           font=("Courier", 10), width=44, height=6,
                           bd=0, highlightthickness=0, state="disabled")
        self._ht.pack(padx=14, pady=10)

        self.update_idletasks()
        self.update()

    # ── Anel ──────────────────────────────────────────────────────────────────

    def _draw_ring(self, frac):
        cv = self._cv
        cv.delete("all")
        cx, cy, R = 140, 140, 110

        cv.create_arc(cx-R, cy-R, cx+R, cy+R,
                      start=0, extent=359.9,
                      outline=SURFACE, style="arc", width=12)

        if frac > 0.003:
            cv.create_arc(cx-R, cy-R, cx+R, cy+R,
                          start=90, extent=-(frac * 360),
                          outline=self._color, style="arc", width=12)

        if frac > 0.01:
            a  = math.radians(90 - frac * 360)
            ex = cx + R * math.cos(a)
            ey = cy - R * math.sin(a)
            cv.create_oval(ex-6, ey-6, ex+6, ey+6,
                           fill=self._color, outline=BG, width=2)

        rem  = max(0, self._total - self._elapsed)
        m, s = divmod(int(rem), 60)
        cv.create_text(cx, cy - 14, text=f"{m:02d}:{s:02d}",
                       fill=TEXT, font=("Helvetica", 44, "bold"))
        cv.create_text(cx, cy + 34, text=self._mode.upper(),
                       fill=self._color, font=("Helvetica", 10, "bold"))

    # ── Abas ──────────────────────────────────────────────────────────────────

    def _select_mode(self, name):
        if self._running: return
        self._mode    = name
        mins, clr     = MODES[name]
        self._color   = clr
        self._total   = mins * 60
        self._elapsed = 0
        self._refresh_tabs()
        self._b_start.config(bg=clr, activebackground=clr)
        self._svar.set("Pronto para comecar")
        self._draw_ring(0)
        if name == "Foco":
            self._build_opts_foco()
            self._rebuild_dots(self._rounds)
        elif name == "Livre":
            self._build_opts_livre()
            self._rebuild_dots(0)
        else:
            self._clear_opts()
            self._rebuild_dots(0)

    def _refresh_tabs(self):
        for name, lbl in self._tabs.items():
            _, clr = MODES[name]
            lbl.config(bg=clr if name == self._mode else SURFACE,
                       fg=BG if name == self._mode else DIM)

    # ── Opcoes ────────────────────────────────────────────────────────────────

    def _clear_opts(self):
        for w in self._opts.winfo_children(): w.destroy()

    def _build_opts_foco(self):
        self._clear_opts()
        tk.Label(self._opts, text="Pomodoros:", bg=BG, fg=SUB,
                 font=("Helvetica", 11)).pack(side="left", padx=(0, 10))
        for n in (1, 2, 4, 6):
            sel = (n == self._rounds)
            b = tk.Label(self._opts, text=str(n),
                         bg=self._color if sel else CARD,
                         fg=BG if sel else SUB,
                         font=("Helvetica", 11, "bold"),
                         padx=12, pady=4, cursor="hand2")
            b.pack(side="left", padx=3)
            b.bind("<Button-1>", lambda e, v=n: self._set_rounds(v))

    def _build_opts_livre(self):
        self._clear_opts()
        tk.Label(self._opts, text="Duracao (min):", bg=BG, fg=SUB,
                 font=("Helvetica", 11)).pack(side="left", padx=(0, 8))
        self._fvar = tk.IntVar(value=self._free_min)
        tk.Spinbox(self._opts, from_=1, to=120, textvariable=self._fvar,
                   width=4, bg=CARD, fg=TEXT, buttonbackground=CARD,
                   insertbackground=TEXT, font=("Helvetica", 12),
                   relief="flat", command=self._spin_upd).pack(side="left")

    def _spin_upd(self):
        self._free_min = self._fvar.get()
        if not self._running:
            self._total = self._free_min * 60
            self._elapsed = 0
            self._draw_ring(0)

    def _set_rounds(self, n):
        self._rounds = n
        self._build_opts_foco()
        self._rebuild_dots(n)

    # ── Dots ──────────────────────────────────────────────────────────────────

    def _rebuild_dots(self, n):
        for d in self._dots: d.destroy()
        self._dots = []
        for _ in range(n):
            c = tk.Canvas(self._df, width=14, height=14,
                          bg=BG, highlightthickness=0)
            c.create_oval(1, 1, 13, 13, fill=DIM, outline="")
            c.pack(side="left", padx=5)
            self._dots.append(c)

    def _fill_dots(self, done):
        for i, c in enumerate(self._dots):
            c.delete("all")
            c.create_oval(1, 1, 13, 13,
                          fill=self._color if i < done else DIM, outline="")

    # ── Timer ─────────────────────────────────────────────────────────────────

    def _run(self):
        while self._elapsed < self._total:
            if self._stop.is_set(): return
            if self._paused:
                time.sleep(0.1)
            else:
                time.sleep(1)
                if not self._paused and not self._stop.is_set():
                    self._elapsed += 1
                    frac = self._elapsed / self._total if self._total else 0
                    self.after(0, lambda f=frac: self._draw_ring(f))
        if not self._stop.is_set():
            self.after(0, self._done_cb)

    def _done_cb(self):
        mode = self._mode
        mins, _ = MODES[mode]
        save_session(mode, mins, True)

        if mode == "Foco":
            self._done += 1
            self._fill_dots(self._done)
            if self._done >= self._rounds:
                play_alarm(5)
                notify("Focus Timer", f"Sessao completa! {self._rounds} pomodoros.")
                self._svar.set(f"Sessao completa!  {self._rounds} pomodoros")
                self._reset_state()
                return
            play_alarm(3)
            notify("Focus Timer", f"Pomodoro {self._done} concluido! Descanse.")
            self._svar.set(f"Pomodoro {self._done} concluido!")
            self._start_phase("Pausa longa" if self._done % 4 == 0 else "Pausa curta")

        elif mode in ("Pausa curta", "Pausa longa"):
            play_alarm(2)
            notify("Focus Timer", "Pausa acabou! Hora de focar.")
            self._start_phase("Foco")

        else:
            play_alarm(3)
            notify("Focus Timer", "Tempo concluido!")
            self._svar.set("Concluido!")
            self._reset_state()

    def _start_phase(self, phase):
        mins, clr     = MODES[phase]
        self._mode    = phase
        self._color   = clr
        self._total   = mins * 60
        self._elapsed = 0
        self._refresh_tabs()
        self._b_start.config(bg=clr, activebackground=clr)
        self._svar.set(f"{phase}  —  {mins} min")
        self._draw_ring(0)
        self._stop.clear()
        threading.Thread(target=self._run, daemon=True).start()

    def _reset_state(self):
        self._running = False
        self._paused  = False
        self._b_start.config(text="Iniciar", state="normal")
        self._b_pause.config(state="disabled", text="Pausar")

    # ── Botoes ────────────────────────────────────────────────────────────────

    def _on_start(self):
        if self._running: return
        if self._mode == "Livre":
            if hasattr(self, "_fvar"): self._free_min = self._fvar.get()
            self._total = self._free_min * 60
        elif self._mode == "Foco":
            self._done = 0
            self._fill_dots(0)
        self._elapsed = 0
        self._running = True
        self._paused  = False
        mins, _ = MODES[self._mode]
        self._svar.set(f"Focando  —  {mins} min")
        self._b_start.config(state="disabled")
        self._b_pause.config(state="normal")
        self._stop.clear()
        threading.Thread(target=self._run, daemon=True).start()

    def _on_pause(self):
        if not self._running: return
        self._paused = not self._paused
        self._b_pause.config(text="Retomar" if self._paused else "Pausar")
        self._svar.set("Em pausa..." if self._paused else "Focando...")

    def _on_reset(self):
        self._stop.set()
        self._running = self._paused = False
        self._done    = 0
        mins, _       = MODES[self._mode]
        self._total   = mins * 60
        self._elapsed = 0
        self._draw_ring(0)
        self._svar.set("Pronto para comecar")
        self._b_start.config(state="normal", text="Iniciar",
                             bg=self._color, activebackground=self._color)
        self._b_pause.config(state="disabled", text="Pausar")
        self._fill_dots(0)

    # ── Historico ─────────────────────────────────────────────────────────────

    def _toggle_hist(self, _=None):
        if self._hist_open:
            self._hf.pack_forget()
        else:
            self._refresh_hist()
            self._hf.pack(fill="x", padx=28, pady=(8, 16))
        self._hist_open = not self._hist_open

    def _refresh_hist(self):
        log = load_log()
        self._ht.config(state="normal")
        self._ht.delete("1.0", "end")
        if not log:
            self._ht.insert("end", "  Nenhuma sessao registrada ainda.")
        else:
            total = sum(s["minutes"] for s in log
                        if s.get("completed") and s.get("label") == "Foco")
            self._ht.insert("end", f"  Total focado: {total} min\n\n")
            for s in reversed(log[-6:]):
                ok = "+" if s.get("completed") else "-"
                self._ht.insert("end",
                    f"  [{ok}]  {s['date']}   {s.get('label',''):<14}  {s['minutes']} min\n")
        self._ht.config(state="disabled")


if __name__ == "__main__":
    App().mainloop()
