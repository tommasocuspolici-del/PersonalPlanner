"""
Letture — file o link, raggruppate per categoria, con stato lettura.
"""
import tkinter as tk
from tkinter import messagebox, filedialog
import shutil, os

from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT,
                             BOOK_CATEGORIES)
from core.database import get_conn

C = COLORS["books"]
STATUSES = {"da_leggere": "Da leggere", "in_corso": "In corso",
            "completato": "Completato"}
STATUS_COLORS = {"da_leggere": "#185FA5", "in_corso": "#BA7517",
                 "completato": "#0F6E56"}
FILES_DIR = os.path.join("data", "reading_files")


class BooksView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        os.makedirs(FILES_DIR, exist_ok=True)
        self._active_cat = None
        self._build()
        self._refresh_all()

    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="📚  Letture",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")
        tk.Button(hdr, text="+ Aggiungi lettura",
                  font=(FONT_MAIN, 10), bg="white",
                  fg=C["accent"], relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._open_add_dialog).pack(
                  side="right", padx=16, pady=10)

        pane = tk.Frame(self, bg=BG_MAIN)
        pane.pack(fill="both", expand=True)

        # ── Sidebar categorie ─────────────────────────────────────────
        left = tk.Frame(pane, bg=BG_SIDEBAR, width=200,
                        highlightbackground=BORDER_LIGHT,
                        highlightthickness=1)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Label(left, text="Categorie",
                 font=(FONT_MAIN, 10, "bold"),
                 fg=TEXT_SEC, bg=BG_SIDEBAR,
                 padx=14, pady=10).pack(anchor="w")
        tk.Frame(left, height=1, bg=BORDER_LIGHT).pack(fill="x")
        self._cat_frame = tk.Frame(left, bg=BG_SIDEBAR)
        self._cat_frame.pack(fill="both", expand=True, pady=8)

        # ── Contenuto ────────────────────────────────────────────────
        self._right = tk.Frame(pane, bg=BG_MAIN)
        self._right.pack(side="left", fill="both", expand=True)

    def _refresh_all(self):
        # Aggiorna lista categorie
        for w in self._cat_frame.winfo_children():
            w.destroy()

        # "Tutte" in cima
        self._cat_btn(None, "📖  Tutte")
        for cat in BOOK_CATEGORIES:
            conn = get_conn()
            cnt = conn.execute(
                "SELECT COUNT(*) FROM books WHERE category=?",
                (cat,)).fetchone()[0]
            conn.close()
            if cnt > 0:
                self._cat_btn(cat, f"{cat}  ({cnt})")

        self._refresh_books()

    def _cat_btn(self, key, label):
        active = key == self._active_cat
        bg = C["bg"] if active else BG_SIDEBAR
        fg = C["accent"] if active else TEXT_PRI

        frame = tk.Frame(self._cat_frame, bg=bg, cursor="hand2")
        frame.pack(fill="x", padx=12, pady=1)
        if active:
            tk.Frame(frame, width=3, bg=C["accent"]).pack(
                side="left", fill="y")
        tk.Label(frame, text=label, font=(FONT_MAIN, 10),
                 fg=fg, bg=bg, padx=10, pady=7,
                 anchor="w").pack(side="left", fill="x", expand=True)

        def sel(e=None, k=key):
            self._active_cat = k
            self._refresh_all()
        frame.bind("<Button-1>", sel)
        for w in frame.winfo_children():
            w.bind("<Button-1>", sel)

    def _refresh_books(self):
        for w in self._right.winfo_children():
            w.destroy()

        conn = get_conn()
        if self._active_cat:
            rows = conn.execute(
                "SELECT * FROM books WHERE category=? ORDER BY title",
                (self._active_cat,)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM books ORDER BY category, title").fetchall()
        conn.close()

        if not rows:
            inner = tk.Frame(self._right, bg=BG_MAIN)
            inner.place(relx=.5, rely=.5, anchor="center")
            tk.Label(inner, text="📚", font=(FONT_MAIN, 40),
                     bg=BG_MAIN).pack()
            tk.Label(inner, text="Nessuna lettura aggiunta.",
                     font=(FONT_MAIN, 12), fg=TEXT_SEC,
                     bg=BG_MAIN).pack(pady=8)
            return

        canvas = tk.Canvas(self._right, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(self._right, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True, padx=20, pady=16)

        lf = tk.Frame(canvas, bg=BG_MAIN)
        win = canvas.create_window((0, 0), window=lf, anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        lf.bind("<Configure>",
                lambda e: canvas.configure(
                    scrollregion=canvas.bbox("all")))

        # Raggruppa per categoria se si mostra "Tutte"
        if self._active_cat is None:
            current_cat = None
            for item in rows:
                if item["category"] != current_cat:
                    current_cat = item["category"]
                    tk.Label(lf, text=current_cat,
                             font=(FONT_MAIN, 10, "bold"),
                             fg=TEXT_TER, bg=BG_MAIN,
                             anchor="w").pack(fill="x",
                                              pady=(14 if current_cat != rows[0]["category"]
                                                    else 0, 4))
                    tk.Frame(lf, height=1, bg=BORDER_LIGHT).pack(fill="x")
                self._book_row(lf, item)
        else:
            for item in rows:
                self._book_row(lf, item)

    def _book_row(self, parent, item):
        row = tk.Frame(parent, bg=BG_SIDEBAR,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        status = item["status"]
        sc = STATUS_COLORS.get(status, TEXT_TER)
        tk.Frame(row, width=5, bg=sc).pack(side="left", fill="y")

        inner = tk.Frame(row, bg=BG_SIDEBAR)
        inner.pack(side="left", fill="both", expand=True, padx=12, pady=10)

        top = tk.Frame(inner, bg=BG_SIDEBAR)
        top.pack(fill="x")
        tk.Label(top, text=item["title"],
                 font=(FONT_MAIN, 12, "bold"), fg=TEXT_PRI,
                 bg=BG_SIDEBAR, anchor="w").pack(side="left")
        tk.Label(top,
                 text=STATUSES.get(status, status),
                 font=(FONT_MAIN, 10, "bold"), fg=sc,
                 bg=BG_SIDEBAR).pack(side="right")

        meta = []
        if item["author"]:
            meta.append(item["author"])
        meta.append(item["category"])
        tk.Label(inner, text="  ·  ".join(meta),
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR, anchor="w").pack(fill="x", pady=(8, 0))

        # Fonte (file o link)
        src_frame = tk.Frame(inner, bg=BG_SIDEBAR)
        src_frame.pack(fill="x", pady=(8, 0))
        if item["source_type"] == "file" and item["file_path"]:
            tk.Button(src_frame, text="📄 Apri file",
                      font=(FONT_MAIN, 10), fg=C["accent"],
                      bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                      command=lambda p=item["file_path"]:
                      self._open_file(p)).pack(side="left")
        elif item["source_type"] == "link" and item["link"]:
            tk.Button(src_frame, text="🔗 Apri link",
                      font=(FONT_MAIN, 10), fg=C["accent"],
                      bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                      command=lambda u=item["link"]:
                      self._open_url(u)).pack(side="left")

        # Azioni
        acts = tk.Frame(row, bg=BG_SIDEBAR)
        acts.pack(side="right", padx=12)

        # Cambio stato rapido
        next_status = {"da_leggere": "in_corso",
                       "in_corso": "completato",
                       "completato": "da_leggere"}
        ns = next_status.get(status, "da_leggere")
        tk.Button(acts, text=f"→ {STATUSES[ns]}",
                  font=(FONT_MAIN, 10), fg=sc,
                  bg=C["bg"], relief="flat", cursor="hand2",
                  padx=12, pady=8,
                  command=lambda iid=item["id"], s=ns:
                  self._set_status(iid, s)).pack(side="left")

        tk.Button(acts, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="left", padx=(4, 0))

    # ── Dialog aggiunta ───────────────────────────────────────────────
    def _open_add_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("Aggiungi lettura")
        dlg.configure(bg=BG_MAIN)
        dlg.geometry("480x420")
        dlg.grab_set()

        def lbl(parent, text):
            tk.Label(parent, text=text, font=(FONT_MAIN, 10),
                     fg=TEXT_TER, bg=BG_MAIN).pack(anchor="w", pady=(10, 2))

        pad = tk.Frame(dlg, bg=BG_MAIN)
        pad.pack(fill="both", expand=True, padx=24, pady=16)

        lbl(pad, "Titolo *")
        title_var = tk.StringVar()
        tk.Entry(pad, textvariable=title_var, font=(FONT_MAIN, 11),
                 fg=TEXT_PRI, bg=BG_SIDEBAR, relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).pack(fill="x", ipady=8)

        lbl(pad, "Autore")
        author_var = tk.StringVar()
        tk.Entry(pad, textvariable=author_var, font=(FONT_MAIN, 11),
                 fg=TEXT_PRI, bg=BG_SIDEBAR, relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).pack(fill="x", ipady=8)

        lbl(pad, "Categoria")
        cat_var = tk.StringVar(value=BOOK_CATEGORIES[0])
        om = tk.OptionMenu(pad, cat_var, *BOOK_CATEGORIES)
        om.config(font=(FONT_MAIN, 10), bg=BG_SIDEBAR,
                  fg=TEXT_PRI, relief="flat", highlightthickness=0)
        om.pack(anchor="w")

        lbl(pad, "Fonte")
        src_var = tk.StringVar(value="manuale")
        src_row = tk.Frame(pad, bg=BG_MAIN)
        src_row.pack(fill="x")
        for val, label in [("manuale","Solo titolo"),
                            ("file","Carica file"),
                            ("link","Inserisci link")]:
            tk.Radiobutton(src_row, text=label,
                           variable=src_var, value=val,
                           font=(FONT_MAIN, 10),
                           bg=BG_MAIN, activebackground=BG_MAIN,
                           selectcolor=BG_MAIN,
                           command=lambda: _toggle_src()
                           ).pack(side="left", padx=4)

        src_extra = tk.Frame(pad, bg=BG_MAIN)
        src_extra.pack(fill="x", pady=(8, 0))
        file_path_var = tk.StringVar()
        link_var      = tk.StringVar()
        file_lbl      = tk.Label(src_extra, text="Nessun file selezionato",
                                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                                 bg=BG_MAIN)
        link_entry    = tk.Entry(src_extra, textvariable=link_var,
                                 font=(FONT_MAIN, 10), fg=TEXT_PRI,
                                 bg=BG_SIDEBAR, relief="flat",
                                 highlightbackground=BORDER_LIGHT,
                                 highlightthickness=1, padx=12)
        file_btn      = tk.Button(src_extra, text="📂 Scegli file",
                                  font=(FONT_MAIN, 10),
                                  bg=C["bg"], fg=C["accent"],
                                  relief="flat", cursor="hand2",
                                  command=lambda: _pick_file())

        def _toggle_src():
            for w in src_extra.winfo_children():
                w.pack_forget()
            sv = src_var.get()
            if sv == "file":
                file_btn.pack(side="left")
                file_lbl.pack(side="left", padx=12)
            elif sv == "link":
                link_entry.pack(fill="x", ipady=8)

        def _pick_file():
            path = filedialog.askopenfilename(
                parent=dlg,
                title="Seleziona file lettura",
                filetypes=[("PDF","*.pdf"),("ePub","*.epub"),
                            ("Word","*.docx"),("Tutti","*.*")])
            if path:
                file_path_var.set(path)
                file_lbl.config(
                    text=os.path.basename(path), fg=TEXT_PRI)

        def _save():
            title = title_var.get().strip()
            if not title:
                messagebox.showwarning("Campo mancante",
                                       "Inserisci un titolo.", parent=dlg)
                return
            sv = src_var.get()
            fp, lk = "", ""
            if sv == "file" and file_path_var.get():
                # Copia il file nella cartella dati
                src = file_path_var.get()
                dst = os.path.join(FILES_DIR, os.path.basename(src))
                shutil.copy2(src, dst)
                fp = dst
            elif sv == "link":
                lk = link_var.get().strip()

            conn = get_conn()
            conn.execute(
                "INSERT INTO books(title,author,category,source_type,"
                "file_path,link) VALUES(?,?,?,?,?,?)",
                (title, author_var.get().strip(), cat_var.get(),
                 sv, fp, lk))
            conn.commit()
            conn.close()
            dlg.destroy()
            self._refresh_all()

        tk.Button(pad, text="Salva",
                  font=(FONT_MAIN, 11, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=20, pady=8,
                  command=_save).pack(pady=(16, 0))

    def _set_status(self, item_id, status):
        conn = get_conn()
        conn.execute("UPDATE books SET status=? WHERE id=?",
                     (status, item_id))
        conn.commit()
        conn.close()
        self._refresh_books()

    def _delete(self, item_id):
        conn = get_conn()
        conn.execute("DELETE FROM books WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh_all()

    def _open_file(self, path):
        if os.path.exists(path):
            os.startfile(path)
        else:
            messagebox.showwarning("File non trovato",
                                   f"Il file non esiste più:\n{path}",
                                   parent=self)

    def _open_url(self, url):
        import webbrowser
        webbrowser.open(url)
