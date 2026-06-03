import tkinter as tk
from core.constants import (COLORS, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, APP_NAME, BORDER,
                             PAD_MD, PAD_SM, FS_SM, FS_MD, FS_LG)

NAV_ITEMS = [
    ("dashboard",  "🏠", "Dashboard"),
    None,
    ("note",       "📝", "Note del giorno"),
    ("diary",      "📖", "Diario"),
    ("todo",       "✅", "To-do"),
    ("deadlines",  "⏰", "Scadenze"),
    ("payments",   "💳", "Pagamenti"),
    ("shopping",   "🛒", "Lista spesa"),
    None,
    ("impegni",    "📅", "Impegni"),
    ("calendario", "🗓", "Calendario"),
    ("exams",      "📊", "Registro esami"),
    None,
    ("habits",     "🔁", "Abitudini"),
    ("stats",      "📈", "Statistiche"),
    ("books",      "📚", "Letture"),
    ("watchlist",  "🎬", "Watchlist"),
    ("bookmarks",  "🔗", "Segnalibri"),
    None,
    ("settings",   "⚙️",  "Impostazioni"),
]

SIDEBAR_W = 230


class Sidebar(tk.Frame):
    def __init__(self, parent, navigate_callback, **kw):
        super().__init__(parent, bg=BG_SIDEBAR, width=SIDEBAR_W,
                         highlightbackground=BORDER,
                         highlightthickness=1, **kw)
        self.pack_propagate(False)
        self._navigate = navigate_callback
        self._active   = "dashboard"
        self._buttons  = {}
        self._build()

    def _build(self):
        # Logo
        logo = tk.Frame(self, bg=BG_SIDEBAR)
        logo.pack(fill="x", padx=PAD_MD, pady=(PAD_MD+4, PAD_MD))
        tk.Label(logo, text="◈", font=(FONT_MAIN, 20, "bold"),
                 fg=COLORS["note"]["accent"],
                 bg=BG_SIDEBAR).pack(side="left")
        tk.Label(logo, text=APP_NAME,
                 font=(FONT_MAIN, FS_MD, "bold"),
                 fg=TEXT_PRI, bg=BG_SIDEBAR).pack(side="left", padx=10)

        tk.Frame(self, height=1, bg=BORDER).pack(fill="x", padx=PAD_MD)

        # Scroll per voci menu
        canvas = tk.Canvas(self, bg=BG_SIDEBAR,
                           highlightthickness=0, borderwidth=0)
        canvas.pack(fill="both", expand=True)
        menu = tk.Frame(canvas, bg=BG_SIDEBAR)
        canvas.create_window((0,0), window=menu, anchor="nw",
                              width=SIDEBAR_W)
        menu.bind("<Configure>",
                  lambda e: canvas.configure(
                      scrollregion=canvas.bbox("all")))

        for item in NAV_ITEMS:
            if item is None:
                tk.Frame(menu, height=1,
                         bg="#EEEDE8").pack(
                         fill="x", padx=PAD_MD, pady=PAD_SM)
                continue
            key, icon, label = item
            btn = self._make_btn(menu, key, icon, label)
            self._buttons[key] = btn

        tk.Label(self, text="v1.4",
                 font=(FONT_MAIN, FS_SM), fg=TEXT_TER,
                 bg=BG_SIDEBAR).pack(side="bottom", pady=PAD_SM)

    def _make_btn(self, parent, key, icon, label):
        frame = tk.Frame(parent, bg=BG_SIDEBAR, cursor="hand2")
        frame.pack(fill="x", padx=PAD_SM, pady=2)

        icon_lbl = tk.Label(frame, text=icon,
                            font=(FONT_MAIN, FS_MD),
                            bg=BG_SIDEBAR, fg=TEXT_SEC,
                            width=3, anchor="center")
        icon_lbl.pack(side="left", padx=(PAD_SM, 4), pady=PAD_SM)

        txt_lbl = tk.Label(frame, text=label,
                           font=(FONT_MAIN, FS_SM),
                           bg=BG_SIDEBAR, fg=TEXT_SEC,
                           anchor="w")
        txt_lbl.pack(side="left", fill="x", expand=True)

        def go(e=None):
            self.set_active(key)
            self._navigate(key)

        for w in (frame, icon_lbl, txt_lbl):
            w.bind("<Button-1>", go)
            w.bind("<Enter>", lambda e, f=frame: self._hover(f, True))
            w.bind("<Leave>", lambda e, f=frame: self._hover(f, False))

        return frame

    def _hover(self, frame, entering):
        if frame is self._buttons.get(self._active):
            return
        col = "#F4F3EE" if entering else BG_SIDEBAR
        self._recolor(frame, col, TEXT_SEC)

    def set_active(self, key):
        if self._active in self._buttons:
            self._recolor(self._buttons[self._active],
                          BG_SIDEBAR, TEXT_SEC)
        self._active = key
        if key in self._buttons:
            accent = COLORS.get(key, {}).get("accent", "#534AB7")
            bg_sel = COLORS.get(key, {}).get("bg", "#F0EFFE")
            self._recolor(self._buttons[key], bg_sel, accent)

    def _recolor(self, frame, bg, fg):
        try: frame.config(bg=bg)
        except Exception: pass
        for w in frame.winfo_children():
            try:
                w.config(bg=bg)
                if isinstance(w, tk.Label): w.config(fg=fg)
            except Exception: pass
