import tkinter as tk
import sys, os
from datetime import datetime, date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.constants   import APP_NAME, WINDOW_SIZE, BG_MAIN, FONT_MAIN
from core.database    import init_db, get_conn, run_migrations
from core.fonts       import load_fonts
from modules.sidebar      import Sidebar
from modules.dashboard    import DashboardView
from modules.notes        import NotesView
from modules.diary        import DiaryView
from modules.todo         import TodoView
from modules.deadlines    import DeadlinesView
from modules.shopping     import ShoppingView
from modules.books        import BooksView
from modules.impegni      import ImpegniView
from modules.calendario   import CalendarioView
from modules.exams        import ExamsView
from modules.habits       import HabitsView
from modules.payments     import PaymentsView
from modules.watchlist    import WatchlistView
from modules.bookmarks    import BookmarksView
from modules.stats        import StatsView
from modules.settings     import SettingsView
from modules.placeholder  import PlaceholderView
from core.widgets         import setup_mousewheel


def _get_dashboard_data():
    counts, stats, events = {}, {}, []
    try:
        conn = get_conn()
        today_iso = date.today().isoformat()

        badge_q = {
            "todo":      ("SELECT COUNT(*) FROM todos WHERE done=0", ()),
            "deadlines": ("SELECT COUNT(*) FROM deadlines WHERE done=0", ()),
            "payments":  ("SELECT COUNT(*) FROM payments WHERE done=0", ()),
            "shopping":  ("SELECT COUNT(*) FROM shopping_items WHERE done=0", ()),
            "habits":    ("SELECT COUNT(*) FROM habits WHERE active=1", ()),
            "impegni":   ("SELECT COUNT(*) FROM impegni WHERE date=?",
                          (today_iso,)),
        }
        for key, (sql, params) in badge_q.items():
            val = conn.execute(sql, params).fetchone()[0]
            if val > 0:
                counts[key] = val

        # Prossima scadenza
        row = conn.execute(
            "SELECT title, due_date FROM deadlines "
            "WHERE done=0 ORDER BY due_date LIMIT 1").fetchone()
        if row:
            days = (datetime.strptime(
                row["due_date"], "%Y-%m-%d").date()
                    - date.today()).days
            if days == 0:   label = f"Oggi — {row['title']}"
            elif days == 1: label = f"Domani — {row['title']}"
            elif days < 0:  label = f"Scaduta — {row['title']}"
            else:           label = f"{days}gg — {row['title']}"
            stats["next_deadline"] = label
        else:
            stats["next_deadline"] = "Nessuna scadenza"

        # Prossimo evento calendario
        ev_row = conn.execute(
            "SELECT title, date, start_h FROM calendar_events "
            "WHERE date >= ? ORDER BY date, start_h LIMIT 1",
            (today_iso,)).fetchone()
        if ev_row:
            stats["next_event"] = (
                f"{ev_row['date']}  —  {ev_row['title']}")
            events = [dict(ev_row)]
        else:
            stats["next_event"] = "Nessun evento"

        # Spese mese corrente
        month = datetime.now().strftime("%Y-%m")
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM payments "
            "WHERE strftime('%Y-%m', due_date)=? AND done=1",
            (month,)).fetchone()[0]
        stats["month_spending"] = (
            f"€ {total:,.2f}".replace(",", "."))

        conn.close()
    except Exception as e:
        print(f"[DATA] {e}")
    return counts, stats, events


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.configure(bg=BG_MAIN)
        load_fonts()

        # Icona app (Windows)
        import sys as _sys
        _ico = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "assets", "PersonalPlanner.ico")
        if _sys.platform == "win32" and os.path.exists(_ico):
            try:
                self.iconbitmap(_ico)
            except Exception:
                pass

        if WINDOW_SIZE == "maximized":
            self.after(0, lambda: self.state("zoomed"))
        else:
            w, h = WINDOW_SIZE.split("x")
            self.geometry(f"{w}x{h}+100+60")
        self.minsize(960, 620)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._sidebar = Sidebar(self, navigate_callback=self.navigate)
        self._sidebar.pack(side="left", fill="y")

        self._content = tk.Frame(self, bg=BG_MAIN)
        self._content.pack(side="left", fill="both", expand=True)

        self._current_view = None

        # Scroll globale (una sola volta)
        setup_mousewheel(self)

        # Carica meteo in background all'avvio
        self._weather_data = None
        self._load_weather()

        self.navigate("dashboard")

    def _load_weather(self):
        from core.weather import get_weather
        def _cb(data):
            self._weather_data = data
        get_weather(on_result=_cb)

    def navigate(self, section: str):
        if self._current_view:
            try:
                self._current_view.destroy()
            except Exception:
                pass

        self._sidebar.set_active(section)

        view_map = {
            "dashboard":  self._make_dashboard,
            "note":       lambda: NotesView(self._content),
            "diary":      lambda: DiaryView(self._content),
            "todo":       lambda: TodoView(self._content),
            "deadlines":  lambda: DeadlinesView(self._content),
            "payments":   lambda: PaymentsView(self._content),
            "shopping":   lambda: ShoppingView(self._content),
            "impegni":    lambda: ImpegniView(self._content),
            "calendario": lambda: CalendarioView(self._content),
            "exams":      lambda: ExamsView(self._content),
            "habits":     lambda: HabitsView(self._content),
            "books":      lambda: BooksView(self._content),
            "watchlist":  lambda: WatchlistView(self._content),
            "bookmarks":  lambda: BookmarksView(self._content),
            "stats":      lambda: StatsView(self._content),
            "settings":   lambda: SettingsView(self._content),
        }

        maker = view_map.get(section)
        view  = maker() if maker else PlaceholderView(
            self._content, section_key=section)
        view.pack(fill="both", expand=True)
        self._current_view = view

    def _make_dashboard(self):
        counts, stats, events = _get_dashboard_data()
        return DashboardView(
            self._content,
            navigate_callback=self.navigate,
            db_counts=counts,
            stats=stats,
            upcoming_events=events,
            weather=self._weather_data)

    def _on_close(self):
        try:
            if self._current_view:
                self._current_view.destroy()
        except Exception as e:
            print(f"[CLOSE] {e}")
        finally:
            self.quit()
            self.destroy()


def main():
    init_db()
    run_migrations()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
