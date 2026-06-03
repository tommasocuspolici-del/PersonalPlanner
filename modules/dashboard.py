import tkinter as tk
from datetime import datetime, date
from core.constants import (COLORS, BG_MAIN, BG_SIDEBAR, BG_STATSBAR, BG_CARD,
                             TEXT_PRI, TEXT_SEC, TEXT_TER, FONT_MAIN, BORDER,
                             PAD_LG, PAD_MD, PAD_SM, PAD_XL,
                             FS_SM, FS_MD, FS_LG, FS_XL, FS_XXL, USER_NAME)
from core.widgets import SectionCard, SectionLabel

SECTIONS = [
    ("note",       "Note del giorno",    "Pensieri e appunti veloci",   "📝"),
    ("diary",      "Diario personale",   "Voce di oggi",                "📖"),
    ("todo",       "To-do list",         "Cosa fare oggi",              "✅"),
    ("deadlines",  "Scadenze",           "In arrivo",                   "⏰"),
    ("payments",   "Pagamenti",          "Programmati e ricorrenti",    "💳"),
    ("shopping",   "Lista della spesa",  "Le tue raccolte acquisti",    "🛒"),
    ("impegni",    "Impegni",            "Studio, lavoro, personale",   "📅"),
    ("calendario", "Calendario",         "Eventi e agenda",             "🗓"),
    ("exams",      "Registro esami",     "Voti e media ponderata",      "📊"),
    ("habits",     "Tracker abitudini",  "Streak di oggi",              "🔁"),
    ("stats",      "Statistiche",        "Grafici e progressi",         "📈"),
    ("books",      "Letture",            "Da leggere e letti",          "📚"),
    ("watchlist",  "Watchlist",          "Film e serie",                "🎬"),
    ("bookmarks",  "Segnalibri",         "Link salvati",                "🔗"),
]

GREETINGS = {
    "morning":   f"Buongiorno, {USER_NAME}!",
    "afternoon": f"Buon pomeriggio, {USER_NAME}!",
    "evening":   f"Buonasera, {USER_NAME}!",
}

def _greeting():
    h = datetime.now().hour
    if h < 12:   return GREETINGS["morning"]
    elif h < 18: return GREETINGS["afternoon"]
    else:        return GREETINGS["evening"]

def _today_str():
    gi = ["Lunedì","Martedì","Mercoledì","Giovedì",
          "Venerdì","Sabato","Domenica"]
    me = ["gennaio","febbraio","marzo","aprile","maggio","giugno",
          "luglio","agosto","settembre","ottobre","novembre","dicembre"]
    n = datetime.now()
    return f"{gi[n.weekday()]} {n.day} {me[n.month-1]} {n.year}"


class StatChip(tk.Frame):
    def __init__(self, parent, label, value, accent, **kw):
        super().__init__(parent, bg=BG_STATSBAR, **kw)
        tk.Label(self, text=label, font=(FONT_MAIN, FS_SM),
                 fg=TEXT_TER, bg=BG_STATSBAR).pack(anchor="w")
        tk.Label(self, text=value, font=(FONT_MAIN, FS_LG, "bold"),
                 fg=accent, bg=BG_STATSBAR).pack(anchor="w", pady=(2,0))


