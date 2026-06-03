"""
Watchlist — film e serie, stato, valutazione a stelle.
"""
import tkinter as tk
from tkinter import messagebox
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["watchlist"]
KINDS   = ["Film", "Serie TV", "Documentario", "Anime", "Altro"]
STATUSES = {
    "da_vedere":  ("Da vedere",  "#185FA5"),
    "in_corso":   ("In corso",   "#BA7517"),
    "completato": ("Completato", "#0F6E56"),
}
NEXT_STATUS = {
    "da_vedere": "in_corso",
    "in_corso":  "completato",
    "completato":"da_vedere",
}


def _stars(rating) -> str:
    if rating is None: return "—"
    return "★" * int(rating) + "☆" * (5 - int(rating))


class WatchlistView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._filter = "all"
        self._build()
        self._refresh()

    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="🎬  Watchlist",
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

        fp = tk.Frame(form, bg=BG_SIDEBAR)
        fp.pack(fill="x", padx=14, pady=12)

        # Titolo
        c1 = tk.Frame(fp, bg=BG_SIDEBAR)
        c1.pack(side="left", fill="x", expand=True)
        tk.Label(c1, text="Titolo *", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._title_var = tk.StringVar()
        tk.Entry(c1, textvariable=self._title_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12
                 ).pack(fill="x", ipady=8)

        # Tipo
        c2 = tk.Frame(fp, bg=BG_SIDEBAR)
        c2.pack(side="left", padx=(12, 0))
        tk.Label(c2, text="Tipo", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._kind_var = tk.StringVar(value=KINDS[0])
        om = tk.OptionMenu(c2, self._kind_var, *KINDS)
        om.config(font=(FONT_MAIN, 10), bg="#F8F8F6",
                  fg=TEXT_PRI, relief="flat",
                  highlightthickness=0, width=12)
        om.pack(anchor="w")

        # Valutazione
        c3 = tk.Frame(fp, bg=BG_SIDEBAR)
        c3.pack(side="left", padx=(12, 0))
        tk.Label(c3, text="Voto (1-5 ★)",
                 font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._rating_var = tk.StringVar()
        tk.Entry(c3, textvariable=self._rating_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=5, padx=12
                 ).pack(anchor="w", ipady=8)

        tk.Button(fp, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(side="right", anchor="s")

        # ── Filtri stato ──────────────────────────────────────────────
        filt_row = tk.Frame(body, bg=BG_MAIN)
        filt_row.pack(fill="x", pady=(0, 10))
        self._filt_btns = {}
        for key, (label, color) in [
            ("all",        ("Tutti",       TEXT_SEC)),
            ("da_vedere",  ("Da vedere",   "#185FA5")),
            ("in_corso",   ("In corso",    "#BA7517")),
            ("completato", ("Completato",  "#0F6E56")),
        ]:
            btn = tk.Button(
                filt_row, text=label,
                font=(FONT_MAIN, 10),
                bg=C["bg"] if self._filter == key else BG_SIDEBAR,
                fg=color, relief="flat", cursor="hand2",
                padx=12, pady=8,
                command=lambda k=key: self._set_filter(k))
            btn.pack(side="left", pady=8)
            self._filt_btns[key] = btn

        # ── Griglia / lista ───────────────────────────────────────────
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

    def _set_filter(self, key):
        self._filter = key
        for k, btn in self._filt_btns.items():
            btn.config(bg=C["bg"] if k == key else BG_SIDEBAR)
        self._refresh()

    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()

        conn = get_conn()
        if self._filter == "all":
            rows = conn.execute(
                "SELECT * FROM watchlist "
                "ORDER BY status, title").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM watchlist WHERE status=? "
                "ORDER BY title",
                (self._filter,)).fetchall()
        conn.close()

        if not rows:
            tk.Label(self._list_frame,
                     text="Nessun titolo. Aggiungine uno!",
                     font=(FONT_MAIN, 11), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
            return

        # Raggruppa per stato se "Tutti"
        current_status = None
        for item in rows:
            if self._filter == "all" and item["status"] != current_status:
                current_status = item["status"]
                s_label, s_color = STATUSES.get(
                    current_status, (current_status, TEXT_TER))
                tk.Label(self._list_frame,
                         text=s_label.upper(),
                         font=(FONT_MAIN, 10, "bold"),
                         fg=s_color, bg=BG_MAIN,
                         anchor="w").pack(
                         fill="x", pady=(12 if current_status != rows[0]["status"]
                                         else 0, 4))
                tk.Frame(self._list_frame, height=1,
                         bg=BORDER_LIGHT).pack(fill="x")
            self._item_row(item)

    def _item_row(self, item):
        status_label, status_color = STATUSES.get(
            item["status"], (item["status"], TEXT_TER))
        ns = NEXT_STATUS.get(item["status"], "da_vedere")
        ns_label, _ = STATUSES.get(ns, (ns, TEXT_TER))

        row = tk.Frame(self._list_frame, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        tk.Frame(row, width=5, bg=status_color).pack(
            side="left", fill="y")

        inner = tk.Frame(row, bg=BG_SIDEBAR)
        inner.pack(side="left", fill="both", expand=True,
                   padx=12, pady=10)

        top = tk.Frame(inner, bg=BG_SIDEBAR)
        top.pack(fill="x")
        tk.Label(top, text=item["title"],
                 font=(FONT_MAIN, 12, "bold"),
                 fg=TEXT_PRI, bg=BG_SIDEBAR,
                 anchor="w").pack(side="left")

        # Stelle
        stars = _stars(item["rating"])
        tk.Label(top, text=stars,
                 font=(FONT_MAIN, 11),
                 fg="#BA7517", bg=BG_SIDEBAR).pack(side="right")

        meta = tk.Frame(inner, bg=BG_SIDEBAR)
        meta.pack(fill="x", pady=(8, 0))
        tk.Label(meta,
                 text=f"{item['kind']}  ·  {status_label}",
                 font=(FONT_MAIN, 10),
                 fg=status_color, bg=BG_SIDEBAR,
                 anchor="w").pack(side="left")

        acts = tk.Frame(row, bg=BG_SIDEBAR)
        acts.pack(side="right", padx=12)

        tk.Button(acts, text=f"→ {ns_label}",
                  font=(FONT_MAIN, 10),
                  bg=C["bg"], fg=C["accent"],
                  relief="flat", cursor="hand2",
                  padx=12, pady=8,
                  command=lambda iid=item["id"], s=ns:
                  self._set_status(iid, s)).pack(side="left")

        tk.Button(acts, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="left", padx=(4, 0))

    def _add(self):
        title = self._title_var.get().strip()
        if not title:
            messagebox.showwarning("Campo mancante",
                                   "Inserisci un titolo.", parent=self)
            return
        rating = None
        rv = self._rating_var.get().strip()
        if rv:
            try:
                rating = int(rv)
                assert 1 <= rating <= 5
            except Exception:
                messagebox.showwarning("Voto non valido",
                                       "Inserisci un numero da 1 a 5.",
                                       parent=self)
                return
        conn = get_conn()
        conn.execute(
            "INSERT INTO watchlist(title, kind, rating) VALUES(?,?,?)",
            (title, self._kind_var.get(), rating))
        conn.commit()
        conn.close()
        self._title_var.set("")
        self._rating_var.set("")
        self._refresh()

    def _set_status(self, iid, status):
        conn = get_conn()
        conn.execute("UPDATE watchlist SET status=? WHERE id=?",
                     (status, iid))
        conn.commit()
        conn.close()
        self._refresh()

    def _delete(self, iid):
        conn = get_conn()
        conn.execute("DELETE FROM watchlist WHERE id=?", (iid,))
        conn.commit()
        conn.close()
        self._refresh()
