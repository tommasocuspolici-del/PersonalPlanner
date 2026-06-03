"""
Impostazioni — iCloud, Meteo, PIN diario, backup dati.
"""
import tkinter as tk
from tkinter import messagebox, filedialog
import shutil, os, threading
from core.constants import (BG_MAIN, BG_SIDEBAR, TEXT_PRI, TEXT_SEC,
                             TEXT_TER, FONT_MAIN, COLORS, BORDER_LIGHT)
from core.database import get_conn, setting_get, setting_set

C = COLORS["settings"]


def _section(parent, title, icon):
    """Frame sezione con titolo."""
    outer = tk.Frame(parent, bg=BG_MAIN)
    outer.pack(fill="x", padx=24, pady=(18, 0))
    tk.Label(outer, text=f"{icon}  {title}",
             font=(FONT_MAIN, 11, "bold"),
             fg=TEXT_PRI, bg=BG_MAIN).pack(anchor="w", pady=(0, 10))
    card = tk.Frame(outer, bg=BG_SIDEBAR,
                    highlightbackground=BORDER_LIGHT,
                    highlightthickness=1)
    card.pack(fill="x")
    return card


def _row(parent, label, widget_builder):
    """Riga label + widget dentro una card."""
    row = tk.Frame(parent, bg=BG_SIDEBAR)
    row.pack(fill="x", padx=16, pady=8)
    tk.Label(row, text=label, font=(FONT_MAIN, 10),
             fg=TEXT_SEC, bg=BG_SIDEBAR,
             width=26, anchor="w").pack(side="left")
    widget_builder(row)
    tk.Frame(parent, height=1, bg=BORDER_LIGHT).pack(fill="x", padx=16)
    return row


