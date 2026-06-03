"""
Diario personale — accesso con PIN (4-8 cifre), autosalvataggio.
"""
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
import hashlib

from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn, setting_get, setting_set

C = COLORS["diary"]


def _hash(pin: str) -> str:
    return hashlib.sha256(pin.encode()).hexdigest()


def _fmt_date(d: str) -> str:
    try:
        dt = datetime.strptime(d, "%Y-%m-%d")
        giorni = ["Lunedì","Martedì","Mercoledì","Giovedì",
                  "Venerdì","Sabato","Domenica"]
        mesi   = ["gennaio","febbraio","marzo","aprile","maggio","giugno",
                  "luglio","agosto","settembre","ottobre","novembre","dicembre"]
        return f"{giorni[dt.weekday()]} {dt.day} {mesi[dt.month-1]}"
    except Exception:
        return d


class PinGate(tk.Frame):
    """Schermata di sblocco / impostazione PIN."""
    def __init__(self, parent, on_unlock, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._on_unlock = on_unlock
        stored = setting_get("diary_pin_hash")
        self._setup_mode = stored is None
        self._stored_hash = stored
        self._build()

    def _build(self):
        inner = tk.Frame(self, bg=BG_MAIN)
        inner.place(relx=.5, rely=.5, anchor="center")

        tk.Label(inner, text="📖", font=(FONT_MAIN, 40),
                 bg=BG_MAIN).pack()
        tk.Label(inner,
                 text="Crea il tuo PIN" if self._setup_mode else "Inserisci PIN",
                 font=(FONT_MAIN, 16, "bold"), fg=TEXT_PRI,
                 bg=BG_MAIN).pack(pady=(10, 4))
        tk.Label(inner,
                 text="4-8 cifre numeriche" if self._setup_mode
                 else "Diario protetto",
                 font=(FONT_MAIN, 10), fg=TEXT_SEC,
                 bg=BG_MAIN).pack()

        self._pin_var = tk.StringVar()
        entry = tk.Entry(inner, textvariable=self._pin_var,
                         show="●", font=(FONT_MAIN, 18),
                         justify="center", width=10,
                         relief="flat", bg=BG_SIDEBAR,
                         highlightbackground=C["accent"],
                         highlightthickness=2,
                         fg=TEXT_PRI, insertbackground=C["accent"])
        entry.pack(pady=14)
        entry.bind("<Return>", lambda e: self._submit())
        entry.focus()

        if self._setup_mode:
            self._pin2_var = tk.StringVar()
            entry2 = tk.Entry(inner, textvariable=self._pin2_var,
                              show="●", font=(FONT_MAIN, 18),
                              justify="center", width=10,
                              relief="flat", bg=BG_SIDEBAR,
                              highlightbackground=BORDER_LIGHT,
                              highlightthickness=2,
                              fg=TEXT_PRI)
            entry2.pack()
            tk.Label(inner, text="Conferma PIN",
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=(2, 10))
            entry2.bind("<Return>", lambda e: self._submit())

        self._msg = tk.Label(inner, text="", font=(FONT_MAIN, 10),
                             fg="#D85A30", bg=BG_MAIN)
        self._msg.pack()

        tk.Button(inner,
                  text="Imposta PIN" if self._setup_mode else "Sblocca",
                  font=(FONT_MAIN, 11, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  padx=20, pady=8, cursor="hand2",
                  command=self._submit).pack(pady=8)

    def _submit(self):
        pin = self._pin_var.get().strip()
        if not pin.isdigit() or not (4 <= len(pin) <= 8):
            self._msg.config(text="Il PIN deve essere di 4-8 cifre numeriche.")
            return

        if self._setup_mode:
            pin2 = getattr(self, "_pin2_var", tk.StringVar()).get().strip()
            if pin != pin2:
                self._msg.config(text="I PIN non coincidono.")
                return
            setting_set("diary_pin_hash", _hash(pin))
            self._on_unlock()
        else:
            if _hash(pin) == self._stored_hash:
                self._on_unlock()
            else:
                self._msg.config(text="PIN errato. Riprova.")
                self._pin_var.set("")


class DiaryView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._unlocked     = False
        self._current_date = datetime.now().strftime("%Y-%m-%d")
        self._save_job     = None
        self._show_gate()

    def _show_gate(self):
        gate = PinGate(self, on_unlock=self._unlock)
        gate.pack(fill="both", expand=True)
        self._gate = gate

    def _unlock(self):
        self._gate.destroy()
        self._unlocked = True
        self._build_editor()

    # ── Build editor ─────────────────────────────────────────────────
    def _build_editor(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="📖  Diario personale",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        # Tasto blocca
        tk.Button(hdr, text="🔒  Blocca",
                  font=(FONT_MAIN, 10), bg=C["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  command=self._lock).pack(side="right", padx=16)

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # Navigazione date
        nav = tk.Frame(body, bg=BG_MAIN)
        nav.pack(fill="x", pady=(0, 10))

        btn_s = dict(font=(FONT_MAIN, 10), bg=BG_SIDEBAR,
                     fg=C["accent"], relief="flat", cursor="hand2",
                     padx=10, pady=8,
                     highlightbackground=BORDER_LIGHT,
                     highlightthickness=1)

        tk.Button(nav, text="← Prec", command=self._prev_day,
                  **btn_s).pack(side="left")
        self._date_lbl = tk.Label(nav, text="",
                                  font=(FONT_MAIN, 12, "bold"),
                                  fg=TEXT_PRI, bg=BG_MAIN)
        self._date_lbl.pack(side="left", padx=14)
        tk.Button(nav, text="Oggi", command=self._go_today,
                  **btn_s).pack(side="left")
        tk.Button(nav, text="Succ →", command=self._next_day,
                  **btn_s).pack(side="left", padx=(6,0))

        self._autosave_lbl = tk.Label(nav, text="",
                                      font=(FONT_MAIN, 10),
                                      fg=TEXT_TER, bg=BG_MAIN)
        self._autosave_lbl.pack(side="right")

        # Editor
        ef = tk.Frame(body, bg=BG_SIDEBAR,
                      highlightbackground=BORDER_LIGHT,
                      highlightthickness=1)
        ef.pack(fill="both", expand=True)

        self._editor = tk.Text(
            ef, font=(FONT_MAIN, 12), fg=TEXT_PRI, bg=BG_SIDEBAR,
            relief="flat", padx=16, pady=14, wrap="word", undo=True,
            insertbackground=C["accent"],
            selectbackground=C["bg"], selectforeground=TEXT_PRI,
        )
        sc = tk.Scrollbar(ef, command=self._editor.yview)
        self._editor.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        self._editor.pack(fill="both", expand=True)
        self._editor.bind("<KeyRelease>", self._schedule_autosave)

        self._load(self._current_date)

    # ── Navigazione ───────────────────────────────────────────────────
    def _prev_day(self):
        d = datetime.strptime(self._current_date, "%Y-%m-%d")
        self._switch(d - timedelta(days=1))

    def _next_day(self):
        d = datetime.strptime(self._current_date, "%Y-%m-%d")
        self._switch(d + timedelta(days=1))

    def _go_today(self):
        self._switch(datetime.now())

    def _switch(self, dt):
        self._force_save()
        self._current_date = dt.strftime("%Y-%m-%d")
        self._load(self._current_date)

    def _lock(self):
        self._force_save()
        for w in self.winfo_children():
            w.destroy()
        self._unlocked = False
        self._show_gate()

    # ── DB ────────────────────────────────────────────────────────────
    def _load(self, date_str):
        self._date_lbl.config(text=_fmt_date(date_str))
        self._editor.delete("1.0", "end")
        conn = get_conn()
        row = conn.execute(
            "SELECT content FROM diary WHERE date=?", (date_str,)).fetchone()
        conn.close()
        if row:
            self._editor.insert("1.0", row["content"])
        self._autosave_lbl.config(text="")

    def _save(self, date_str, content):
        conn = get_conn()
        conn.execute(
            "INSERT INTO diary(date,content,updated) VALUES(?,?,datetime('now')) "
            "ON CONFLICT(date) DO UPDATE SET content=excluded.content,"
            "updated=datetime('now')",
            (date_str, content))
        conn.commit()
        conn.close()
        self._autosave_lbl.config(
            text=f"Salvato {datetime.now().strftime('%H:%M')}")

    def _schedule_autosave(self, event=None):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(1500, self._autosave)

    def _autosave(self):
        if not self._unlocked:
            return
        content = self._editor.get("1.0", "end-1c")
        self._save(self._current_date, content)
        self._save_job = None

    def _force_save(self):
        if not self._unlocked:
            return
        if self._save_job:
            self.after_cancel(self._save_job)
            self._save_job = None
        content = self._editor.get("1.0", "end-1c")
        if content.strip():
            self._save(self._current_date, content)

    def destroy(self):
        self._force_save()
        super().destroy()
