"""
Registro esami — voti, CFU, media ponderata, progressione corso.
"""
import tkinter as tk
from tkinter import messagebox
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["exams"]


def _calc_media(rows) -> tuple:
    """Restituisce (media_ponderata, totale_cfu_passati)."""
    total_w, total_cfu = 0.0, 0
    for r in rows:
        if r["passed"] and r["grade"] is not None:
            total_w   += r["grade"] * r["credits"]
            total_cfu += r["credits"]
    if total_cfu == 0:
        return None, 0
    return total_w / total_cfu, total_cfu


def _lode_to_30(grade):
    """30L → 30 per la media, ma mostriamo 30L."""
    return 30.0 if grade == 30 else float(grade)


class ExamsView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._build()
        self._refresh()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="📊  Registro esami",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # ── Barra statistiche ─────────────────────────────────────────
        self._stat_bar = tk.Frame(body, bg=BG_SIDEBAR,
                                  highlightbackground=BORDER_LIGHT,
                                  highlightthickness=1)
        self._stat_bar.pack(fill="x", pady=(0, 16))

        # ── Form aggiunta ─────────────────────────────────────────────
        form = tk.Frame(body, bg=BG_SIDEBAR,
                        highlightbackground=BORDER_LIGHT,
                        highlightthickness=1)
        form.pack(fill="x", pady=(0, 14))

        fp = tk.Frame(form, bg=BG_SIDEBAR)
        fp.pack(fill="x", padx=14, pady=12)

        def lbl(parent, text):
            tk.Label(parent, text=text, font=(FONT_MAIN, 10),
                     fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")

        def ent(parent, var, width=None, **kw):
            e = tk.Entry(parent, textvariable=var,
                         font=(FONT_MAIN, 11), fg=TEXT_PRI,
                         bg="#F8F8F6", relief="flat",
                         highlightbackground=BORDER_LIGHT,
                         highlightthickness=1, padx=12, **kw)
            if width:
                e.config(width=width)
            e.pack(anchor="w", ipady=8, fill="x" if not width else None)
            return e

        # Materia
        col1 = tk.Frame(fp, bg=BG_SIDEBAR)
        col1.pack(side="left", fill="x", expand=True)
        lbl(col1, "Materia *")
        self._sub_var = tk.StringVar()
        ent(col1, self._sub_var)

        # CFU
        col2 = tk.Frame(fp, bg=BG_SIDEBAR)
        col2.pack(side="left", padx=(12, 0))
        lbl(col2, "CFU *")
        self._cfu_var = tk.StringVar(value="6")
        ent(col2, self._cfu_var, width=5)

        # Voto
        col3 = tk.Frame(fp, bg=BG_SIDEBAR)
        col3.pack(side="left", padx=(12, 0))
        lbl(col3, "Voto (18-30)")
        self._grade_var = tk.StringVar()
        ent(col3, self._grade_var, width=6)

        # Lode
        col3b = tk.Frame(fp, bg=BG_SIDEBAR)
        col3b.pack(side="left", padx=(8, 0))
        self._lode_var = tk.BooleanVar(value=False)
        tk.Label(col3b, text=" ", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        tk.Checkbutton(col3b, text="Lode",
                       variable=self._lode_var,
                       font=(FONT_MAIN, 10),
                       fg=TEXT_SEC, bg=BG_SIDEBAR,
                       activebackground=BG_SIDEBAR,
                       selectcolor=BG_SIDEBAR).pack(anchor="w", pady=5)

        # Data
        col4 = tk.Frame(fp, bg=BG_SIDEBAR)
        col4.pack(side="left", padx=(12, 0))
        lbl(col4, "Data (AAAA-MM-GG)")
        self._date_var = tk.StringVar()
        ent(col4, self._date_var, width=14)

        # Superato
        col5 = tk.Frame(fp, bg=BG_SIDEBAR)
        col5.pack(side="left", padx=(12, 0))
        self._passed_var = tk.BooleanVar(value=True)
        tk.Label(col5, text=" ", font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
        tk.Checkbutton(col5, text="Superato",
                       variable=self._passed_var,
                       font=(FONT_MAIN, 10),
                       fg=TEXT_SEC, bg=BG_SIDEBAR,
                       activebackground=BG_SIDEBAR,
                       selectcolor=BG_SIDEBAR).pack(anchor="w", pady=5)

        tk.Button(fp, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(side="right", anchor="s")

        # ── Tabella esami ─────────────────────────────────────────────
        # Intestazioni
        cols = [("Materia", 280), ("CFU", 50), ("Voto", 70),
                ("Data", 110), ("Stato", 90), ("", 50)]
        thead = tk.Frame(body, bg=C["bg"])
        thead.pack(fill="x")
        for col_name, col_w in cols:
            tk.Label(thead, text=col_name,
                     font=(FONT_MAIN, 10, "bold"),
                     fg=C["text"], bg=C["bg"],
                     width=col_w // 8,
                     anchor="w").pack(side="left", padx=4, pady=6)

        # Lista scrollabile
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

    # ── Statistiche ───────────────────────────────────────────────────
    def _draw_stats(self, rows):
        for w in self._stat_bar.winfo_children():
            w.destroy()

        passed = [r for r in rows if r["passed"]]
        total_cfu_all  = sum(r["credits"] for r in rows)
        media, cfu_ok  = _calc_media(passed)

        chips = [
            ("Esami sostenuti", str(len(rows))),
            ("Superati",        str(len(passed))),
            ("CFU acquisiti",   str(cfu_ok)),
            ("Media ponderata",
             f"{media:.2f}/30" if media is not None else "—"),
        ]
        for label, value in chips:
            chip = tk.Frame(self._stat_bar, bg=BG_SIDEBAR)
            chip.pack(side="left", padx=20, pady=10)
            tk.Label(chip, text=label, font=(FONT_MAIN, 10),
                     fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
            tk.Label(chip, text=value,
                     font=(FONT_MAIN, 14, "bold"),
                     fg=C["accent"], bg=BG_SIDEBAR).pack(anchor="w")
            tk.Frame(self._stat_bar, width=1,
                     bg=BORDER_LIGHT).pack(side="left",
                                           fill="y", pady=8)

        # Barra avanzamento CFU (se CFU totale noto)
        # placeholder: 180 CFU tipici triennale
        target = 180
        pct = min(cfu_ok / target, 1.0)
        prog_frame = tk.Frame(self._stat_bar, bg=BG_SIDEBAR)
        prog_frame.pack(side="right", padx=20, pady=10, anchor="e")
        tk.Label(prog_frame,
                 text=f"Avanzamento corso  {cfu_ok}/{target} CFU",
                 font=(FONT_MAIN, 10), fg=TEXT_SEC,
                 bg=BG_SIDEBAR).pack(anchor="w")
        bar_bg = tk.Frame(prog_frame, bg=BORDER_LIGHT,
                          height=8, width=200)
        bar_bg.pack(anchor="w", pady=(8, 0))
        bar_bg.pack_propagate(False)
        if pct > 0:
            tk.Frame(bar_bg, bg=C["accent"],
                     height=8,
                     width=int(200 * pct)).pack(side="left")

    # ── Lista esami ───────────────────────────────────────────────────
    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()

        conn = get_conn()
        rows = conn.execute(
            "SELECT * FROM exams ORDER BY date DESC, subject"
        ).fetchall()
        conn.close()

        self._draw_stats(rows)

        if not rows:
            tk.Label(self._list_frame,
                     text="Nessun esame registrato.",
                     font=(FONT_MAIN, 11), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=30)
            return

        for item in rows:
            self._exam_row(item)

    def _exam_row(self, item):
        passed = bool(item["passed"])
        grade  = item["grade"]

        row = tk.Frame(self._list_frame,
                       bg=BG_SIDEBAR if passed else "#FDF4F2",
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=6)

        bar_color = C["accent"] if passed else "#D85A30"
        tk.Frame(row, width=4, bg=bar_color).pack(
            side="left", fill="y")

        # Materia
        tk.Label(row, text=item["subject"],
                 font=(FONT_MAIN, 11,
                       "bold" if passed else "normal"),
                 fg=TEXT_PRI, bg=row.cget("bg"),
                 anchor="w", width=32).pack(
                 side="left", padx=(10, 4), pady=10)

        # CFU
        tk.Label(row, text=str(item["credits"]),
                 font=(FONT_MAIN, 10),
                 fg=TEXT_SEC, bg=row.cget("bg"),
                 width=4).pack(side="left")

        # Voto
        if grade is not None and passed:
            grade_str = f"{int(grade)}"
            if item["notes"] and "lode" in item["notes"].lower():
                grade_str += "L"
            grade_color = (C["accent"] if grade >= 27
                           else "#BA7517" if grade >= 24
                           else TEXT_SEC)
        else:
            grade_str  = "—"
            grade_color = TEXT_TER
        tk.Label(row, text=grade_str,
                 font=(FONT_MAIN, 11, "bold"),
                 fg=grade_color, bg=row.cget("bg"),
                 width=6).pack(side="left")

        # Data
        tk.Label(row, text=item["date"] or "—",
                 font=(FONT_MAIN, 10),
                 fg=TEXT_TER, bg=row.cget("bg"),
                 width=12).pack(side="left")

        # Stato
        stato_text  = "✓ Superato" if passed else "✗ Non sup."
        stato_color = C["accent"]  if passed else "#D85A30"
        tk.Label(row, text=stato_text,
                 font=(FONT_MAIN, 10, "bold"),
                 fg=stato_color, bg=row.cget("bg"),
                 width=10).pack(side="left")

        # Elimina
        tk.Button(row, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=row.cget("bg"), relief="flat",
                  cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="right", padx=12)

    # ── DB ────────────────────────────────────────────────────────────
    def _add(self):
        subj = self._sub_var.get().strip()
        if not subj:
            messagebox.showwarning("Campo mancante",
                                   "Inserisci la materia.",
                                   parent=self)
            return
        try:
            cfu = int(self._cfu_var.get())
            assert 1 <= cfu <= 30
        except Exception:
            messagebox.showwarning("CFU non validi",
                                   "Inserisci un numero tra 1 e 30.",
                                   parent=self)
            return

        grade = None
        notes = ""
        gv = self._grade_var.get().strip()
        if gv:
            try:
                grade = float(gv)
                assert 18 <= grade <= 30
            except Exception:
                messagebox.showwarning("Voto non valido",
                                       "Inserisci un valore tra 18 e 30.",
                                       parent=self)
                return
            if self._lode_var.get() and grade == 30:
                notes = "lode"

        conn = get_conn()
        conn.execute(
            "INSERT INTO exams(subject,credits,grade,passed,date,notes)"
            " VALUES(?,?,?,?,?,?)",
            (subj, cfu, grade,
             1 if self._passed_var.get() else 0,
             self._date_var.get().strip() or None,
             notes))
        conn.commit()
        conn.close()
        self._sub_var.set("")
        self._grade_var.set("")
        self._date_var.set("")
        self._lode_var.set(False)
        self._refresh()

    def _delete(self, item_id):
        conn = get_conn()
        conn.execute("DELETE FROM exams WHERE id=?", (item_id,))
        conn.commit()
        conn.close()
        self._refresh()