class SettingsView(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_MAIN, **kw)
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["accent"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="⚙️  Impostazioni",
                 font=(FONT_MAIN, 14, "bold"),
                 fg="white", bg=C["accent"],
                 padx=20, pady=12).pack(side="left")

        # Scrollable body
        canvas = tk.Canvas(self, bg=BG_MAIN, highlightthickness=0)
        sc = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sc.set)
        sc.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        body = tk.Frame(canvas, bg=BG_MAIN)
        win  = canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        body.bind("<Configure>",
                  lambda e: canvas.configure(
                      scrollregion=canvas.bbox("all")))
        from core.widgets import register_scroll
        register_scroll(canvas)

        self._body = body
        self._build_icloud_section()
        self._build_weather_section()
        self._build_diary_section()
        self._build_backup_section()
        self._build_about_section()

        # Padding fondo
        tk.Frame(body, height=30, bg=BG_MAIN).pack()

    # ── iCloud ────────────────────────────────────────────────────────
    def _build_icloud_section(self):
        card = _section(self._body, "Integrazione iCloud", "☁️")

        # Status
        is_cfg = setting_get("icloud_configured", "0") == "1"
        apple_id = setting_get("icloud_apple_id", "")
        last_sync = setting_get("icloud_last_sync", "Mai")

        status_row = tk.Frame(card, bg=BG_SIDEBAR)
        status_row.pack(fill="x", padx=16, pady=(12, 4))
        dot_color = "#0F6E56" if is_cfg else "#D85A30"
        tk.Label(status_row, text="●",
                 font=(FONT_MAIN, 12), fg=dot_color,
                 bg=BG_SIDEBAR).pack(side="left")
        self._icloud_status = tk.Label(
            status_row,
            text=f"Connesso come {apple_id}" if is_cfg
            else "Non configurato",
            font=(FONT_MAIN, 10), fg=TEXT_PRI,
            bg=BG_SIDEBAR)
        self._icloud_status.pack(side="left", padx=12)
        tk.Label(status_row,
                 text=f"Ultima sync: {last_sync}",
                 font=(FONT_MAIN, 10), fg=TEXT_TER,
                 bg=BG_SIDEBAR).pack(side="right")

        tk.Frame(card, height=1, bg=BORDER_LIGHT).pack(
            fill="x", padx=16)

        # Apple ID
        def _build_apple_id(parent):
            self._apple_id_var = tk.StringVar(value=apple_id)
            tk.Entry(parent, textvariable=self._apple_id_var,
                     font=(FONT_MAIN, 10), fg=TEXT_PRI,
                     bg="#F8F8F6", relief="flat",
                     highlightbackground=BORDER_LIGHT,
                     highlightthickness=1, padx=12,
                     width=28).pack(side="left", ipady=8)

        _row(card, "Apple ID (email)", _build_apple_id)

        # App-specific password
        def _build_pwd(parent):
            self._icloud_pwd_var = tk.StringVar()
            tk.Entry(parent, textvariable=self._icloud_pwd_var,
                     show="●",
                     font=(FONT_MAIN, 10), fg=TEXT_PRI,
                     bg="#F8F8F6", relief="flat",
                     highlightbackground=BORDER_LIGHT,
                     highlightthickness=1, padx=12,
                     width=28).pack(side="left", ipady=8)
            tk.Label(parent,
                     text="App-specific password da appleid.apple.com",
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_SIDEBAR).pack(side="left", padx=12)

        _row(card, "Password app", _build_pwd)

        # Bottoni azione
        btn_row = tk.Frame(card, bg=BG_SIDEBAR)
        btn_row.pack(fill="x", padx=16, pady=12)

        self._icloud_msg = tk.Label(btn_row, text="",
                                    font=(FONT_MAIN, 10),
                                    fg=TEXT_TER, bg=BG_SIDEBAR)
        self._icloud_msg.pack(side="left")

        tk.Button(btn_row, text="Scollega",
                  font=(FONT_MAIN, 10), fg="#D85A30",
                  bg=BG_SIDEBAR, relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._icloud_disconnect).pack(
                  side="right", padx=6)

        tk.Button(btn_row, text="↻ Sincronizza ora",
                  font=(FONT_MAIN, 10),
                  bg=COLORS["calendario"]["bg"],
                  fg=COLORS["calendario"]["accent"],
                  relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._icloud_sync).pack(side="right", padx=6)

        tk.Button(btn_row, text="✓ Salva e testa",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=COLORS["calendario"]["accent"],
                  fg="white", relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._icloud_save).pack(side="right")

    def _icloud_save(self):
        apple_id = self._apple_id_var.get().strip()
        password = self._icloud_pwd_var.get().strip()
        if not apple_id or not password:
            self._icloud_msg.config(
                text="Inserisci Apple ID e password.",
                fg="#D85A30")
            return
        self._icloud_msg.config(
            text="Salvataggio e test in corso…", fg=TEXT_TER)
        self.update()

        from core.icloud_sync import save_credentials, test_connection
        save_credentials(apple_id, password)
        ok, msg = test_connection()

        if ok:
            self._icloud_msg.config(
                text=f"✓ {msg}", fg="#0F6E56")
            self._icloud_status.config(
                text=f"Connesso come {apple_id}")
        else:
            self._icloud_msg.config(
                text=f"✗ {msg}", fg="#D85A30")

    def _icloud_sync(self):
        self._icloud_msg.config(
            text="Sincronizzazione in corso…", fg=TEXT_TER)
        self.update()

        from core.icloud_sync import (sync_calendars_to_db,
                                      sync_reminders_to_db)

        results = []

        def _cb_cal(ok, msg):
            results.append(("Calendario", ok, msg))
            if len(results) == 2:
                self._on_sync_done(results)

        def _cb_rem(ok, msg):
            results.append(("Promemoria", ok, msg))
            if len(results) == 2:
                self._on_sync_done(results)

        sync_calendars_to_db(on_done=_cb_cal)
        sync_reminders_to_db(on_done=_cb_rem)

    def _on_sync_done(self, results):
        msgs = []
        for name, ok, msg in results:
            icon = "✓" if ok else "✗"
            msgs.append(f"{icon} {name}: {msg}")
        self._icloud_msg.config(
            text="  |  ".join(msgs),
            fg="#0F6E56" if all(r[1] for r in results)
            else "#D85A30")

    def _icloud_disconnect(self):
        if not messagebox.askyesno(
                "Scollega iCloud",
                "Rimuovere le credenziali iCloud?",
                parent=self):
            return
        from core.icloud_sync import clear_credentials
        clear_credentials()
        self._icloud_status.config(text="Non configurato")
        self._icloud_msg.config(
            text="Credenziali rimosse.", fg=TEXT_TER)

    # ── Meteo ─────────────────────────────────────────────────────────
    def _build_weather_section(self):
        card = _section(self._body, "Meteo (OpenWeatherMap)", "🌤")

        api_key = setting_get("weather_api_key", "")
        city    = setting_get("weather_city", "")

        def _build_key(parent):
            self._weather_key_var = tk.StringVar(value=api_key)
            tk.Entry(parent, textvariable=self._weather_key_var,
                     font=(FONT_MAIN, 10), fg=TEXT_PRI,
                     bg="#F8F8F6", relief="flat",
                     highlightbackground=BORDER_LIGHT,
                     highlightthickness=1, padx=12,
                     width=36).pack(side="left", ipady=8)

        _row(card, "API Key (gratuita su openweathermap.org)",
             _build_key)

        def _build_city(parent):
            self._weather_city_var = tk.StringVar(value=city)
            tk.Entry(parent, textvariable=self._weather_city_var,
                     font=(FONT_MAIN, 10), fg=TEXT_PRI,
                     bg="#F8F8F6", relief="flat",
                     highlightbackground=BORDER_LIGHT,
                     highlightthickness=1, padx=12,
                     width=22).pack(side="left", ipady=8)
            tk.Label(parent,
                     text="Es: Roma, Milano, Torino",
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_SIDEBAR).pack(side="left", padx=12)

        _row(card, "Città", _build_city)

        btn_row = tk.Frame(card, bg=BG_SIDEBAR)
        btn_row.pack(fill="x", padx=16, pady=12)

        self._weather_msg = tk.Label(btn_row, text="",
                                     font=(FONT_MAIN, 10),
                                     fg=TEXT_TER, bg=BG_SIDEBAR)
        self._weather_msg.pack(side="left")

        tk.Button(btn_row, text="✓ Salva e testa",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=COLORS["deadlines"]["accent"],
                  fg="white", relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._weather_save).pack(side="right")

    def _weather_save(self):
        key  = self._weather_key_var.get().strip()
        city = self._weather_city_var.get().strip()
        if not key or not city:
            self._weather_msg.config(
                text="API Key e città sono obbligatorie.",
                fg="#D85A30")
            return
        setting_set("weather_api_key", key)
        setting_set("weather_city", city)
        # Forza refresh cache
        setting_set("weather_cache_time", "")
        self._weather_msg.config(
            text="Test in corso…", fg=TEXT_TER)
        self.update()

        from core.weather import get_weather

        def _cb(data):
            if data:
                self._weather_msg.config(
                    text=f"✓ {data['icon']} {data['city']}: "
                         f"{data['temp']}, {data['desc']}",
                    fg="#0F6E56")
            else:
                self._weather_msg.config(
                    text="✗ Errore. Controlla API key e città.",
                    fg="#D85A30")

        get_weather(on_result=_cb)

    # ── Diario / PIN ──────────────────────────────────────────────────
    def _build_diary_section(self):
        card = _section(self._body, "Diario personale", "📖")

        has_pin = setting_get("diary_pin_hash") is not None

        status_row = tk.Frame(card, bg=BG_SIDEBAR)
        status_row.pack(fill="x", padx=16, pady=12)
        tk.Label(status_row,
                 text="PIN attivo" if has_pin else "Nessun PIN impostato",
                 font=(FONT_MAIN, 10),
                 fg="#0F6E56" if has_pin else TEXT_TER,
                 bg=BG_SIDEBAR).pack(side="left")

        def _reset_pin():
            if messagebox.askyesno(
                    "Reset PIN",
                    "Reimpostare il PIN del diario?\n"
                    "Alla prossima apertura ti verrà chiesto "
                    "di crearne uno nuovo.",
                    parent=self):
                setting_set("diary_pin_hash", None)
                messagebox.showinfo(
                    "PIN rimosso",
                    "PIN eliminato. Verrà richiesto alla "
                    "prossima apertura del diario.",
                    parent=self)

        tk.Button(status_row, text="Reimposta PIN",
                  font=(FONT_MAIN, 10),
                  bg=C["bg"], fg=C["accent"],
                  relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=_reset_pin).pack(side="right")

    # ── Backup ────────────────────────────────────────────────────────
    def _build_backup_section(self):
        card = _section(self._body, "Backup dati", "💾")

        btn_row = tk.Frame(card, bg=BG_SIDEBAR)
        btn_row.pack(fill="x", padx=16, pady=12)

        self._backup_msg = tk.Label(btn_row, text="",
                                    font=(FONT_MAIN, 10),
                                    fg=TEXT_TER, bg=BG_SIDEBAR)
        self._backup_msg.pack(side="left")

        tk.Button(btn_row, text="📂 Esporta backup",
                  font=(FONT_MAIN, 10, "bold"),
                  bg=COLORS["habits"]["accent"],
                  fg="white", relief="flat", cursor="hand2",
                  padx=10, pady=8,
                  command=self._do_backup).pack(side="right")

    def _do_backup(self):
        from core.constants import DB_PATH
        dest = filedialog.asksaveasfilename(
            parent=self,
            title="Salva backup database",
            defaultextension=".db",
            filetypes=[("Database SQLite", "*.db"),
                       ("Tutti i file", "*.*")],
            initialfile="PersonalPlanner_backup.db")
        if not dest:
            return
        try:
            shutil.copy2(DB_PATH, dest)
            self._backup_msg.config(
                text=f"✓ Backup salvato in {os.path.basename(dest)}",
                fg="#0F6E56")
        except Exception as e:
            self._backup_msg.config(
                text=f"✗ Errore: {e}",
                fg="#D85A30")

    # ── About ─────────────────────────────────────────────────────────
    def _build_about_section(self):
        card = _section(self._body, "Informazioni", "ℹ️")
        info = tk.Frame(card, bg=BG_SIDEBAR)
        info.pack(fill="x", padx=16, pady=12)
        for line in [
            ("Versione",    "1.1 — Sessione 4"),
            ("Sviluppato",  "con Python + tkinter"),
            ("Font",        "Poppins (Google Fonts)"),
            ("Database",    "SQLite locale — nessun cloud"),
        ]:
            row = tk.Frame(info, bg=BG_SIDEBAR)
            row.pack(fill="x", pady=6)
            tk.Label(row, text=line[0],
                     font=(FONT_MAIN, 10), fg=TEXT_TER,
                     bg=BG_SIDEBAR, width=16,
                     anchor="w").pack(side="left")
            tk.Label(row, text=line[1],
                     font=(FONT_MAIN, 10), fg=TEXT_PRI,
                     bg=BG_SIDEBAR,
                     anchor="w").pack(side="left")
