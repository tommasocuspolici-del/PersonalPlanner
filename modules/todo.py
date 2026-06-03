"""
To-do list — aggiunta, completamento, priorità, eliminazione.
"""
import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["todo"]
PRIORITY_COLORS = {1: "#A0A09C", 2: "#BA7517", 3: "#D85A30"}
PRIORITY_LABELS = {1: "Bassa", 2: "Media", 3: "Alta"}


class TodoView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._filter = "pending"   # pending | done | all
        self._build()
        self._refresh()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="✅  To-do list",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # Input aggiunta rapida
        add_row = tk.Frame(body, bg=BG_MAIN)
        add_row.pack(fill="x", pady=(0, 12))

        self._new_var = tk.StringVar()
        entry = tk.Entry(add_row, textvariable=self._new_var,
                         font=(FONT_MAIN, 12), fg=TEXT_PRI,
                         bg=BG_SIDEBAR, relief="flat",
                         highlightbackground=C["accent"],
                         highlightthickness=1, padx=12)
        entry.pack(side="left", fill="x", expand=True, ipady=8)
        entry.bind("<Return>", lambda e: self._add())
        entry.focus()

        self._prio_var = tk.IntVar(value=2)
        for p in (1, 2, 3):
            tk.Radiobutton(
                add_row, text=PRIORITY_LABELS[p],
                variable=self._prio_var, value=p,
                font=(FONT_MAIN, 10),
                fg=PRIORITY_COLORS[p],
                bg=BG_MAIN, activebackground=BG_MAIN,
                selectcolor=BG_MAIN
            ).pack(side="left", padx=4)

        tk.Button(add_row, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(side="left", padx=(8, 0))

        # Filtri
        filt_row = tk.Frame(body, bg=BG_MAIN)
        filt_row.pack(fill="x", pady=(0, 10))
        for key, label in [("pending","Da fare"),("done","Completati"),("all","Tutti")]:
            tk.Button(filt_row, text=label,
                      font=(FONT_MAIN, 10),
                      bg=C["bg"] if self._filter == key else BG_SIDEBAR,
                      fg=C["accent"] if self._filter == key else TEXT_SEC,
                      relief="flat", cursor="hand2", padx=12, pady=8,
                      command=lambda k=key: self._set_filter(k)
                      ).pack(side="left", pady=8)
        self._filt_row = filt_row

        # Lista scrollabile
        canvas = tk.Canvas(body, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        self._list_frame = tk.Frame(canvas, bg=BG_MAIN)
        win = canvas.create_window((0, 0), window=self._list_frame, anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        self._list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas)

    def _set_filter(self, key):
        self._filter = key
        # Aggiorna colori bottoni filtro
        for btn in self._filt_row.winfo_children():
            label = btn.cget("text")
            k_map = {"Da fare":"pending","Completati":"done","Tutti":"all"}
            active = k_map.get(label) == key
            btn.config(bg=C["bg"] if active else BG_SIDEBAR,
                       fg=C["accent"] if active else TEXT_SEC)
        self._refresh()

    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()
        conn = get_conn()
        if self._filter == "pending":
            rows = conn.execute(
                "SELECT * FROM todos WHERE done=0 ORDER BY priority DESC, created").fetchall()
        elif self._filter == "done":
            rows = conn.execute(
                "SELECT * FROM todos WHERE done=1 ORDER BY created DESC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM todos ORDER BY done ASC, priority DESC, created").fetchall()
        conn.close()

        if not rows:
            tk.Label(self._list_frame,
                     text="Nessun elemento." if self._filter != "pending"
                     else "🎉  Tutto fatto per oggi!",
                     font=(FONT_MAIN, 12), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
            return

        for item in rows:
            self._item_row(item)

    def _item_row(self, item):
        done  = bool(item["done"])
        prio  = item["priority"]
        row   = tk.Frame(self._list_frame, bg=BG_SIDEBAR,
                         highlightbackground=BORDER_LIGHT,
                         highlightthickness=1)
        row.pack(fill="x", pady=8)

        # Indicatore priorità
        tk.Frame(row, width=4, bg=PRIORITY_COLORS[prio]).pack(
            side="left", fill="y")

        # Checkbox
        check_text = "☑" if done else "☐"
        check_fg   = TEXT_TER if done else C["accent"]
        chk = tk.Label(row, text=check_text, font=(FONT_MAIN, 16),
                       fg=check_fg, bg=BG_SIDEBAR,
                       cursor="hand2", padx=10)
        chk.pack(side="left")

        # Titolo
        title_font = (FONT_MAIN, 11) if not done else (FONT_MAIN, 11)
        title_fg   = TEXT_TER if done else TEXT_PRI
        tk.Label(row, text=item["title"],
                 font=title_font, fg=title_fg,
                 bg=BG_SIDEBAR, anchor="w").pack(
                 side="left", fill="x", expand=True, pady=10)

        # Priorità label
        tk.Label(row, text=PRIORITY_LABELS[prio],
                 font=(FONT_MAIN, 10),
                 fg=PRIORITY_COLORS[prio],
                 bg=BG_SIDEBAR, padx=6).pack(side="right")

        # Tasto elimina
        tk.Button(row, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]: self._delete(iid)
                  ).pack(side="right", padx=6)

        def toggle(e=None, iid=item["id"], d=done):
            conn = get_conn()
            conn.execute("UPDATE todos SET done=? WHERE id=?",
                         (0 if d else 1, iid))
            conn.commit()
            conn.close()
            self._refresh()

        chk.bind("<Button-1>", toggle)

    def _add(self):
        title = self._new_var.get().strip()
        if not title:
            return
        conn = get_conn()
        conn.execute(
            "INSERT INTO todos(title, priority) VALUES(?,?)",
            (title, self._prio_var.get()))
        conn.commit()
        conn.close()
        self._new_var.set("")
        self._refresh()

    def _delete(self, item_id):
        conn = get_conn()
        conn.execute("DELETE FROM todos WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh()
