import tkinter as tk
from tkinter import messagebox
from datetime import datetime, timedelta
from core.constants import (BG_MAIN, BG_CARD, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER,
                             PAD_LG, PAD_MD, PAD_SM,
                             FS_SM, FS_MD, FS_LG, FS_XL)
from core.widgets import header_bar, make_scrollable, register_scroll
from core.database import get_conn

C = COLORS["note"]

def _fmt(d):
    try:
        dt = datetime.strptime(d, "%Y-%m-%d")
        gi = ["Lunedì","Martedì","Mercoledì","Giovedì",
              "Venerdì","Sabato","Domenica"]
        me = ["gennaio","febbraio","marzo","aprile","maggio","giugno",
              "luglio","agosto","settembre","ottobre","novembre","dicembre"]
        return f"{gi[dt.weekday()]} {dt.day} {me[dt.month-1]}"
    except Exception:
        return d


class NotesView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._current = datetime.now().strftime("%Y-%m-%d")
        self._save_job = None
        self._build()
        self._load(self._current)

    def _build(self):
        header_bar(self, "Note del giorno", C["accent"], "📝")

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=PAD_XL, pady=PAD_LG)

        # Navigazione date
        nav = tk.Frame(body, bg=BG_MAIN)
        nav.pack(fill="x", pady=(0, PAD_MD))

        btn_kw = dict(font=(FONT_MAIN, FS_MD), bg=BG_CARD, fg=C["accent"],
                      relief="flat", cursor="hand2", padx=PAD_MD, pady=PAD_SM,
                      highlightbackground=BORDER, highlightthickness=1)

        tk.Button(nav, text="← Ieri", command=self._prev, **btn_kw).pack(side="left")

        self._date_lbl = tk.Label(nav, text="",
                                  font=(FONT_MAIN, FS_LG, "bold"),
                                  fg=TEXT_PRI, bg=BG_MAIN, padx=PAD_MD)
        self._date_lbl.pack(side="left")

        tk.Button(nav, text="Oggi", command=self._today, **btn_kw).pack(side="left")
        tk.Button(nav, text="Domani →", command=self._next, **btn_kw).pack(
            side="left", padx=(PAD_SM, 0))

        self._save_lbl = tk.Label(nav, text="", font=(FONT_MAIN, FS_SM),
                                  fg=TEXT_TER, bg=BG_MAIN)
        self._save_lbl.pack(side="right")

        # Editor
        editor_wrap = tk.Frame(body, bg=BORDER)
        editor_wrap.pack(fill="both", expand=True)
        editor_inner = tk.Frame(editor_wrap, bg=BG_CARD)
        editor_inner.pack(fill="both", expand=True, padx=1, pady=1)

        self._editor = tk.Text(
            editor_inner,
            font=(FONT_MAIN, FS_LG), fg=TEXT_PRI, bg=BG_CARD,
            relief="flat", padx=PAD_XL, pady=PAD_LG,
            wrap="word", undo=True,
            insertbackground=C["accent"],
            selectbackground=C["bg"],
            selectforeground=TEXT_PRI,
            spacing1=4, spacing3=4)
        sc = tk.Scrollbar(editor_inner, command=self._editor.yview)
        self._editor.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        self._editor.pack(fill="both", expand=True)
        self._editor.bind("<KeyRelease>", self._schedule_save)

        # Storico
        hist = tk.Frame(body, bg=BG_MAIN)
        hist.pack(fill="x", pady=(PAD_MD, 0))
        tk.Label(hist, text="Recenti:", font=(FONT_MAIN, FS_SM),
                 fg=TEXT_TER, bg=BG_MAIN).pack(side="left")
        self._hist = hist

    from core.constants import PAD_XL
    PAD_XL = 32

    def _prev(self):
        d = datetime.strptime(self._current, "%Y-%m-%d")
        self._switch(d - timedelta(days=1))

    def _next(self):
        d = datetime.strptime(self._current, "%Y-%m-%d")
        self._switch(d + timedelta(days=1))

    def _today(self):
        self._switch(datetime.now())

    def _switch(self, dt):
        self._force_save()
        self._current = dt.strftime("%Y-%m-%d")
        self._load(self._current)

    def _load(self, ds):
        today = datetime.now().strftime("%Y-%m-%d")
        lbl = _fmt(ds) + ("  (oggi)" if ds == today else "")
        self._date_lbl.config(text=lbl)
        self._editor.delete("1.0", "end")
        conn = get_conn()
        row = conn.execute(
            "SELECT content FROM notes WHERE date=?", (ds,)).fetchone()
        conn.close()
        if row:
            self._editor.insert("1.0", row["content"])
        self._save_lbl.config(text="")
        self._refresh_hist()

    def _save(self, ds, content):
        conn = get_conn()
        conn.execute(
            "INSERT INTO notes(date,content,updated) VALUES(?,?,datetime('now'))"
            " ON CONFLICT(date) DO UPDATE SET content=excluded.content,"
            "updated=datetime('now')", (ds, content))
        conn.commit()
        conn.close()
        self._save_lbl.config(
            text=f"Salvato {datetime.now().strftime('%H:%M')}")

    def _schedule_save(self, e=None):
        if self._save_job:
            self.after_cancel(self._save_job)
        self._save_job = self.after(1500, self._autosave)

    def _autosave(self):
        self._save(self._current, self._editor.get("1.0","end-1c"))
        self._save_job = None

    def _force_save(self):
        if self._save_job:
            self.after_cancel(self._save_job)
            self._save_job = None
        c = self._editor.get("1.0","end-1c")
        if c.strip():
            self._save(self._current, c)

    def _refresh_hist(self):
        for w in self._hist.winfo_children():
            if isinstance(w, tk.Button): w.destroy()
        conn = get_conn()
        rows = conn.execute(
            "SELECT date FROM notes WHERE content!='' "
            "ORDER BY date DESC LIMIT 6").fetchall()
        conn.close()
        for r in rows:
            tk.Button(self._hist, text=_fmt(r["date"]),
                      font=(FONT_MAIN, FS_SM), fg=C["accent"],
                      bg=BG_MAIN, relief="flat", cursor="hand2",
                      padx=PAD_SM,
                      command=lambda d=r["date"]: self._switch(
                          datetime.strptime(d, "%Y-%m-%d"))
                      ).pack(side="left", padx=4)

    def destroy(self):
        self._force_save()
        super().destroy()

# Fix: costante PAD_XL usata prima della definizione
from core.constants import PAD_XL
NotesView.PAD_XL = PAD_XL
