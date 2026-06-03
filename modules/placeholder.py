import tkinter as tk
from core.constants import BG_MAIN, TEXT_PRI, TEXT_SEC, FONT_MAIN, COLORS


class PlaceholderView(tk.Frame):
    """Vista temporanea per sezioni in arrivo nelle prossime sessioni."""

    def __init__(self, parent, section_key, **kwargs):
        super().__init__(parent, bg=BG_MAIN, **kwargs)
        c = COLORS.get(section_key, {"accent": "#888", "bg": BG_MAIN})

        inner = tk.Frame(self, bg=BG_MAIN)
        inner.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(inner, text=c.get("icon", "🔧") if False else "🔨",
                 font=(FONT_MAIN, 48), bg=BG_MAIN).pack()
        tk.Label(inner, text=f"Sezione in costruzione",
                 font=(FONT_MAIN, 18, "bold"), fg=TEXT_PRI,
                 bg=BG_MAIN).pack(pady=(12, 4))
        tk.Label(inner, text=f"Verrà completata nelle prossime sessioni.",
                 font=(FONT_MAIN, 11), fg=TEXT_SEC, bg=BG_MAIN).pack()

        bar = tk.Frame(inner, height=4, width=120,
                       bg=c["accent"])
        bar.pack(pady=12)
