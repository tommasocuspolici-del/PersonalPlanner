"""
Calendario — vista mensile con eventi, form aggiunta, banner prossimo evento.
Sync iCloud gestita nel modulo icloud_sync (Fase 4).
"""
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date, timedelta
import calendar

from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C       = COLORS["calendario"]
C_IMP   = COLORS["impegni"]

MONTHS_IT = ["","Gennaio","Febbraio","Marzo","Aprile","Maggio","Giugno",
              "Luglio","Agosto","Settembre","Ottobre","Novembre","Dicembre"]
DAYS_HDR  = ["Lun","Mar","Mer","Gio","Ven","Sab","Dom"]


class CalendarioView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        today          = date.today()
        self._year     = today.year
        self._month    = today.month
        self._selected = today
        self._build()
        self._draw_calendar()
        self._refresh_events()

    # ── Layout principale ────────────────────────────────────────────
    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="🗓  Calendario",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        # Sync status placeholder
        self._sync_lbl = tk.Label(
            hdr, text="☁ iCloud: non configurato",
            font=(FONT_MAIN, 10), fg="white", bg=C["accent"])
        self._sync_lbl.pack(side="right", padx=16)

        # Corpo: calendario sx | lista eventi dx
        pane = tk.Frame(self, bg=BG_MAIN)
        pane.pack(fill="both", expand=True)

        # ── Pannello calendario ───────────────────────────────────────
        self._cal_panel = tk.Frame(pane, bg=BG_SIDEBAR, width=380,
                                   highlightbackground=BORDER_LIGHT,
                                   highlightthickness=1)
        self._cal_panel.pack(side="left", fill="y")
        self._cal_panel.pack_propagate(False)

        # Navigazione mese
        nav = tk.Frame(self._cal_panel, bg=BG_SIDEBAR)
        nav.pack(fill="x", padx=10, pady=(14, 6))

        btn_s = dict(font=(FONT_MAIN, 12), bg=BG_SIDEBAR,
                     fg=C["accent"], relief="flat", cursor="hand2")
        tk.Button(nav, text="‹", command=self._prev_month,
                  **btn_s).pack(side="left")

        self._month_lbl = tk.Label(nav, text="",
                                   font=(FONT_MAIN, 13, "bold"),
                                   fg=TEXT_PRI, bg=BG_SIDEBAR)
        self._month_lbl.pack(side="left", expand=True)

        tk.Button(nav, text="›", command=self._next_month,
                  **btn_s).pack(side="right")
        tk.Button(nav, text="Oggi", command=self._go_today,
                  font=(FONT_MAIN, 10), bg=C["bg"], fg=C["accent"],
                  relief="flat", cursor="hand2",
                  padx=12, pady=6).pack(side="right", padx=4)

        # Griglia giorni
        self._grid_frame = tk.Frame(self._cal_panel, bg=BG_SIDEBAR)
        self._grid_frame.pack(fill="both", expand=True,
                              padx=10, pady=8)

        # ── Pannello destro: form + lista eventi ──────────────────────
        right = tk.Frame(pane, bg=BG_MAIN)
        right.pack(side="left", fill="both", expand=True)

        self._day_lbl = tk.Label(right, text="",
                                 font=(FONT_MAIN, 13, "bold"),
                                 fg=TEXT_PRI, bg=BG_MAIN,
                                 padx=20, pady=12)
        self._day_lbl.pack(anchor="w")

        # Form aggiunta evento
        form = tk.Frame(right, bg=BG_SIDEBAR,
                        highlightbackground=BORDER_LIGHT,
                        highlightthickness=1)
        form.pack(fill="x", padx=20, pady=(0, 12))

        fp = tk.Frame(form, bg=BG_SIDEBAR)
        fp.pack(fill="x", padx=14, pady=12)

        # Titolo evento
        tk.Label(fp, text="Titolo evento *",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).grid(row=0, column=0, sticky="w")
        self._ev_title = tk.StringVar()
        tk.Entry(fp, textvariable=self._ev_title,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).grid(
                 row=1, column=0, sticky="ew", ipady=8,
                 columnspan=3, pady=(2, 8))

        # Orari
        tk.Label(fp, text="Inizio",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).grid(row=2, column=0, sticky="w")
        tk.Label(fp, text="Fine",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).grid(row=2, column=1, sticky="w",
                                      padx=(12, 0))

        self._ev_start = tk.StringVar()
        self._ev_end   = tk.StringVar()
        self._ev_allday = tk.BooleanVar(value=False)

        tk.Entry(fp, textvariable=self._ev_start,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=8, padx=6).grid(
                 row=3, column=0, sticky="w", ipady=8)

        tk.Entry(fp, textvariable=self._ev_end,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=8, padx=6).grid(
                 row=3, column=1, sticky="w", padx=(12, 0), ipady=8)

        tk.Checkbutton(fp, text="Tutto il giorno",
                       variable=self._ev_allday,
                       font=(FONT_MAIN, 10),
                       fg=TEXT_SEC, bg=BG_SIDEBAR,
                       activebackground=BG_SIDEBAR,
                       selectcolor=BG_SIDEBAR).grid(
                       row=3, column=2, sticky="w", padx=(12, 0))

        # Luogo
        tk.Label(fp, text="Luogo",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).grid(row=4, column=0,
                                      sticky="w", pady=(8, 0))
        self._ev_loc = tk.StringVar()
        tk.Entry(fp, textvariable=self._ev_loc,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).grid(
                 row=5, column=0, sticky="ew", ipady=8,
                 columnspan=3, pady=(8, 0))

        fp.columnconfigure(0, weight=1)

        tk.Button(form, text="+ Aggiungi evento",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add_event).pack(
                  padx=14, pady=(0, 12), anchor="e")

        # Lista eventi giorno selezionato
        self._ev_frame = tk.Frame(right, bg=BG_MAIN)
        self._ev_frame.pack(fill="both", expand=True,
                            padx=20, pady=(0, 16))

    # ── Disegno griglia mensile ───────────────────────────────────────
    def _draw_calendar(self):
        for w in self._grid_frame.winfo_children():
            w.destroy()

        self._month_lbl.config(
            text=f"{MONTHS_IT[self._month]} {self._year}")

        today = date.today()

        # Intestazioni giorni
        for col, d in enumerate(DAYS_HDR):
            color = "#D85A30" if col >= 5 else TEXT_TER
            tk.Label(self._grid_frame, text=d,
                     font=(FONT_MAIN, 10, "bold"),
                     fg=color, bg=BG_SIDEBAR,
                     width=4).grid(row=0, column=col, pady=(0, 8))

        # Recupera giorni con eventi
        first = date(self._year, self._month, 1)
        last  = date(self._year, self._month,
                     calendar.monthrange(self._year, self._month)[1])
        conn  = get_conn()
        ev_dates = set(r[0] for r in conn.execute(
            "SELECT DISTINCT date FROM calendar_events "
            "WHERE date >= ? AND date <= ?",
            (first.isoformat(), last.isoformat())).fetchall())
        imp_dates = set(r[0] for r in conn.execute(
            "SELECT DISTINCT date FROM impegni "
            "WHERE date >= ? AND date <= ?",
            (first.isoformat(), last.isoformat())).fetchall())
        conn.close()

        cal = calendar.monthcalendar(self._year, self._month)
        for row_i, week in enumerate(cal):
            for col_i, day in enumerate(week):
                if day == 0:
                    tk.Label(self._grid_frame, text="",
                             bg=BG_SIDEBAR, width=4
                             ).grid(row=row_i+1, column=col_i)
                    continue

                d = date(self._year, self._month, day)
                d_str = d.isoformat()
                is_today    = (d == today)
                is_selected = (d == self._selected)
                is_weekend  = col_i >= 5
                has_event   = d_str in ev_dates
                has_imp     = d_str in imp_dates

                if is_selected:
                    bg_day = C["accent"]
                    fg_day = "white"
                elif is_today:
                    bg_day = C["bg"]
                    fg_day = C["accent"]
                elif is_weekend:
                    bg_day = BG_SIDEBAR
                    fg_day = "#D85A30"
                else:
                    bg_day = BG_SIDEBAR
                    fg_day = TEXT_PRI

                cell = tk.Frame(self._grid_frame, bg=BG_SIDEBAR)
                cell.grid(row=row_i+1, column=col_i,
                          padx=1, pady=1, sticky="nsew")

                btn = tk.Button(
                    cell, text=str(day),
                    font=(FONT_MAIN, 10,
                          "bold" if is_today or is_selected
                          else "normal"),
                    fg=fg_day, bg=bg_day,
                    width=3, relief="flat", cursor="hand2",
                    command=lambda dt=d: self._select_day(dt))
                btn.pack()

                # Dot indicatori
                if has_event or has_imp:
                    dots = tk.Frame(cell, bg=BG_SIDEBAR)
                    dots.pack()
                    if has_event:
                        tk.Frame(dots, width=5, height=5,
                                 bg=C["accent"]).pack(
                                 side="left", padx=1)
                    if has_imp:
                        tk.Frame(dots, width=5, height=5,
                                 bg=C_IMP["accent"]).pack(
                                 side="left", padx=1)

        for col in range(7):
            self._grid_frame.columnconfigure(col, weight=1)

    # ── Navigazione ───────────────────────────────────────────────────
    def _prev_month(self):
        if self._month == 1:
            self._month, self._year = 12, self._year - 1
        else:
            self._month -= 1
        self._draw_calendar()

    def _next_month(self):
        if self._month == 12:
            self._month, self._year = 1, self._year + 1
        else:
            self._month += 1
        self._draw_calendar()

    def _go_today(self):
        today = date.today()
        self._year, self._month = today.year, today.month
        self._select_day(today)

    def _select_day(self, d: date):
        self._selected = d
        self._draw_calendar()
        self._refresh_events()

    # ── Lista eventi giorno ───────────────────────────────────────────
    def _refresh_events(self):
        for w in self._ev_frame.winfo_children():
            w.destroy()

        d_str = self._selected.isoformat()
        MONTHS_IT_ABB = ["","gen","feb","mar","apr","mag","giu",
                          "lug","ago","set","ott","nov","dic"]
        self._day_lbl.config(
            text=f"{self._selected.day} "
                 f"{MONTHS_IT[self._selected.month]} "
                 f"{self._selected.year}"
                 + ("  (oggi)" if self._selected == date.today()
                    else ""))

        conn = get_conn()
        events  = conn.execute(
            "SELECT * FROM calendar_events WHERE date=? "
            "ORDER BY all_day DESC, start_h", (d_str,)).fetchall()
        impegni = conn.execute(
            "SELECT * FROM impegni WHERE date=? "
            "ORDER BY start_h", (d_str,)).fetchall()
        conn.close()

        if not events and not impegni:
            tk.Label(self._ev_frame,
                     text="Nessun evento.",
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=12)
            return

        if events:
            tk.Label(self._ev_frame, text="EVENTI",
                     font=(FONT_MAIN, 10, "bold"), fg=TEXT_TER,
                     bg=BG_MAIN, anchor="w").pack(
                     fill="x", pady=(0, 8))
            for ev in events:
                self._event_row(ev, kind="event")

        if impegni:
            tk.Label(self._ev_frame, text="IMPEGNI",
                     font=(FONT_MAIN, 10, "bold"), fg=TEXT_TER,
                     bg=BG_MAIN, anchor="w").pack(
                     fill="x", pady=(10, 4))
            for imp in impegni:
                self._event_row(imp, kind="impegno")

    def _event_row(self, item, kind: str):
        if kind == "event":
            accent = C["accent"]
            time_s = ("Tutto il giorno" if item["all_day"]
                      else item.get("start_h", ""))
            if not item["all_day"] and item.get("end_h"):
                time_s += f" – {item['end_h']}"
            del_cmd = lambda iid=item["id"]: self._delete_event(iid)
        else:
            from core.constants import TYPE_COLORS as TC
            TC = {"Studio":"#534AB7","Lavoro":"#0F6E56",
                  "Personale":"#D85A30","Altro":"#BA7517"}
            accent = TC.get(item["tipo"], C_IMP["accent"])
            time_s = item.get("start_h", "")
            if item.get("end_h"):
                time_s += f" – {item['end_h']}"
            del_cmd = lambda iid=item["id"]: self._delete_impegno(iid)

        row = tk.Frame(self._ev_frame, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=6)

        tk.Frame(row, width=4, bg=accent).pack(side="left", fill="y")

        inner = tk.Frame(row, bg=BG_SIDEBAR)
        inner.pack(side="left", fill="both", expand=True,
                   padx=10, pady=8)

        tk.Label(inner, text=item["title"],
                 font=(FONT_MAIN, 11, "bold"), fg=TEXT_PRI,
                 bg=BG_SIDEBAR, anchor="w").pack(fill="x")
        if time_s:
            tk.Label(inner, text=time_s,
                     font=(FONT_MAIN, 10), fg=accent,
                     bg=BG_SIDEBAR, anchor="w").pack(fill="x")
        loc = item.get("location", "")
        if loc:
            tk.Label(inner, text=f"📍 {loc}",
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_SIDEBAR, anchor="w").pack(fill="x")

        tk.Button(row, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=del_cmd).pack(side="right", padx=6)

    # ── Aggiungi evento ───────────────────────────────────────────────
    def _add_event(self):
        title = self._ev_title.get().strip()
        if not title:
            messagebox.showwarning("Campo mancante",
                                   "Inserisci un titolo.", parent=self)
            return
        d_str = self._selected.isoformat()
        conn = get_conn()
        conn.execute(
            "INSERT INTO calendar_events"
            "(title,date,start_h,end_h,all_day,location)"
            " VALUES(?,?,?,?,?,?)",
            (title, d_str,
             self._ev_start.get().strip(),
             self._ev_end.get().strip(),
             1 if self._ev_allday.get() else 0,
             self._ev_loc.get().strip()))
        conn.commit()
        conn.close()
        self._ev_title.set("")
        self._ev_start.set("")
        self._ev_end.set("")
        self._ev_loc.set("")
        self._ev_allday.set(False)
        self._draw_calendar()
        self._refresh_events()

    def _delete_event(self, event_id):
        conn = get_conn()
        conn.execute("DELETE FROM calendar_events WHERE id=?",
                     (event_id,))
        conn.commit()
        conn.close()
        self._draw_calendar()
        self._refresh_events()

    def _delete_impegno(self, imp_id):
        conn = get_conn()
        conn.execute("DELETE FROM impegni WHERE id=?", (imp_id,))
        conn.commit()
        conn.close()
        self._draw_calendar()
        self._refresh_events()