class DashboardView(tk.Frame):
    def __init__(self, parent, navigate_callback,
                 db_counts=None, stats=None,
                 upcoming_events=None, weather=None, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._navigate = navigate_callback
        self._counts   = db_counts or {}
        self._stats    = stats or {}
        self._events   = upcoming_events or []
        self._weather  = weather
        self._build()

    def _build(self):
        # ── Stats bar ────────────────────────────────────────────────
        sbar = tk.Frame(self, bg=BG_STATSBAR,
                        highlightbackground=BORDER,
                        highlightthickness=1)
        sbar.pack(fill="x")

        left_chips = tk.Frame(sbar, bg=BG_STATSBAR)
        left_chips.pack(side="left", padx=PAD_XL, pady=PAD_MD)

        chips = [
            ("Prossima scadenza",
             self._stats.get("next_deadline","—"),
             COLORS["deadlines"]["accent"]),
            ("Prossimo evento",
             self._stats.get("next_event","—"),
             COLORS["calendario"]["accent"]),
            ("Spese del mese",
             self._stats.get("month_spending","€ 0,00"),
             COLORS["payments"]["accent"]),
        ]
        for label, value, accent in chips:
            StatChip(left_chips, label, value, accent).pack(
                side="left", padx=PAD_LG)
            tk.Frame(left_chips, width=1, bg=BORDER).pack(
                side="left", fill="y", pady=PAD_SM)

        # Meteo
        meteo = tk.Frame(sbar, bg=BG_STATSBAR)
        meteo.pack(side="right", padx=PAD_XL, pady=PAD_MD)
        if self._weather:
            w = self._weather
            tk.Label(meteo,
                     text=f"{w['icon']}  {w['temp']}",
                     font=(FONT_MAIN, FS_XL, "bold"),
                     bg=BG_STATSBAR, fg=TEXT_PRI).pack(anchor="e")
            tk.Label(meteo,
                     text=f"{w['city']} · {w['desc']}",
                     font=(FONT_MAIN, FS_SM),
                     bg=BG_STATSBAR, fg=TEXT_TER).pack(anchor="e")
        else:
            tk.Label(meteo, text="🌤  —",
                     font=(FONT_MAIN, FS_LG),
                     bg=BG_STATSBAR, fg=TEXT_SEC).pack(anchor="e")
            tk.Label(meteo, text="Configura in Impostazioni",
                     font=(FONT_MAIN, FS_SM),
                     bg=BG_STATSBAR, fg=TEXT_TER).pack(anchor="e")

        # ── Header saluto ─────────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG_SIDEBAR,
                       highlightbackground=BORDER,
                       highlightthickness=1)
        hdr.pack(fill="x")
        tk.Label(hdr, text=_greeting(),
                 font=(FONT_MAIN, FS_XXL, "bold"),
                 bg=BG_SIDEBAR, fg=TEXT_PRI).pack(
                 side="left", padx=PAD_XL, pady=PAD_LG)
        tk.Label(hdr, text=_today_str(),
                 font=(FONT_MAIN, FS_MD),
                 bg=BG_SIDEBAR, fg=TEXT_SEC).pack(side="left")

        # ── Banner prossimo evento ────────────────────────────────────
        if True:  # sempre visibile
            c = COLORS["calendario"]
            banner = tk.Frame(self, bg=c["bg"])
            banner.pack(fill="x")
            tk.Frame(banner, bg=c["accent"], width=6).pack(
                side="left", fill="y")
            inner_b = tk.Frame(banner, bg=c["bg"])
            inner_b.pack(side="left", fill="both", expand=True,
                         padx=PAD_LG, pady=PAD_MD)
            if self._events:
                ev = self._events[0]
                line1 = f"🗓  {ev.get('date','')}"\
                        + (f"  ·  {ev['start_h']}" if ev.get('start_h') else "")
                tk.Label(inner_b, text=line1,
                         font=(FONT_MAIN, FS_SM),
                         fg=c["text"], bg=c["bg"]).pack(anchor="w")
                tk.Label(inner_b, text=ev.get("title",""),
                         font=(FONT_MAIN, FS_MD, "bold"),
                         fg=c["text"], bg=c["bg"]).pack(anchor="w")
            else:
                tk.Label(inner_b, text="Nessun evento imminente",
                         font=(FONT_MAIN, FS_MD),
                         fg=c["text"], bg=c["bg"]).pack(anchor="w")
            arr = tk.Label(banner, text="→",
                           font=(FONT_MAIN, FS_XL),
                           fg=c["accent"], bg=c["bg"],
                           cursor="hand2")
            arr.pack(side="right", padx=PAD_LG)
            for w in [banner, inner_b, arr] + inner_b.winfo_children():
                w.bind("<Button-1>",
                       lambda e: self._navigate("calendario"))

        # ── Scrollable grid ───────────────────────────────────────────
        canvas = tk.Canvas(self, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        body = tk.Frame(canvas, bg=BG_MAIN)
        win  = canvas.create_window((0,0), window=body, anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        body.bind("<Configure>",
                  lambda e: canvas.configure(
                      scrollregion=canvas.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas)

        wrapper = tk.Frame(body, bg=BG_MAIN)
        wrapper.pack(fill="both", expand=True,
                     padx=PAD_LG, pady=PAD_LG)

        groups = [
            ("Produttività",
             ["note","diary","todo","deadlines","payments","shopping"]),
            ("Agenda & Impegni", ["impegni","calendario"]),
            ("Studio",           ["exams"]),
            ("Personale",
             ["habits","stats","books","watchlist","bookmarks"]),
        ]

        row = 0
        for group_label, keys in groups:
            SectionLabel(wrapper, group_label).grid(
                row=row, column=0, columnspan=3,
                sticky="w",
                pady=(PAD_LG if row > 0 else 0, PAD_SM))
            row += 1
            for i, key in enumerate(keys):
                self._card(wrapper, key, row=row + i//3, col=i%3)
            row += (len(keys)-1)//3 + 1

        for c in range(3):
            wrapper.columnconfigure(c, weight=1, uniform="col")

    def _card(self, parent, key, row, col):
        sec = next((s for s in SECTIONS if s[0]==key), None)
        if not sec: return
        _, title, subtitle, icon = sec
        c = COLORS.get(key, COLORS["note"])
        SectionCard(
            parent, title=title, subtitle=subtitle, icon=icon,
            bg=c["bg"], accent=c["accent"], text_color=c["text"],
            command=lambda k=key: self._navigate(k),
            badge=self._counts.get(key),
        ).grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
