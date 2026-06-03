"""
Sincronizzazione iCloud via CalDAV.
Gestisce sia il Calendario che i Promemoria (Reminders).
Usa keyring per salvare le credenziali in modo sicuro.
"""
import threading
from datetime import datetime, timezone
from core.database import get_conn, setting_get, setting_set

try:
    import caldav
    import keyring
    CALDAV_AVAILABLE = True
except ImportError:
    CALDAV_AVAILABLE = False


ICLOUD_CALDAV_URL = "https://caldav.icloud.com"
KEYRING_SERVICE   = "PersonalPlanner_iCloud"


def _get_credentials():
    apple_id = setting_get("icloud_apple_id")
    if not apple_id:
        return None, None
    try:
        password = keyring.get_password(KEYRING_SERVICE, apple_id)
    except Exception:
        password = setting_get("icloud_app_password_fallback")
    return apple_id, password


def save_credentials(apple_id: str, app_password: str):
    """Salva Apple ID e app-specific password in modo sicuro."""
    setting_set("icloud_apple_id", apple_id)
    try:
        keyring.set_password(KEYRING_SERVICE, apple_id, app_password)
    except Exception:
        # Fallback: salva nel DB (meno sicuro ma funziona ovunque)
        setting_set("icloud_app_password_fallback", app_password)
    setting_set("icloud_configured", "1")


def clear_credentials():
    apple_id = setting_get("icloud_apple_id")
    if apple_id:
        try:
            keyring.delete_password(KEYRING_SERVICE, apple_id)
        except Exception:
            pass
    setting_set("icloud_apple_id", "")
    setting_set("icloud_app_password_fallback", "")
    setting_set("icloud_configured", "0")


def test_connection() -> tuple:
    """
    Testa la connessione iCloud.
    Restituisce (successo: bool, messaggio: str).
    """
    if not CALDAV_AVAILABLE:
        return False, "Libreria caldav non installata."

    apple_id, password = _get_credentials()
    if not apple_id or not password:
        return False, "Credenziali non configurate."

    try:
        client  = caldav.DAVClient(
            url=ICLOUD_CALDAV_URL,
            username=apple_id,
            password=password)
        principal = client.principal()
        cals      = principal.calendars()
        return True, f"Connesso — {len(cals)} calendari trovati."
    except Exception as e:
        return False, f"Errore: {str(e)[:80]}"


def sync_calendars_to_db(on_done=None):
    """
    Scarica eventi dal Calendario iCloud e li salva nel DB locale.
    Eseguito in un thread separato per non bloccare la UI.
    """
    def _run():
        if not CALDAV_AVAILABLE:
            if on_done: on_done(False, "caldav non disponibile.")
            return

        apple_id, password = _get_credentials()
        if not apple_id or not password:
            if on_done: on_done(False, "Credenziali mancanti.")
            return

        try:
            client    = caldav.DAVClient(
                url=ICLOUD_CALDAV_URL,
                username=apple_id,
                password=password)
            principal = client.principal()
            cals      = principal.calendars()

            conn   = get_conn()
            count  = 0
            from datetime import date, timedelta
            start  = date.today()
            end    = start + timedelta(days=90)   # prossimi 3 mesi

            for cal in cals:
                try:
                    events = cal.date_search(start=start, end=end)
                    for ev in events:
                        comp = ev.vobject_instance.vevent
                        uid  = str(comp.uid.value)
                        title = str(comp.summary.value)
                        dt_start = comp.dtstart.value

                        # Normalizza a date string
                        if hasattr(dt_start, "date"):
                            d_str = dt_start.date().isoformat()
                            h_str = dt_start.strftime("%H:%M")
                        else:
                            d_str = dt_start.isoformat()
                            h_str = ""

                        loc = ""
                        try:
                            loc = str(comp.location.value)
                        except Exception:
                            pass

                        conn.execute(
                            "INSERT INTO calendar_events"
                            "(title,date,start_h,icloud_uid,location)"
                            " VALUES(?,?,?,?,?)"
                            " ON CONFLICT(icloud_uid) DO UPDATE SET"
                            " title=excluded.title,"
                            " date=excluded.date,"
                            " start_h=excluded.start_h,"
                            " location=excluded.location",
                            (title, d_str, h_str, uid, loc))
                        count += 1
                except Exception:
                    pass

            conn.commit()
            conn.close()
            setting_set("icloud_last_sync",
                        datetime.now().strftime("%Y-%m-%d %H:%M"))
            if on_done:
                on_done(True, f"Sincronizzati {count} eventi.")
        except Exception as e:
            if on_done:
                on_done(False, f"Errore sync: {str(e)[:80]}")

    threading.Thread(target=_run, daemon=True).start()


def sync_reminders_to_db(on_done=None):
    """
    Scarica i Promemoria iCloud (lista Reminders via CalDAV VTODO)
    e li importa come todo nel DB locale.
    """
    def _run():
        if not CALDAV_AVAILABLE:
            if on_done: on_done(False, "caldav non disponibile.")
            return

        apple_id, password = _get_credentials()
        if not apple_id or not password:
            if on_done: on_done(False, "Credenziali mancanti.")
            return

        try:
            client    = caldav.DAVClient(
                url=ICLOUD_CALDAV_URL,
                username=apple_id,
                password=password)
            principal = client.principal()

            # I promemoria sono in calendari di tipo VTODO
            conn  = get_conn()
            count = 0
            for cal in principal.calendars():
                try:
                    todos = cal.todos()
                    for t in todos:
                        comp  = t.vobject_instance.vtodo
                        title = str(comp.summary.value)
                        done  = (str(getattr(comp, "status",
                                             type("", (), {"value": ""})()
                                             ).value).upper()
                                 == "COMPLETED")
                        due   = None
                        try:
                            due = comp.due.value.date().isoformat()
                        except Exception:
                            pass

                        # Evita duplicati per titolo
                        exists = conn.execute(
                            "SELECT id FROM todos WHERE title=?",
                            (title,)).fetchone()
                        if not exists:
                            conn.execute(
                                "INSERT INTO todos(title,done,due_date)"
                                " VALUES(?,?,?)",
                                (title, 1 if done else 0, due))
                            count += 1
                except Exception:
                    pass

            conn.commit()
            conn.close()
            if on_done:
                on_done(True,
                        f"Importati {count} promemoria.")
        except Exception as e:
            if on_done:
                on_done(False, f"Errore: {str(e)[:80]}")

    threading.Thread(target=_run, daemon=True).start()
