"""
Registra Poppins in tkinter usando pyglet o tkinter font loader.
Fallback silenzioso a Segoe UI se i file TTF non sono trovati.
"""
import os
import sys
from core.constants import FONT_REGULAR, FONT_MEDIUM, FONT_SEMIBOLD, FONT_FALLBACK


def load_fonts():
    """
    Tenta di caricare Poppins via pyglet (metodo più robusto su Windows).
    Se pyglet non è disponibile, usa il fallback di sistema.
    Restituisce il nome font da usare in tkinter.
    """
    # Prima verifica che i file esistano
    files = [FONT_REGULAR, FONT_MEDIUM, FONT_SEMIBOLD]
    if not all(os.path.exists(f) for f in files):
        print(f"[FONT] File Poppins non trovati, uso {FONT_FALLBACK}")
        return FONT_FALLBACK

    # Su Windows, tkinter può caricare TTF tramite il registro GDI
    # Il metodo più affidabile cross-platform è pyglet
    try:
        import pyglet
        pyglet.font.add_file(FONT_REGULAR)
        pyglet.font.add_file(FONT_MEDIUM)
        pyglet.font.add_file(FONT_SEMIBOLD)
        print("[FONT] Poppins caricato via pyglet")
        return "Poppins"
    except ImportError:
        pass

    # Fallback: registra il font tramite ctypes (solo Windows)
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            gdi = ctypes.windll.gdi32
            for f in files:
                abs_path = os.path.abspath(f)
                result = gdi.AddFontResourceExW(abs_path, 0x10, 0)
                if result == 0:
                    print(f"[FONT] Impossibile caricare {f} via GDI")
            print("[FONT] Poppins registrato via GDI (Windows)")
            return "Poppins"
        except Exception as e:
            print(f"[FONT] GDI fallito: {e}")

    print(f"[FONT] Uso font di sistema: {FONT_FALLBACK}")
    return FONT_FALLBACK
