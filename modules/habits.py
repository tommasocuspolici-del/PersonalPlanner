"""
Tracker abitudini — check giornaliero, streak, storico settimanale.
"""
import tkinter as tk
from tkinter import simpledialog, messagebox, colorchooser
from datetime import datetime, date, timedelta
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["habits"]

ICONS = ["⭐","💪","📚","🏃","💧","🧘","🍎","😴","✍️","🎯",
         "🎵","💊","🌿","🚴","🧹","💻","🗣️","❤️","🌅","🔁"]


def _streak(habit_id: int) -> int:
    """Calcola streak corrente (giorni consecutivi fino a oggi)."""
    conn  = get_conn()
    logs  = set(r[0] for r in conn.execute(
        "SELECT date FROM habit_logs WHERE habit_id=?",
        (habit_id,)).fetchall())
    conn.close()
    streak = 0
    d = date.today()
    while d.isoformat() in logs:
        streak += 1
        d -= timedelta(days=1)
    return streak


def _week_dates() -> list:
    """Restituisce le date degli ultimi 7 giorni (oggi incluso)."""
    today = date.today()
    return [(today - timedelta(days=i)).isoformat()
            for i in range(6, -1, -1)]


class HabitsView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._today = date.today().isoformat()
        self._build()
        self._refresh()

    # ── Layout ────────────────────────────────────────────────────────
    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="🔁  Tracker abitudini",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")
        tk.Button(hdr, text="+ Nuova abitudine",
                  font=(FONT_MAIN, 10), bg="white",
                  fg=C["accent"], relief="flat",
                  cursor="hand2", padx=10, pady=8,
                  command=self._add_dialog).pack(
                  side="right", padx=16, pady=10)

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # Intestazione giorni (ultime 7 colonne)
        week = _week_dates()
        DAYS_ABB = ["Lun","Mar","Mer","Gio","Ven","Sab","Dom"]

        thead = tk.Frame(body, bg=BG_MAIN)
        thead.pack(fill="x", pady=(0, 10))

        # Colonna nome (flex)
        tk.Label(thead, text="Abitudine",
                 font=(FONT_MAIN, 10, "bold"), fg=TEXT_TER,
                 bg=BG_MAIN, anchor="w").pack(
                 side="left", fill="x", expand=True)

        for d_str in week:
            d = datetime.strptime(d_str, "%Y-%m-%d").date()
            is_today = (d_str == self._today)
            day_name = DAYS_ABB[d.weekday()]
            col = tk.Frame(thead, bg=BG_MAIN, width=44)
            col.pack(side="left")
            col.pack_propagate(False)
            tk.Label(col,
                     text=day_name,
                     font=(FONT_MAIN, 8,
                           "bold" if is_today else "normal"),
                     fg=C["accent"] if is_today else TEXT_TER,
                     bg=BG_MAIN).pack()
            tk.Label(col,
                     text=str(d.day),
                     font=(FONT_MAIN, 9,
                           "bold" if is_today else "normal"),
                     fg=C["accent"] if is_today else TEXT_TER,
                     bg=BG_MAIN).pack()

        # Colonna streak
        tk.Label(thead, text="Streak",
                 font=(FONT_MAIN, 10, "bold"), fg=TEXT_TER,
                 bg=BG_MAIN, width=7).pack(side="left")

        tk.Frame(body, height=1, bg=BORDER_LIGHT).pack(fill="x")

        # Lista scrollabile
        canvas = tk.Canvas(body, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True, pady=(8, 0))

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

    # ── Dati ─────────────────────────────────────────────────────────
    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()

        conn = get_conn()
        habits = conn.execute(
            "SELECT * FROM habits WHERE active=1 ORDER BY id"
        ).fetchall()
        # Carica tutti i log per questa settimana in un solo query
        week = _week_dates()
        logs_raw = conn.execute(
            "SELECT habit_id, date FROM habit_logs "
            "WHERE date >= ? AND date <= ?",
            (week[0], week[-1])).fetchall()
        conn.close()

        # Struttura: {habit_id: set(date_str)}
        logs: dict = {}
        for hid, d in logs_raw:
            logs.setdefault(hid, set()).add(d)

        if not habits:
            tk.Label(self._list_frame,
                     text="Nessuna abitudine. Aggiungine una! →",
                     font=(FONT_MAIN, 11), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
            return

        for habit in habits:
            self._habit_row(habit, week, logs.get(habit["id"], set()))

    def _habit_row(self, habit, week: list, done_dates: set):
        streak = _streak(habit["id"])
        color  = habit["color"] or C["accent"]

        row = tk.Frame(self._list_frame, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        # Barra colore sinistra
        tk.Frame(row, width=4, bg=color).pack(side="left", fill="y")

        # Nome + icona
        name_col = tk.Frame(row, bg=BG_SIDEBAR)
        name_col.pack(side="left", fill="x", expand=True,
                      padx=(10, 6), pady=10)
        tk.Label(name_col,
                 text=f"{habit['icon']}  {habit['name']}",
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg=BG_SIDEBAR, anchor="w").pack(fill="x")

        # 7 caselle giorni
        for d_str in week:
            is_today  = (d_str == self._today)
            is_done   = (d_str in done_dates)
            is_future = (d_str > self._today)

            cell = tk.Frame(row, bg=BG_SIDEBAR, width=44)
            cell.pack(side="left")
            cell.pack_propagate(False)

            if is_future:
                # Giorni futuri — non cliccabili
                tk.Label(cell, text="·",
                         font=(FONT_MAIN, 14), fg=BORDER_LIGHT,
                         bg=BG_SIDEBAR).pack(pady=8)
            else:
                check_text = "●" if is_done else "○"
                check_fg   = color if is_done else BORDER_LIGHT
                btn = tk.Label(cell, text=check_text,
                               font=(FONT_MAIN, 18),
                               fg=check_fg, bg=BG_SIDEBAR,
                               cursor="hand2")
                btn.pack(pady=6)
                btn.bind("<Button-1>",
                         lambda e, hid=habit["id"],
                         ds=d_str, done=is_done:
                         self._toggle(hid, ds, done))

        # Streak
        streak_col = tk.Frame(row, bg=BG_SIDEBAR, width=56)
        streak_col.pack(side="left")
        streak_col.pack_propagate(False)
        flame = "🔥" if streak >= 3 else ("✨" if streak >= 1 else "")
        tk.Label(streak_col,
                 text=f"{flame}{streak}d" if streak > 0 else "—",
                 font=(FONT_MAIN, 10, "bold"),
                 fg=color if streak > 0 else TEXT_TER,
                 bg=BG_SIDEBAR).pack(pady=10)

        # Elimina
        tk.Button(row, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=lambda hid=habit["id"]:
                  self._delete(hid)).pack(
                  side="right", padx=12)

    # ── Toggle log ────────────────────────────────────────────────────
    def _toggle(self, habit_id: int, date_str: str, currently_done: bool):
        conn = get_conn()
        if currently_done:
            conn.execute(
                "DELETE FROM habit_logs WHERE habit_id=? AND date=?",
                (habit_id, date_str))
        else:
            conn.execute(
                "INSERT OR IGNORE INTO habit_logs(habit_id, date)"
                " VALUES(?,?)",
                (habit_id, date_str))
        conn.commit()
        conn.close()
        self._refresh()

    # ── Aggiungi abitudine ────────────────────────────────────────────
    def _add_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("Nuova abitudine")
        dlg.configure(bg=BG_MAIN)
        dlg.geometry("400x320")
        dlg.grab_set()

        pad = tk.Frame(dlg, bg=BG_MAIN)
        pad.pack(fill="both", expand=True, padx=24, pady=16)

        tk.Label(pad, text="Nome *", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_MAIN).pack(anchor="w")
        name_var = tk.StringVar()
        tk.Entry(pad, textvariable=name_var,
                 font=(FONT_MAIN, 12), fg=TEXT_PRI,
                 bg=BG_SIDEBAR, relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).pack(
                 fill="x", ipady=8, pady=(2, 12))

        tk.Label(pad, text="Icona", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_MAIN).pack(anchor="w")
        icon_var = tk.StringVar(value=ICONS[0])
        icon_frame = tk.Frame(pad, bg=BG_MAIN)
        icon_frame.pack(fill="x", pady=(2, 12))
        selected_icon_lbl = tk.Label(
            icon_frame, text=ICONS[0],
            font=(FONT_MAIN, 20), bg=BG_MAIN)
        selected_icon_lbl.pack(side="left", padx=(0, 8))

        icon_scroll = tk.Frame(icon_frame, bg=BG_MAIN)
        icon_scroll.pack(side="left", fill="x", expand=True)
        for i, ic in enumerate(ICONS):
            tk.Button(icon_scroll, text=ic,
                      font=(FONT_MAIN, 14),
                      bg=BG_MAIN, relief="flat",
                      cursor="hand2",
                      command=lambda x=ic: (
                          icon_var.set(x),
                          selected_icon_lbl.config(text=x)
                      )).grid(row=i//10, column=i%10, padx=1)

        tk.Label(pad, text="Colore", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_MAIN).pack(anchor="w")
        color_var = tk.StringVar(value=C["accent"])
        color_row = tk.Frame(pad, bg=BG_MAIN)
        color_row.pack(anchor="w", pady=(2, 12))
        color_preview = tk.Frame(color_row, bg=C["accent"],
                                 width=32, height=24)
        color_preview.pack(side="left")

        def pick_color():
            result = colorchooser.askcolor(
                color=color_var.get(), parent=dlg,
                title="Scegli colore abitudine")
            if result and result[1]:
                color_var.set(result[1])
                color_preview.config(bg=result[1])

        tk.Button(color_row, text="Scegli colore",
                  font=(FONT_MAIN, 10),
                  bg=BG_SIDEBAR, fg=TEXT_SEC,
                  relief="flat", cursor="hand2",
                  padx=12, pady=8,
                  command=pick_color).pack(side="left", padx=12)

        def _save():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Campo mancante",
                                       "Inserisci un nome.",
                                       parent=dlg)
                return
            conn = get_conn()
            conn.execute(
                "INSERT INTO habits(name, icon, color) VALUES(?,?,?)",
                (name, icon_var.get(), color_var.get()))
            conn.commit()
            conn.close()
            dlg.destroy()
            self._refresh()

        tk.Button(pad, text="Salva",
                  font=(FONT_MAIN, 11, "bold"),
                  bg=C["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=20, pady=8,
                  command=_save).pack(pady=(8, 0))

    def _delete(self, habit_id: int):
        if not messagebox.askyesno(
                "Elimina abitudine",
                "Eliminare questa abitudine e tutto lo storico?",
                parent=self):
            return
        conn = get_conn()
        conn.execute("DELETE FROM habits WHERE id=?", (habit_id,))
        conn.commit()
        conn.close()
        self._refresh()
