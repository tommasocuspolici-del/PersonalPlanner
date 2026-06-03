"""
Segnalibri — salva URL con titolo e tag, apertura nel browser.
"""
import tkinter as tk
from tkinter import messagebox
import webbrowser
from datetime import datetime
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["bookmarks"]


class BookmarksView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._search_var = tk.StringVar()
        self._build()
        self._refresh()

    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="🔗  Segnalibri",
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

        # URL
        c2 = tk.Frame(fp, bg=BG_SIDEBAR)
        c2.pack(side="left", padx=(12, 0), fill="x", expand=True)
        tk.Label(c2, text="URL *", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._url_var = tk.StringVar()
        tk.Entry(c2, textvariable=self._url_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12
                 ).pack(fill="x", ipady=8)

        # Tag
        c3 = tk.Frame(fp, bg=BG_SIDEBAR)
        c3.pack(side="left", padx=(12, 0))
        tk.Label(c3, text="Tag (separati da virgola)",
                 font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        self._tags_var = tk.StringVar()
        tk.Entry(c3, textvariable=self._tags_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=18, padx=12
                 ).pack(anchor="w", ipady=8)

        tk.Button(fp, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(side="right", anchor="s")

        # ── Barra ricerca ─────────────────────────────────────────────
        search_row = tk.Frame(body, bg=BG_MAIN)
        search_row.pack(fill="x", pady=(0, 10))
        tk.Label(search_row, text="🔍",
                 font=(FONT_MAIN, 12),
                 bg=BG_MAIN, fg=TEXT_TER).pack(side="left")
        search_entry = tk.Entry(
            search_row, textvariable=self._search_var,
            font=(FONT_MAIN, 11), fg=TEXT_PRI,
            bg=BG_SIDEBAR, relief="flat",
            highlightbackground=BORDER_LIGHT,
            highlightthickness=1, padx=10)
        search_entry.pack(side="left", fill="x",
                          expand=True, padx=(6, 0), ipady=8)
        search_entry.bind("<KeyRelease>",
                          lambda e: self._refresh())

        # ── Lista ─────────────────────────────────────────────────────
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

    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()
        q = self._search_var.get().strip().lower()

        conn = get_conn()
        rows = conn.execute(
            "SELECT * FROM bookmarks ORDER BY created DESC"
        ).fetchall()
        conn.close()

        if q:
            rows = [r for r in rows if
                    q in r["title"].lower() or
                    q in r["url"].lower() or
                    q in (r["tags"] or "").lower()]

        if not rows:
            tk.Label(self._list_frame,
                     text="Nessun segnalibro trovato.",
                     font=(FONT_MAIN, 11), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
            return

        for item in rows:
            self._item_row(item)

    def _item_row(self, item):
        row = tk.Frame(self._list_frame, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        tk.Frame(row, width=4, bg=C["accent"]).pack(
            side="left", fill="y")

        inner = tk.Frame(row, bg=BG_SIDEBAR)
        inner.pack(side="left", fill="both", expand=True,
                   padx=12, pady=10)

        # Titolo cliccabile
        title_btn = tk.Label(
            inner, text=item["title"],
            font=(FONT_MAIN, 12, "bold"),
            fg=C["accent"], bg=BG_SIDEBAR,
            anchor="w", cursor="hand2")
        title_btn.pack(fill="x")
        title_btn.bind("<Button-1>",
                       lambda e, u=item["url"]:
                       webbrowser.open(u))

        # URL (troncato)
        url_display = (item["url"][:60] + "…"
                       if len(item["url"]) > 60
                       else item["url"])
        tk.Label(inner, text=url_display,
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR, anchor="w").pack(fill="x")

        # Tag
        if item["tags"]:
            tag_row = tk.Frame(inner, bg=BG_SIDEBAR)
            tag_row.pack(fill="x", pady=(8, 0))
            for tag in item["tags"].split(","):
                tag = tag.strip()
                if tag:
                    tk.Label(tag_row, text=f"# {tag}",
                             font=(FONT_MAIN, 10),
                             bg=C["bg"], fg=C["text"],
                             padx=6, pady=1).pack(
                             side="left", padx=(0, 4))

        acts = tk.Frame(row, bg=BG_SIDEBAR)
        acts.pack(side="right", padx=12)

        tk.Button(acts, text="🌐 Apri",
                  font=(FONT_MAIN, 10),
                  bg=C["bg"], fg=C["accent"],
                  relief="flat", cursor="hand2",
                  padx=12, pady=8,
                  command=lambda u=item["url"]:
                  webbrowser.open(u)).pack(side="left")

        tk.Button(acts, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="left", padx=(4, 0))

    def _add(self):
        title = self._title_var.get().strip()
        url   = self._url_var.get().strip()
        if not title or not url:
            messagebox.showwarning("Campi mancanti",
                                   "Titolo e URL sono obbligatori.",
                                   parent=self)
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        conn = get_conn()
        conn.execute(
            "INSERT INTO bookmarks(title, url, tags) VALUES(?,?,?)",
            (title, url, self._tags_var.get().strip()))
        conn.commit()
        conn.close()
        self._title_var.set("")
        self._url_var.set("")
        self._tags_var.set("")
        self._refresh()

    def _delete(self, iid):
        conn = get_conn()
        conn.execute("DELETE FROM bookmarks WHERE id=?", (iid,))
        conn.commit()
        conn.close()
        self._refresh()
