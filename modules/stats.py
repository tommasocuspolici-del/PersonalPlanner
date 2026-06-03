"""
Statistiche personali — grafici matplotlib embedded in tkinter.
Mostra: abitudini (settimana), esami (distribuzione voti),
        pagamenti (mese), todo (completati vs in sospeso).
"""
import tkinter as tk
from datetime import date, timedelta, datetime

from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn

C = COLORS["stats"]

# matplotlib in modalità non-interattiva (evita conflitti con tkinter)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


def _mpl_style():
    """Stile globale matplotlib coerente con la palette."""
    plt.rcParams.update({
        "font.family":      "DejaVu Sans",
        "axes.facecolor":   BG_SIDEBAR,
        "figure.facecolor": BG_SIDEBAR,
        "axes.edgecolor":   BORDER_LIGHT,
        "axes.labelcolor":  TEXT_SEC,
        "xtick.color":      TEXT_TER,
        "ytick.color":      TEXT_TER,
        "text.color":       TEXT_PRI,
        "grid.color":       "#EEEEE8",
        "grid.linestyle":   "--",
        "grid.linewidth":   0.6,
    })


class StatsView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        _mpl_style()
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="📈  Statistiche personali",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")
        tk.Button(hdr, text="↻ Aggiorna",
                  font=(FONT_MAIN, 10), bg="white",
                  fg=C["accent"], relief="flat",
                  cursor="hand2", padx=10, pady=8,
                  command=self._reload).pack(
                  side="right", padx=16, pady=10)

        # Scrollable body
        canvas_outer = tk.Canvas(self, bg=BG_MAIN,
                                 highlightthickness=0)
        sc = tk.Scrollbar(self, orient="vertical",
                          command=canvas_outer.yview)
        canvas_outer.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas_outer.pack(fill="both", expand=True)

        self._body = tk.Frame(canvas_outer, bg=BG_MAIN)
        win = canvas_outer.create_window(
            (0, 0), window=self._body, anchor="nw")
        canvas_outer.bind(
            "<Configure>",
            lambda e: canvas_outer.itemconfig(win, width=e.width))
        self._body.bind(
            "<Configure>",
            lambda e: canvas_outer.configure(
                scrollregion=canvas_outer.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas_outer)

        self._draw_all()

    def _reload(self):
        for w in self._body.winfo_children():
            w.destroy()
        plt.close("all")
        self._draw_all()

    def _draw_all(self):
        self._draw_habits_week()
        self._draw_exams_chart()
        self._draw_payments_chart()
        self._draw_todo_summary()

    # ── Embed helper ──────────────────────────────────────────────────
    def _embed(self, fig, title: str):
        """Embed una figura matplotlib dentro un frame tkinter."""
        section = tk.Frame(self._body, bg=BG_MAIN)
        section.pack(fill="x", padx=24, pady=(16, 0))

        tk.Label(section, text=title,
                 font=(FONT_MAIN, 11, "bold"),
                 fg=TEXT_PRI, bg=BG_MAIN,
                 anchor="w").pack(fill="x", pady=(0, 10))

        container = tk.Frame(section, bg=BG_SIDEBAR,
                             highlightbackground=BORDER_LIGHT,
                             highlightthickness=1)
        container.pack(fill="x")

        canvas = FigureCanvasTkAgg(fig, master=container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", padx=4, pady=8)
        return canvas

    # ── 1. Abitudini — griglia 7 giorni ──────────────────────────────
    def _draw_habits_week(self):
        conn = get_conn()
        habits = conn.execute(
            "SELECT id, name, color FROM habits WHERE active=1"
        ).fetchall()
        week   = [(date.today() - timedelta(days=i)).isoformat()
                  for i in range(6, -1, -1)]
        logs   = {}
        if habits:
            ids = tuple(h["id"] for h in habits)
            ph  = ",".join("?" * len(ids))
            raw = conn.execute(
                f"SELECT habit_id, date FROM habit_logs "
                f"WHERE habit_id IN ({ph}) AND date>=? AND date<=?",
                (*ids, week[0], week[-1])).fetchall()
            for hid, d in raw:
                logs.setdefault(hid, set()).add(d)
        conn.close()

        if not habits:
            return

        fig = Figure(figsize=(9, max(1.4, len(habits) * 0.55)),
                     dpi=96)
        ax  = fig.add_subplot(111)
        ax.set_xlim(-0.5, 6.5)
        ax.set_ylim(-0.5, len(habits) - 0.5)
        ax.set_yticks(range(len(habits)))
        ax.set_yticklabels(
            [h["name"] for h in habits],
            fontsize=9)
        ax.set_xticks(range(7))
        DAYS = ["Lun","Mar","Mer","Gio","Ven","Sab","Dom"]
        ax.set_xticklabels(
            [DAYS[datetime.strptime(d, "%Y-%m-%d").weekday()]
             + f"\n{datetime.strptime(d,'%Y-%m-%d').day}"
             for d in week],
            fontsize=8)
        ax.grid(axis="x")
        ax.set_axisbelow(True)

        for y, habit in enumerate(habits):
            color = habit["color"] or C["accent"]
            for x, d in enumerate(week):
                done = d in logs.get(habit["id"], set())
                circle = plt.Circle(
                    (x, y), 0.35,
                    color=color if done else "#E8E7E0",
                    zorder=3)
                ax.add_patch(circle)

        fig.tight_layout(pad=0.8)
        self._embed(fig, "🔁  Abitudini — ultimi 7 giorni")

    # ── 2. Esami — bar chart voti ─────────────────────────────────────
    def _draw_exams_chart(self):
        conn  = get_conn()
        rows  = conn.execute(
            "SELECT grade, subject FROM exams "
            "WHERE passed=1 AND grade IS NOT NULL "
            "ORDER BY grade DESC").fetchall()
        conn.close()

        if not rows:
            return

        subjects = [r["subject"][:18] for r in rows]
        grades   = [r["grade"] for r in rows]
        colors   = [COLORS["exams"]["accent"] if g >= 27
                    else "#BA7517" if g >= 24
                    else "#D85A30"
                    for g in grades]

        fig = Figure(
            figsize=(9, max(2, len(rows) * 0.45)), dpi=96)
        ax  = fig.add_subplot(111)
        bars = ax.barh(subjects, grades, color=colors,
                       height=0.55, zorder=3)
        ax.set_xlim(17, 31)
        ax.axvline(18, color=BORDER_LIGHT, linewidth=1)
        ax.axvline(30, color=BORDER_LIGHT, linewidth=1, linestyle="--")
        ax.set_xlabel("Voto", fontsize=8)
        ax.grid(axis="x")
        ax.set_axisbelow(True)

        # Etichette valore
        for bar, g in zip(bars, grades):
            ax.text(g + 0.1, bar.get_y() + bar.get_height() / 2,
                    str(int(g)), va="center",
                    fontsize=8, color=TEXT_PRI)

        # Media ponderata
        conn2 = get_conn()
        passed = conn2.execute(
            "SELECT grade, credits FROM exams "
            "WHERE passed=1 AND grade IS NOT NULL").fetchall()
        conn2.close()
        if passed:
            tw = sum(r["grade"]*r["credits"] for r in passed)
            tc = sum(r["credits"] for r in passed)
            media = tw / tc if tc else 0
            ax.axvline(media, color=COLORS["note"]["accent"],
                       linewidth=1.5, linestyle=":",
                       label=f"Media: {media:.2f}")
            ax.legend(fontsize=8, loc="lower right")

        fig.tight_layout(pad=0.8)
        self._embed(fig, "📊  Registro esami — voti")

    # ── 3. Pagamenti — bar mensile ────────────────────────────────────
    def _draw_payments_chart(self):
        conn = get_conn()
        rows = conn.execute(
            "SELECT due_date, amount FROM payments "
            "WHERE done=1 ORDER BY due_date").fetchall()
        conn.close()

        if not rows:
            return

        # Aggrega per mese (ultimi 6)
        monthly: dict = {}
        for r in rows:
            try:
                m = r["due_date"][:7]   # YYYY-MM
                monthly[m] = monthly.get(m, 0) + r["amount"]
            except Exception:
                pass

        # Solo ultimi 6 mesi
        months = sorted(monthly)[-6:]
        values = [monthly[m] for m in months]
        labels = [datetime.strptime(m, "%Y-%m").strftime("%b %y")
                  for m in months]

        fig = Figure(figsize=(9, 2.8), dpi=96)
        ax  = fig.add_subplot(111)
        bars = ax.bar(labels, values,
                      color=COLORS["payments"]["accent"],
                      width=0.55, zorder=3)
        ax.set_ylabel("€", fontsize=8)
        ax.grid(axis="y")
        ax.set_axisbelow(True)

        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2,
                    bar.get_height() + max(values)*0.01,
                    f"€{v:.0f}", ha="center",
                    fontsize=8, color=TEXT_PRI)

        fig.tight_layout(pad=0.8)
        self._embed(fig, "💳  Pagamenti effettuati — ultimi 6 mesi")

    # ── 4. To-do — donut completati vs in sospeso ─────────────────────
    def _draw_todo_summary(self):
        conn  = get_conn()
        done  = conn.execute(
            "SELECT COUNT(*) FROM todos WHERE done=1").fetchone()[0]
        pend  = conn.execute(
            "SELECT COUNT(*) FROM todos WHERE done=0").fetchone()[0]
        conn.close()

        if done + pend == 0:
            return

        fig = Figure(figsize=(4, 2.4), dpi=96)
        ax  = fig.add_subplot(111)
        wedges, texts, autotexts = ax.pie(
            [done, pend],
            labels=["Completati", "In sospeso"],
            colors=[COLORS["todo"]["accent"],
                    BORDER_LIGHT],
            autopct="%1.0f%%",
            startangle=90,
            wedgeprops={"width": 0.55},
            textprops={"fontsize": 9},
        )
        for at in autotexts:
            at.set_color("white")
            at.set_fontsize(9)
        ax.set_title(f"To-do: {done+pend} totali",
                     fontsize=9, color=TEXT_SEC)

        fig.tight_layout(pad=0.5)
        self._embed(fig, "✅  To-do — completamento")

    def destroy(self):
        plt.close("all")
        super().destroy()
