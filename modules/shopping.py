"""
Lista della spesa — raccolta di liste con spunta/nascondi acquistati.
"""
import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime

from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["shopping"]
CATEGORIES = ["Alimentari","Cura personale","Casa","Farmacia",
               "Elettronica","Abbigliamento","Altro"]


class ShoppingView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._active_list_id   = None
        self._show_done        = False          # sezione "acquistati" visibile?
        self._build()
        self._load_lists()

    # ─────────────────────────── LAYOUT ──────────────────────────────
    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="🛒  Lista della spesa",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")
        tk.Button(hdr, text="+ Nuova lista",
                  font=(FONT_MAIN, 10), bg="white",
                  fg=C["accent"], relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._new_list).pack(side="right", padx=16, pady=10)

        # Corpo: pannello sinistro (liste) + pannello destro (articoli)
        pane = tk.Frame(self, bg=BG_MAIN)
        pane.pack(fill="both", expand=True)

        # ── Pannello liste (sx) ───────────────────────────────────────
        left = tk.Frame(pane, bg=BG_SIDEBAR, width=220,
                        highlightbackground=BORDER_LIGHT,
                        highlightthickness=1)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        tk.Label(left, text="Le mie liste",
                 font=(FONT_MAIN, 10, "bold"),
                 fg=TEXT_SEC, bg=BG_SIDEBAR,
                 padx=14, pady=10).pack(anchor="w")
        tk.Frame(left, height=1, bg=BORDER_LIGHT).pack(fill="x")

        self._lists_frame = tk.Frame(left, bg=BG_SIDEBAR)
        self._lists_frame.pack(fill="both", expand=True, pady=8)

        # ── Pannello articoli (dx) ────────────────────────────────────
        right = tk.Frame(pane, bg=BG_MAIN)
        right.pack(side="left", fill="both", expand=True)

        self._right = right
        self._build_right_empty()

    def _build_right_empty(self):
        for w in self._right.winfo_children():
            w.destroy()
        inner = tk.Frame(self._right, bg=BG_MAIN)
        inner.place(relx=.5, rely=.5, anchor="center")
        tk.Label(inner, text="🛒", font=(FONT_MAIN, 40), bg=BG_MAIN).pack()
        tk.Label(inner, text="Seleziona o crea una lista",
                 font=(FONT_MAIN, 13), fg=TEXT_SEC, bg=BG_MAIN).pack(pady=8)

    def _build_right_list(self, list_id, list_name):
        for w in self._right.winfo_children():
            w.destroy()

        top = tk.Frame(self._right, bg=BG_MAIN)
        top.pack(fill="x", padx=20, pady=(14, 6))

        tk.Label(top, text=list_name,
                 font=(FONT_MAIN, 15, "bold"),
                 fg=TEXT_PRI, bg=BG_MAIN).pack(side="left")

        tk.Button(top, text="🗑 Elimina lista",
                  font=(FONT_MAIN, 10), fg="#D85A30",
                  bg=BG_MAIN, relief="flat", cursor="hand2",
                  command=lambda: self._delete_list(list_id)).pack(
                  side="right")
        tk.Button(top, text="✏️ Rinomina",
                  font=(FONT_MAIN, 10), fg=C["accent"],
                  bg=BG_MAIN, relief="flat", cursor="hand2",
                  command=lambda: self._rename_list(list_id)).pack(
                  side="right", padx=10)

        # Input nuovo articolo
        add_row = tk.Frame(self._right, bg=BG_MAIN)
        add_row.pack(fill="x", padx=20, pady=(0, 10))

        self._new_item_var = tk.StringVar()
        entry = tk.Entry(add_row, textvariable=self._new_item_var,
                         font=(FONT_MAIN, 11), fg=TEXT_PRI,
                         bg=BG_SIDEBAR, relief="flat",
                         highlightbackground=C["accent"],
                         highlightthickness=1, padx=10)
        entry.pack(side="left", fill="x", expand=True, ipady=8)
        entry.bind("<Return>",
                   lambda e: self._add_item(list_id))

        tk.Button(add_row, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=12, pady=6,
                  command=lambda: self._add_item(list_id)).pack(
                  side="left", padx=(8, 0))

        # Scrollable area articoli
        canvas = tk.Canvas(self._right, bg=BG_MAIN,
                           highlightthickness=0)
        sc = tk.Scrollbar(self._right, orient="vertical",
                          command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True, padx=20)

        self._items_frame = tk.Frame(canvas, bg=BG_MAIN)
        win = canvas.create_window((0, 0), window=self._items_frame,
                                   anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        self._items_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas)

        self._canvas        = canvas
        self._active_list_id = list_id
        self._refresh_items(list_id)

    # ─────────────────────────── LISTE ───────────────────────────────
    def _load_lists(self):
        for w in self._lists_frame.winfo_children():
            w.destroy()
        conn = get_conn()
        rows = conn.execute(
            "SELECT id, name FROM shopping_lists ORDER BY created").fetchall()
        conn.close()
        for r in rows:
            self._make_list_btn(r["id"], r["name"])

    def _make_list_btn(self, list_id, name):
        is_active = list_id == self._active_list_id
        bg = C["bg"] if is_active else BG_SIDEBAR
        fg = C["accent"] if is_active else TEXT_PRI

        btn = tk.Frame(self._lists_frame, bg=bg, cursor="hand2")
        btn.pack(fill="x", padx=12, pady=6)
        if is_active:
            tk.Frame(btn, width=3, bg=C["accent"]).pack(side="left", fill="y")

        tk.Label(btn, text=name, font=(FONT_MAIN, 11),
                 fg=fg, bg=bg, padx=10, pady=8,
                 anchor="w").pack(side="left", fill="x", expand=True)
        btn.bind("<Button-1>",
                 lambda e, lid=list_id, n=name:
                 self._select_list(lid, n))
        for w in btn.winfo_children():
            w.bind("<Button-1>",
                   lambda e, lid=list_id, n=name:
                   self._select_list(lid, n))

    def _select_list(self, list_id, name):
        self._active_list_id = list_id
        self._load_lists()
        self._build_right_list(list_id, name)

    def _new_list(self):
        name = simpledialog.askstring(
            "Nuova lista", "Nome della lista:",
            parent=self)
        if not name or not name.strip():
            return
        conn = get_conn()
        cur = conn.execute(
            "INSERT INTO shopping_lists(name) VALUES(?)", (name.strip(),))
        new_id = cur.lastrowid
        conn.commit()
        conn.close()
        self._load_lists()
        self._select_list(new_id, name.strip())

    def _rename_list(self, list_id):
        conn = get_conn()
        row = conn.execute(
            "SELECT name FROM shopping_lists WHERE id=?",
            (list_id,)).fetchone()
        conn.close()
        new_name = simpledialog.askstring(
            "Rinomina", "Nuovo nome:",
            initialvalue=row["name"] if row else "",
            parent=self)
        if not new_name or not new_name.strip():
            return
        conn = get_conn()
        conn.execute("UPDATE shopping_lists SET name=? WHERE id=?",
                     (new_name.strip(), list_id))
        conn.commit()
        conn.close()
        self._load_lists()
        self._build_right_list(list_id, new_name.strip())

    def _delete_list(self, list_id):
        if not messagebox.askyesno(
                "Elimina lista",
                "Eliminare questa lista e tutti i suoi articoli?",
                parent=self):
            return
        conn = get_conn()
        conn.execute("DELETE FROM shopping_lists WHERE id=?", (list_id,))
        conn.commit()
        conn.close()
        self._active_list_id = None
        self._load_lists()
        self._build_right_empty()

    # ─────────────────────────── ARTICOLI ────────────────────────────
    def _refresh_items(self, list_id):
        for w in self._items_frame.winfo_children():
            w.destroy()

        conn = get_conn()
        pending = conn.execute(
            "SELECT * FROM shopping_items "
            "WHERE list_id=? AND done=0 ORDER BY id",
            (list_id,)).fetchall()
        done = conn.execute(
            "SELECT * FROM shopping_items "
            "WHERE list_id=? AND done=1 ORDER BY done_at DESC",
            (list_id,)).fetchall()
        conn.close()

        # Articoli da acquistare
        if pending:
            for item in pending:
                self._item_row(self._items_frame, item, list_id)
        else:
            tk.Label(self._items_frame,
                     text="Lista vuota — aggiungi un articolo qui sopra.",
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=20)

        # Sezione acquistati (collassabile)
        if done:
            sep = tk.Frame(self._items_frame, bg=BG_MAIN)
            sep.pack(fill="x", pady=(16, 4))

            toggle_text = (f"▾  Acquistati ({len(done)}) — clicca per nascondere"
                           if self._show_done
                           else f"▸  Acquistati ({len(done)}) — clicca per mostrare")
            toggle_btn = tk.Button(
                sep, text=toggle_text,
                font=(FONT_MAIN, 10), fg=TEXT_TER,
                bg=BG_MAIN, relief="flat", cursor="hand2",
                command=lambda lid=list_id: self._toggle_done(lid))
            toggle_btn.pack(side="left")

            tk.Frame(self._items_frame, height=1,
                     bg=BORDER_LIGHT).pack(fill="x", pady=6)

            if self._show_done:
                for item in done:
                    self._item_row_done(self._items_frame, item, list_id)

    def _item_row(self, parent, item, list_id):
        """Riga articolo da acquistare."""
        row = tk.Frame(parent, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        # Pallino/check cliccabile
        circle = tk.Label(row, text="○", font=(FONT_MAIN, 16),
                          fg=C["accent"], bg=BG_SIDEBAR,
                          cursor="hand2", padx=12)
        circle.pack(side="left")

        tk.Label(row, text=item["name"],
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg=BG_SIDEBAR, anchor="w").pack(
                 side="left", fill="x", expand=True, pady=10)

        if item["qty"] and item["qty"] != "1":
            tk.Label(row, text=item["qty"],
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_SIDEBAR, padx=12).pack(side="right")

        tk.Label(row, text=item["category"],
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR, padx=12).pack(side="right")

        def mark_done(e=None, iid=item["id"]):
            conn = get_conn()
            conn.execute(
                "UPDATE shopping_items SET done=1, done_at=datetime('now') "
                "WHERE id=?", (iid,))
            conn.commit()
            conn.close()
            self._refresh_items(list_id)

        circle.bind("<Button-1>", mark_done)

    def _item_row_done(self, parent, item, list_id):
        """Riga articolo già acquistato (visivamente attenuato)."""
        row = tk.Frame(parent, bg="#F4F3EE")
        row.pack(fill="x", pady=6)

        # Pallino pieno — clicca per rimettere in lista
        restore_btn = tk.Label(row, text="●", font=(FONT_MAIN, 16),
                               fg="#C0BFB8", bg="#F4F3EE",
                               cursor="hand2", padx=12)
        restore_btn.pack(side="left")

        tk.Label(row,
                 text=item["name"],
                 font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg="#F4F3EE",
                 anchor="w").pack(side="left", fill="x",
                                  expand=True, pady=8)

        # Tasto X — elimina definitivamente
        tk.Button(row, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg="#F4F3EE", relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete_item(iid, list_id)).pack(
                  side="right", padx=12)

        def restore(e=None, iid=item["id"]):
            conn = get_conn()
            conn.execute(
                "UPDATE shopping_items SET done=0, done_at=NULL WHERE id=?",
                (iid,))
            conn.commit()
            conn.close()
            self._refresh_items(list_id)

        restore_btn.bind("<Button-1>", restore)

    def _add_item(self, list_id):
        name = self._new_item_var.get().strip()
        if not name:
            return
        conn = get_conn()
        conn.execute(
            "INSERT INTO shopping_items(list_id, name) VALUES(?,?)",
            (list_id, name))
        conn.commit()
        conn.close()
        self._new_item_var.set("")
        self._refresh_items(list_id)

    def _delete_item(self, item_id, list_id):
        conn = get_conn()
        conn.execute("DELETE FROM shopping_items WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh_items(list_id)

    def _toggle_done(self, list_id):
        self._show_done = not self._show_done
        self._refresh_items(list_id)
