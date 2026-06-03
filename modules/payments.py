"""
Pagamenti programmati — ricorrenti e una-tantum, spese del mese.
"""
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["payments"]
PERIODS = ["mensile", "trimestrale", "semestrale", "annuale"]


def _days_left(due_str: str) -> int:
    try:
        return (datetime.strptime(due_str, "%Y-%m-%d").date()
                - date.today()).days
    except Exception:
        return 9999


class PaymentsView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._show_done = False
        self._build()
        self._refresh()

    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="💳  Pagamenti programmati",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # ── Barra totale mese ─────────────────────────────────────────
        self._total_bar = tk.Frame(body, bg=BG_SIDEBAR,
                                   highlightbackground=BORDER_LIGHT,
                                   highlightthickness=1)
        self._total_bar.pack(fill="x", pady=(0, 14))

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

        # Titolo
        c_title = tk.Frame(fp, bg=BG_SIDEBAR)
        c_title.pack(side="left", fill="x", expand=True)
        lbl(c_title, "Descrizione *")
        self._title_var = tk.StringVar()
        tk.Entry(c_title, textvariable=self._title_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, padx=12).pack(
                 fill="x", ipady=8)

        # Importo
        c_amt = tk.Frame(fp, bg=BG_SIDEBAR)
        c_amt.pack(side="left", padx=(12, 0))
        lbl(c_amt, "Importo (€) *")
        self._amount_var = tk.StringVar()
        tk.Entry(c_amt, textvariable=self._amount_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=10, padx=12).pack(
                 anchor="w", ipady=8)

        # Data scadenza
        c_date = tk.Frame(fp, bg=BG_SIDEBAR)
        c_date.pack(side="left", padx=(12, 0))
        lbl(c_date, "Scadenza (AAAA-MM-GG)")
        self._date_var = tk.StringVar(
            value=date.today().strftime("%Y-%m-%d"))
        tk.Entry(c_date, textvariable=self._date_var,
                 font=(FONT_MAIN, 11), fg=TEXT_PRI,
                 bg="#F8F8F6", relief="flat",
                 highlightbackground=BORDER_LIGHT,
                 highlightthickness=1, width=14, padx=12).pack(
                 anchor="w", ipady=8)

        # Ricorrente
        c_rec = tk.Frame(fp, bg=BG_SIDEBAR)
        c_rec.pack(side="left", padx=(12, 0))
        lbl(c_rec, "Ricorrente")
        self._recur_var = tk.BooleanVar(value=False)
        tk.Checkbutton(c_rec, text="Sì",
                       variable=self._recur_var,
                       font=(FONT_MAIN, 10),
                       fg=TEXT_SEC, bg=BG_SIDEBAR,
                       activebackground=BG_SIDEBAR,
                       selectcolor=BG_SIDEBAR,
                       command=self._toggle_period).pack(
                       anchor="w", pady=5)

        c_per = tk.Frame(fp, bg=BG_SIDEBAR)
        c_per.pack(side="left", padx=(8, 0))
        lbl(c_per, "Periodo")
        self._period_var = tk.StringVar(value=PERIODS[0])
        self._period_om = tk.OptionMenu(
            c_per, self._period_var, *PERIODS)
        self._period_om.config(
            font=(FONT_MAIN, 10), bg="#F8F8F6",
            fg=TEXT_PRI, relief="flat",
            highlightthickness=0,
            state="disabled")
        self._period_om.pack(anchor="w")

        tk.Button(fp, text="+ Aggiungi",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=C["accent"], fg="white", relief="flat",
                  cursor="hand2", padx=14, pady=8,
                  command=self._add).pack(
                  side="right", anchor="s")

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

    def _toggle_period(self):
        state = "normal" if self._recur_var.get() else "disabled"
        self._period_om.config(state=state)

    def _draw_total_bar(self, rows):
        for w in self._total_bar.winfo_children():
            w.destroy()
        month = date.today().strftime("%Y-%m")
        month_total = sum(
            r["amount"] for r in rows
            if r["done"] and r["due_date"].startswith(month))
        pending_total = sum(
            r["amount"] for r in rows
            if not r["done"])

        chips = [
            ("Pagato questo mese",
             f"€ {month_total:,.2f}".replace(",", "."),
             C["accent"]),
            ("Da pagare",
             f"€ {pending_total:,.2f}".replace(",", "."),
             "#D85A30"),
        ]
        for label, value, fg in chips:
            chip = tk.Frame(self._total_bar, bg=BG_SIDEBAR)
            chip.pack(side="left", padx=20, pady=10)
            tk.Label(chip, text=label, font=(FONT_MAIN, 10),
                     fg=TEXT_TER, bg=BG_SIDEBAR).pack(anchor="w")
            tk.Label(chip, text=value,
                     font=(FONT_MAIN, 14, "bold"),
                     fg=fg, bg=BG_SIDEBAR).pack(anchor="w")
            tk.Frame(self._total_bar, width=1,
                     bg=BORDER_LIGHT).pack(
                     side="left", fill="y", pady=8)

    def _refresh(self):
        for w in self._list_frame.winfo_children():
            w.destroy()
        conn = get_conn()
        pending = conn.execute(
            "SELECT * FROM payments WHERE done=0 "
            "ORDER BY due_date").fetchall()
        done_rows = conn.execute(
            "SELECT * FROM payments WHERE done=1 "
            "ORDER BY due_date DESC LIMIT 30").fetchall()
        all_rows = list(pending) + list(done_rows)
        conn.close()

        self._draw_total_bar(all_rows)

        if not pending:
            tk.Label(self._list_frame,
                     text="🎉  Nessun pagamento in sospeso.",
                     font=(FONT_MAIN, 11), fg=TEXT_TER,
                     bg=BG_MAIN).pack(pady=20)
        else:
            for item in pending:
                self._payment_row(item, done=False)

        if done_rows:
            tk.Button(self._list_frame,
                      text=("▾ Nascondi pagati"
                            if self._show_done
                            else f"▸ Pagati ({len(done_rows)})"),
                      font=(FONT_MAIN, 10), fg=TEXT_TER,
                      bg=BG_MAIN, relief="flat", cursor="hand2",
                      command=self._toggle_done
                      ).pack(anchor="w", pady=(14, 4))
            tk.Frame(self._list_frame, height=1,
                     bg=BORDER_LIGHT).pack(fill="x")
            if self._show_done:
                for item in done_rows:
                    self._payment_row(item, done=True)

    def _payment_row(self, item, done: bool):
        days = _days_left(item["due_date"])
        if done:
            bar_color, due_text, due_fg = "#C0BFB8", "Pagato", TEXT_TER
        elif days < 0:
            bar_color = "#D85A30"
            due_text  = f"Scaduto {abs(days)}g fa"
            due_fg    = "#D85A30"
        elif days == 0:
            bar_color, due_text, due_fg = "#D85A30", "Oggi!", "#D85A30"
        elif days <= 7:
            bar_color = "#BA7517"
            due_text  = f"Tra {days}gg"
            due_fg    = "#BA7517"
        else:
            bar_color = C["accent"]
            due_text  = f"Tra {days}gg"
            due_fg    = TEXT_TER

        bg = "#F4F3EE" if done else BG_SIDEBAR
        row = tk.Frame(self._list_frame, bg=bg,
                       highlightbackground=BORDER_LIGHT,
                       highlightthickness=1)
        row.pack(fill="x", pady=8)

        tk.Frame(row, width=5, bg=bar_color).pack(side="left", fill="y")

        inner = tk.Frame(row, bg=bg)
        inner.pack(side="left", fill="both", expand=True,
                   padx=12, pady=10)

        top = tk.Frame(inner, bg=bg)
        top.pack(fill="x")
        tk.Label(top, text=item["title"],
                 font=(FONT_MAIN, 12,
                       "normal" if done else "bold"),
                 fg=TEXT_TER if done else TEXT_PRI,
                 bg=bg, anchor="w").pack(side="left")
        tk.Label(top,
                 text=f"€ {item['amount']:,.2f}".replace(",", "."),
                 font=(FONT_MAIN, 13, "bold"),
                 fg=TEXT_TER if done else C["accent"],
                 bg=bg).pack(side="right")

        bot = tk.Frame(inner, bg=bg)
        bot.pack(fill="x", pady=(8, 0))
        meta = [item["due_date"], due_text]
        if item["recurrent"]:
            meta.append(f"↻ {item['period']}")
        tk.Label(bot, text="  ·  ".join(meta),
                 font=(FONT_MAIN, 10),
                 fg=due_fg if not done else TEXT_TER,
                 bg=bg, anchor="w").pack(side="left")

        acts = tk.Frame(row, bg=bg)
        acts.pack(side="right", padx=12)

        if not done:
            tk.Button(acts, text="✓ Pagato",
                      font=(FONT_MAIN, 10),
                      bg=C["bg"], fg=C["accent"],
                      relief="flat", cursor="hand2",
                      padx=12, pady=8,
                      command=lambda iid=item["id"]:
                      self._mark_done(iid)).pack(side="left")
        else:
            tk.Button(acts, text="↩",
                      font=(FONT_MAIN, 10), fg=TEXT_TER,
                      bg=bg, relief="flat", cursor="hand2",
                      command=lambda iid=item["id"]:
                      self._reopen(iid)).pack(side="left")

        tk.Button(acts, text="✕",
                  font=(FONT_MAIN, 10), fg=TEXT_TER,
                  bg=bg, relief="flat", cursor="hand2",
                  command=lambda iid=item["id"]:
                  self._delete(iid)).pack(side="left", padx=(4, 0))

    # ── DB ────────────────────────────────────────────────────────────
    def _add(self):
        title = self._title_var.get().strip()
        if not title:
            messagebox.showwarning("Campo mancante",
                                   "Inserisci una descrizione.",
                                   parent=self)
            return
        try:
            amount = float(
                self._amount_var.get().replace(",", "."))
            assert amount > 0
        except Exception:
            messagebox.showwarning("Importo non valido",
                                   "Inserisci un numero positivo.",
                                   parent=self)
            return
        date_str = self._date_var.get().strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Data non valida",
                                   "Formato: AAAA-MM-GG",
                                   parent=self)
            return
        conn = get_conn()
        conn.execute(
            "INSERT INTO payments"
            "(title,amount,due_date,recurrent,period)"
            " VALUES(?,?,?,?,?)",
            (title, amount, date_str,
             1 if self._recur_var.get() else 0,
             self._period_var.get()))
        conn.commit()
        conn.close()
        self._title_var.set("")
        self._amount_var.set("")
        self._refresh()

    def _mark_done(self, iid):
        conn = get_conn()
        conn.execute("UPDATE payments SET done=1 WHERE id=?", (iid,))
        conn.commit()
        conn.close()
        self._refresh()

    def _reopen(self, iid):
        conn = get_conn()
        conn.execute("UPDATE payments SET done=0 WHERE id=?", (iid,))
        conn.commit()
        conn.close()
        self._refresh()

    def _delete(self, iid):
        conn = get_conn()
        conn.execute("DELETE FROM payments WHERE id=?", (iid,))
        conn.commit()
        conn.close()
        self._refresh()

    def _toggle_done(self):
        self._show_done = not self._show_done
        self._refresh()
