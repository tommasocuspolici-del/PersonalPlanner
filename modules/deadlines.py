"""
Scadenze — lista con data, categoria, stato e notifiche Windows.
"""
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date
import threading

from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["deadlines"]
CATEGORIES = ["Università","Lavoro","Amministrativo","Salute","Casa","Altro"]


def _days_left(due_str: str) -> int:
    try:
        due = datetime.strptime(due_str, "%Y-%m-%d").date()
        return (due - date.today()).days
    except Exception:
        return 9999


def _due_label(days: int) -> tuple:
    if days < 0:
        return f"Scaduta {abs(days)}g fa", "#D85A30"
    elif days == 0:
        return "Scade OGGI", "#D85A30"
    elif days == 1:
        return "Domani", "#BA7517"
    elif days <= 7:
        return f"Tra {days} giorni", "#BA7517"
    else:
        return f"Tra {days} giorni", TEXT_TER


def _try_notify(title: str, message: str):
    """Notifica Windows — silenzioso se non disponibile."""
    try:
        from winotify import Notification, audio
        toast = Notification(
            app_id="PersonalPlanner",
            title=title,
            msg=message,
            duration="short")
        toast.set_audio(audio.Default, loop=False)
        toast.show()
    except Exception:
        pass


class DeadlinesView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._show_done = False
        self._build()
        self._refresh()
        # Controlla notifiche in background
        threading.Thread(target=self._check_notifications,
                         daemon=True).start()

    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="⏰  Scadenze",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # Form aggiunta
        form = tk.Frame(body, bg=BG_SIDEBAR,
                        highlightbackground=BORDER_LIGHT,
                        highlightthickness=1)
        form.pack(fill="x", pady=(0, 14))

        row1 = tk.Frame(form, bg=BG_SIDEBAR)
        row1.pack(fill="x", padx=14, pady=(12, 6))

        self._title_var = tk.StringVar()
        tk.Label(row1, text="Titolo", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        tk.Entry(row1, textvariable=self._title_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1,
                 padx=12).pack(fill="x", ipady=8)

        row2 = tk.Frame(form, bg=BG_SIDEBAR)
        row2.pack(fill="x", padx=14, pady=(0, 12))

        # Data
        date_col = tk.Frame(row2, bg=BG_SIDEBAR)
        date_col.pack(side="left", fill="x", expand=True)
        tk.Label(date_col, text="Data (AAAA-MM-GG)",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).pack(anchor="w")
        self._date_var = tk.StringVar(
            value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(date_col, textvariable=self._date_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=14,
                 padx=12).pack(anchor="w", ipady=8)

        # Categoria
        cat_col = tk.Frame(row2, bg=BG_SIDEBAR)
        cat_col.pack(side="left", padx=(16, 0))
        tk.Label(cat_col, text="Categoria",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).pack(anchor="w")
        self._cat_var = tk.StringVar(value=CATEGORIES[0])
        om = tk.OptionMenu(cat_col, self._cat_var, *CATEGORIES)
        om.config(font=(FONT_MAIN, 10), bg="#F8F8F6",
                  fg=TEXT_PRI, relief="flat",
                  highlightthickness=0)
        om.pack(anchor="w")

        tk.Button(row2, text="+ Aggiungi scadenza",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(side="right",
                                          padx=(16, 0))

        # Scrollable list
        canvas = tk.Canvas(body, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        self._list_frame = tk.Frame(canvas, bg=BG_MAIN)
        win = canvas.create_window((0, 0), window=self._list_frame,
                                   anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        self._list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas)

    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()

        conn = get_conn()
        pending = conn.execute(
            "SELECT * FROM deadlines WHERE done=0 "
            "ORDER BY due_date").fetchall()
        done_items = conn.execute(
            "SELECT * FROM deadlines WHERE done=1 "
            "ORDER BY due_date DESC LIMIT 20").fetchall()
        conn.close()

        if not pending:
            tk.Label(self._list_frame,
                     text="🎉  Nessuna scadenza in arrivo!",
                     font=(FONT_MAIN, 12), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
        else:
            for item in pending:
                self._item_row(item, done=False)

        if done_items:
            tk.Button(self._list_frame,
                      text=("▾ Nascondi completate"
                            if self._show_done
                            else f"▸ Completate ({len(done_items)})"),
                      font=(FONT_MAIN, 10), fg=TEXT_TER,
                      bg=BG_MAIN, relief="flat", cursor="hand2",
                      command=self._toggle_done
                      ).pack(anchor="w", pady=(16, 4))
            tk.Frame(self._list_frame, height=1,
                     bg=BORDER_LIGHT).pack(fill="x")
            if self._show_done:
                for item in done_items:
                    self._item_row(item, done=True)

    def _item_row(self, item, done: bool):
        days = _days_left(item["due_date"])
        due_text, due_color = _due_label(days)

        row = tk.Frame(self._list_frame,
                       bg="#F4F3EE" if done else BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        # Barra urgenza
        bar_color = due_color if not done else "#C0BFB8"
        tk.Frame(row, width=5, bg=bar_color).pack(side="left", fill="y")

        inner = tk.Frame(row, bg=row.cget("bg"))
        inner.pack(side="left", fill="both", expand=True,
                   padx=12, pady=10)

        top = tk.Frame(inner, bg=inner.cget("bg"))
        top.pack(fill="x")

        tk.Label(top, text=item["title"],
                 font=(FONT_MAIN, 12,
                       "bold" if not done else "normal"),
                 fg=TEXT_TER if done else TEXT_PRI,
                 bg=top.cget("bg"), anchor="w").pack(side="left")

        tk.Label(top, text=due_text,
                 font=(FONT_MAIN, 10, "bold"),
                 fg=TEXT_TER if done else due_color,
                 bg=top.cget("bg")).pack(side="right")

        bot = tk.Frame(inner, bg=inner.cget("bg"))
        bot.pack(fill="x", pady=(8, 0))

        tk.Label(bot,
                 text=f"{item['category']}  ·  {item['due_date']}",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=bot.cget("bg")).pack(side="left")

        # Azioni
        acts = tk.Frame(row, bg=row.cget("bg"))
        acts.pack(side="right", padx=12)

        if not done:
            tk.Button(acts, text="✓ Fatto",
                      font=(FONT_MAIN, 10),
                      bg=C["bg"], fg=C["accent"],
                      relief="flat", cursor="hand2", padx=12, pady=8,
                      command=lambda iid=item["id"]:
                      self._mark_done(iid)).pack(side="left")
        else:
            tk.Button(acts, text="↩ Riapri",
                      font=(FONT_MAIN, 10), fg=TEXT_TER,
                      bg="#F4F3EE", relief="flat", cursor="hand2",
                      command=lambda iid=item["id"]:
                      self._reopen(iid)).pack(side="left")

        tk.Button(acts, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=row.cget("bg"), relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="left", padx=(4, 0))

    def _add(self):
        title = self._title_var.get().strip()
        date_str = self._date_var.get().strip()
        if not title:
            messagebox.showwarning("Campo mancante",
                                   "Inserisci un titolo.", parent=self)
            return
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Data non valida",
                                   "Usa il formato AAAA-MM-GG.",
                                   parent=self)
            return
        conn = get_conn()
        conn.execute(
            "INSERT INTO deadlines(title, due_date, category) VALUES(?,?,?)",
            (title, date_str, self._cat_var.get()))
        conn.commit()
        conn.close()
        self._title_var.set("")
        self._refresh()

    def _mark_done(self, item_id):
        conn = get_conn()
        conn.execute("UPDATE deadlines SET done=1 WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh()

    def _reopen(self, item_id):
        conn = get_conn()
        conn.execute("UPDATE deadlines SET done=0 WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh()

    def _delete(self, item_id):
        conn = get_conn()
        conn.execute("DELETE FROM deadlines WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh()

    def _toggle_done(self):
        self._show_done = not self._show_done
        self._refresh()

    def _check_notifications(self):
        """Notifica scadenze entro 1 giorno."""
        try:
            conn = get_conn()
            rows = conn.execute(
                "SELECT title, due_date FROM deadlines "
                "WHERE done=0").fetchall()
            conn.close()
            for r in rows:
                days = _days_left(r["due_date"])
                if days == 0:
                    _try_notify("⏰ PersonalPlanner",
                                f"Scade OGGI: {r['title']}")
                elif days == 1:
                    _try_notify("⏰ PersonalPlanner",
                                f"Scade domani: {r['title']}")
        except Exception:
            pass
