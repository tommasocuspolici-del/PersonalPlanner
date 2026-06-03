"""
Impegni — agenda unificata Studio / Lavoro / Personale / Altro.
Vista: lista giornaliera con navigazione + form aggiunta.
"""
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date, timedelta
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT,
                             IMPEGNO_TYPES)
from core.database import get_conn

C = COLORS["impegni"]

TYPE_COLORS = {
    "Studio":    "#534AB7",
    "Lavoro":    "#0F6E56",
    "Personale": "#D85A30",
    "Altro":     "#BA7517",
}

DAYS_IT  = ["Lunedì","Martedì","Mercoledì","Giovedì",
             "Venerdì","Sabato","Domenica"]
MONTHS_IT = ["gennaio","febbraio","marzo","aprile","maggio","giugno",
              "luglio","agosto","settembre","ottobre","novembre","dicembre"]


def _fmt(d: str) -> str:
    try:
        dt = datetime.strptime(d, "%Y-%m-%d")
        return f"{DAYS_IT[dt.weekday()]} {dt.day} {MONTHS_IT[dt.month-1]} {dt.year}"
    except Exception:
        return d


class ImpegniView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._current = date.today()
        self._build()
        self._refresh()

    # ── Layout ────────────────────────────────────────────────────────
    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="📅  Impegni",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # ── Form aggiunta ─────────────────────────────────────────────
        form = tk.Frame(body, bg=BG_SIDEBAR,
                        highlightbackground=BORDER_LIGHT,
                        highlightthickness=1)
        form.pack(fill="x", pady=(0, 14))

        r1 = tk.Frame(form, bg=BG_SIDEBAR)
        r1.pack(fill="x", padx=14, pady=(12, 6))

        # Titolo
        col_title = tk.Frame(r1, bg=BG_SIDEBAR)
        col_title.pack(side="left", fill="x", expand=True)
        tk.Label(col_title, text="Titolo *", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._title_var = tk.StringVar()
        tk.Entry(col_title, textvariable=self._title_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).pack(
                 fill="x", ipady=8)

        # Tipo
        col_tipo = tk.Frame(r1, bg=BG_SIDEBAR)
        col_tipo.pack(side="left", padx=(14, 0))
        tk.Label(col_tipo, text="Tipo", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._tipo_var = tk.StringVar(value="Studio")
        om = tk.OptionMenu(col_tipo, self._tipo_var, *IMPEGNO_TYPES)
        om.config(font=(FONT_MAIN, 10), bg="#F8F8F6",
                  fg=TEXT_PRI, relief="flat", highlightthickness=0,
                  width=10)
        om.pack(anchor="w")

        r2 = tk.Frame(form, bg=BG_SIDEBAR)
        r2.pack(fill="x", padx=14, pady=(0, 12))

        # Data
        col_date = tk.Frame(r2, bg=BG_SIDEBAR)
        col_date.pack(side="left")
        tk.Label(col_date, text="Data (AAAA-MM-GG)", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._date_var = tk.StringVar(
            value=self._current.strftime("%Y-%m-%d"))
        tk.Entry(col_date, textvariable=self._date_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=14, padx=12
                 ).pack(anchor="w", ipady=8)

        # Orario inizio
        col_s = tk.Frame(r2, bg=BG_SIDEBAR)
        col_s.pack(side="left", padx=(12, 0))
        tk.Label(col_s, text="Inizio (HH:MM)", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._start_var = tk.StringVar()
        tk.Entry(col_s, textvariable=self._start_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=8, padx=12
                 ).pack(anchor="w", ipady=8)

        # Orario fine
        col_e = tk.Frame(r2, bg=BG_SIDEBAR)
        col_e.pack(side="left", padx=(12, 0))
        tk.Label(col_e, text="Fine (HH:MM)", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._end_var = tk.StringVar()
        tk.Entry(col_e, textvariable=self._end_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=8, padx=12
                 ).pack(anchor="w", ipady=8)

        # Luogo
        col_loc = tk.Frame(r2, bg=BG_SIDEBAR)
        col_loc.pack(side="left", padx=(12, 0), fill="x", expand=True)
        tk.Label(col_loc, text="Luogo", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._loc_var = tk.StringVar()
        tk.Entry(col_loc, textvariable=self._loc_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12
                 ).pack(fill="x", ipady=8)

        tk.Button(r2, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(side="right",
                                          padx=(14, 0), anchor="s")

        # ── Navigazione giornaliera ───────────────────────────────────
        nav = tk.Frame(body, bg=BG_MAIN)
        nav.pack(fill="x", pady=(0, 8))

        btn_s = dict(font=(FONT_MAIN, 10), bg=BG_SIDEBAR,
                     fg=C["accent"], relief="flat", cursor="hand2",
                     padx=10, pady=8,
                     highlightbackground=BORDER_LIGHT,
                     highlightthickness=1)
        tk.Button(nav, text="← Ieri",
                  command=self._prev, **btn_s).pack(side="left")

        self._nav_lbl = tk.Label(nav, text="",
                                 font=(FONT_MAIN, 12, "bold"),
                                 fg=TEXT_PRI, bg=BG_MAIN)
        self._nav_lbl.pack(side="left", padx=14)

        tk.Button(nav, text="Oggi",
                  command=self._today, **btn_s).pack(side="left")
        tk.Button(nav, text="Domani →",
                  command=self._next, **btn_s).pack(
                  side="left", padx=(6, 0))

        # Filtro tipo
        self._tipo_filter = tk.StringVar(value="Tutti")
        filt = tk.Frame(nav, bg=BG_MAIN)
        filt.pack(side="right")
        tk.Label(filt, text="Mostra:", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_MAIN).pack(side="left", padx=(0,4))
        for t in ["Tutti"] + IMPEGNO_TYPES:
            tk.Radiobutton(
                filt, text=t, variable=self._tipo_filter, value=t,
                font=(FONT_MAIN, 10),
                fg=TYPE_COLORS.get(t, TEXT_SEC),
                bg=BG_MAIN, activebackground=BG_MAIN,
                selectcolor=BG_MAIN,
                command=self._refresh
            ).pack(side="left", pady=8)

        # ── Lista impegni ─────────────────────────────────────────────
        canvas = tk.Canvas(body, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        self._list_frame = tk.Frame(canvas, bg=BG_MAIN)
        win = canvas.create_window(
            (0, 0), window=self._list_frame, anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        self._list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas)

    # ── Navigazione ───────────────────────────────────────────────────
    def _prev(self):
        self._current -= timedelta(days=1)
        self._date_var.set(self._current.strftime("%Y-%m-%d"))
        self._refresh()

    def _next(self):
        self._current += timedelta(days=1)
        self._date_var.set(self._current.strftime("%Y-%m-%d"))
        self._refresh()

    def _today(self):
        self._current = date.today()
        self._date_var.set(self._current.strftime("%Y-%m-%d"))
        self._refresh()

    # ── DB ────────────────────────────────────────────────────────────
    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()

        today_str = self._current.strftime("%Y-%m-%d")
        is_today  = self._current == date.today()
        lbl = _fmt(today_str) + ("  (oggi)" if is_today else "")
        self._nav_lbl.config(text=lbl)

        filt = self._tipo_filter.get()
        conn = get_conn()
        if filt == "Tutti":
            rows = conn.execute(
                "SELECT * FROM impegni WHERE date=? "
                "ORDER BY start_h", (today_str,)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM impegni WHERE date=? AND tipo=? "
                "ORDER BY start_h", (today_str, filt)).fetchall()
        conn.close()

        if not rows:
            tk.Label(self._list_frame,
                     text="Nessun impegno per questo giorno.",
                     font=(FONT_MAIN, 11), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
            return

        for item in rows:
            self._item_row(item)

    def _item_row(self, item):
        tipo_color = TYPE_COLORS.get(item["tipo"], C["accent"])
        row = tk.Frame(self._list_frame, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        tk.Frame(row, width=5, bg=tipo_color).pack(side="left", fill="y")

        # Orario
        time_str = ""
        if item["start_h"]:
            time_str = item["start_h"]
            if item["end_h"]:
                time_str += f" – {item['end_h']}"
        time_col = tk.Frame(row, bg=BG_SIDEBAR, width=90)
        time_col.pack(side="left", fill="y")
        time_col.pack_propagate(False)
        tk.Label(time_col, text=time_str,
                 font=(FONT_MAIN, 10, "bold"),
                 fg=tipo_color, bg=BG_SIDEBAR).pack(
                 anchor="w", padx=10, pady=12)

        # Info
        inner = tk.Frame(row, bg=BG_SIDEBAR)
        inner.pack(side="left", fill="both", expand=True, pady=10)
        tk.Label(inner, text=item["title"],
                 font=(FONT_MAIN, 12, "bold"),
                 fg=TEXT_PRI, bg=BG_SIDEBAR,
                 anchor="w").pack(fill="x")

        meta = [item["tipo"]]
        if item["location"]:
            meta.append(f"📍 {item['location']}")
        tk.Label(inner, text="  ·  ".join(meta),
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR, anchor="w").pack(fill="x")

        # Badge tipo
        tk.Label(row, text=item["tipo"],
                 font=(FONT_MAIN, 10, "bold"),
                 bg=tipo_color, fg="white",
                 padx=12, pady=6).pack(
                 side="right", padx=12)

        # Elimina
        tk.Button(row, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="right", padx=4)

    def _add(self):
        title = self._title_var.get().strip()
        if not title:
            messagebox.showwarning("Campo mancante",
                                   "Inserisci un titolo.", parent=self)
            return
        date_str = self._date_var.get().strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Data non valida",
                                   "Formato: AAAA-MM-GG", parent=self)
            return

        conn = get_conn()
        conn.execute(
            "INSERT INTO impegni(title,tipo,date,start_h,end_h,location)"
            " VALUES(?,?,?,?,?,?)",
            (title, self._tipo_var.get(), date_str,
             self._start_var.get().strip(),
             self._end_var.get().strip(),
             self._loc_var.get().strip()))
        conn.commit()
        conn.close()
        self._title_var.set("")
        self._start_var.set("")
        self._end_var.set("")
        self._loc_var.set("")
        try:
            self._current = datetime.strptime(
                date_str, "%Y-%m-%d").date()
        except Exception:
            pass
        self._refresh()

    def _delete(self, item_id):
        conn = get_conn()
        conn.execute("DELETE FROM impegni WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh()
