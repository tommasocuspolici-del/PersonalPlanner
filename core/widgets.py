"""
Widget riutilizzabili — spaziatura generosa, bordi arrotondati via Canvas.
"""
from core.constants import (FONT_MAIN, TEXT_PRI, TEXT_SEC, TEXT_TER,
                             BORDER, BG_CARD, BG_MAIN,
                             PAD_MD, PAD_LG, FS_SM, FS_MD, FS_LG, FS_XL)

# ── Scroll manager ─────────────────────────────────────────────────────
_active_scroll_target = None

def register_scroll(canvas):
    global _active_scroll_target
    canvas.bind("<Enter>", lambda e: _set_active(canvas))
    canvas.bind("<Leave>", lambda e: _clear_active(canvas))

def _set_active(c):
    global _active_scroll_target
    _active_scroll_target = c

def _clear_active(c):
    global _active_scroll_target
    if _active_scroll_target is c:
        _active_scroll_target = None

def setup_mousewheel(root):
    def _wheel(e):
        global _active_scroll_target
        if _active_scroll_target:
            try:
                _active_scroll_target.yview_scroll(
                    -1*(e.delta//120), "units")
            except Exception:
                pass
    root.bind_all("<MouseWheel>", _wheel)

def make_scrollable(parent, bg=None):
    import tkinter as tk
    bg = bg or parent.cget("bg")
    canvas = tk.Canvas(parent, bg=bg, highlightthickness=0)
    sc = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sc.set)
    sc.pack(side="right", fill="y")
    canvas.pack(fill="both", expand=True)
    inner = tk.Frame(canvas, bg=bg)
    win = canvas.create_window((0,0), window=inner, anchor="nw")
    canvas.bind("<Configure>",
                lambda e: canvas.itemconfig(win, width=e.width))
    inner.bind("<Configure>",
               lambda e: canvas.configure(
                   scrollregion=canvas.bbox("all")))
    register_scroll(canvas)
    return canvas, inner

# ── Card arrotondata (simulata con Frame + bordo) ─────────────────────
def make_card(parent, bg=None, accent=None, bar=True, **kw):
    """
    Frame con bordo sottile e barra colorata sinistra opzionale.
    Restituisce il frame inner dove mettere i contenuti.
    """
    import tkinter as tk
    bg    = bg or BG_CARD
    outer = tk.Frame(parent, bg=BORDER, **kw)
    # 1px border simulato col bg del frame esterno
    wrap  = tk.Frame(outer, bg=bg)
    wrap.pack(fill="both", expand=True, padx=1, pady=1)

    if bar and accent:
        tk.Frame(wrap, bg=accent, width=5).pack(side="left", fill="y")

    inner = tk.Frame(wrap, bg=bg)
    inner.pack(side="left", fill="both", expand=True,
               padx=PAD_LG, pady=PAD_MD)
    return outer, inner

# ── SectionCard per dashboard ─────────────────────────────────────────
class SectionCard:
    def __new__(cls, parent, title, subtitle, icon,
                bg, accent, text_color,
                command=None, badge=None, **kw):
        import tkinter as tk

        outer = tk.Frame(parent, bg=BORDER, cursor="hand2", **kw)
        wrap  = tk.Frame(outer, bg=bg)
        wrap.pack(fill="both", expand=True, padx=1, pady=1)

        tk.Frame(wrap, bg=accent, width=6).pack(side="left", fill="y")

        inner = tk.Frame(wrap, bg=bg)
        inner.pack(side="left", fill="both", expand=True,
                   padx=PAD_LG, pady=PAD_MD)

        top = tk.Frame(inner, bg=bg)
        top.pack(fill="x")
        tk.Label(top, text=icon, font=(FONT_MAIN, 22),
                 bg=bg, fg=accent).pack(side="left")
        if badge is not None:
            tk.Label(top, text=str(badge),
                     font=(FONT_MAIN, 10, "bold"),
                     bg=accent, fg="white",
                     padx=8, pady=2).pack(side="right")

        tk.Label(inner, text=title,
                 font=(FONT_MAIN, FS_MD, "bold"),
                 bg=bg, fg=text_color, anchor="w").pack(
                 fill="x", pady=(8, 2))
        tk.Label(inner, text=subtitle,
                 font=(FONT_MAIN, FS_SM),
                 bg=bg, fg=text_color, anchor="w").pack(fill="x")

        def _click(e=None):
            if command: command()

        def _hover(entering):
            col = _shade(bg, -10) if entering else bg
            for w in [outer, wrap, inner, top] + \
                     inner.winfo_children() + top.winfo_children():
                try: w.config(bg=col)
                except Exception: pass

        for w in [outer, wrap, inner, top] + \
                 inner.winfo_children() + top.winfo_children():
            w.bind("<Button-1>", _click)
            w.bind("<Enter>", lambda e: _hover(True))
            w.bind("<Leave>", lambda e: _hover(False))

        return outer

def _shade(hex_color, delta):
    h = hex_color.lstrip("#")
    if len(h) != 6: return hex_color
    r = max(0, min(255, int(h[0:2],16)+delta))
    g = max(0, min(255, int(h[2:4],16)+delta))
    b = max(0, min(255, int(h[4:6],16)+delta))
    return f"#{r:02x}{g:02x}{b:02x}"

# ── Tipografia ─────────────────────────────────────────────────────────
class SectionLabel:
    def __new__(cls, parent, text, **kw):
        import tkinter as tk
        return tk.Label(parent, text=text.upper(),
                        font=(FONT_MAIN, FS_SM, "bold"),
                        fg=TEXT_TER, bg=parent.cget("bg"),
                        anchor="w", **kw)

class Divider:
    def __new__(cls, parent, **kw):
        import tkinter as tk
        return tk.Frame(parent, height=1, bg=BORDER, **kw)

def header_bar(parent, text, accent, icon=""):
    """Barra header colorata standard per ogni modulo."""
    import tkinter as tk
    bar = tk.Frame(parent, bg=accent)
    bar.pack(fill="x")
    tk.Label(bar, text=f"{icon}  {text}" if icon else text,
             font=(FONT_MAIN, FS_XL, "bold"),
             fg="white", bg=accent,
             padx=PAD_LG, pady=PAD_MD).pack(side="left")
    return bar

def entry_field(parent, var, label=None, bg=None, width=None, show=None):
    """Entry stilizzata con label opzionale."""
    import tkinter as tk
    bg = bg or BG_CARD
    frame = tk.Frame(parent, bg=bg)
    if label:
        tk.Label(frame, text=label, font=(FONT_MAIN, FS_SM),
                 fg=TEXT_TER, bg=bg).pack(anchor="w")
    kw = dict(textvariable=var, font=(FONT_MAIN, FS_MD),
              fg=TEXT_PRI, bg="#F8F7F4", relief="flat",
              highlightbackground=BORDER, highlightthickness=1,
              padx=PAD_MD)
    if width: kw["width"] = width
    if show:  kw["show"]  = show
    e = tk.Entry(frame, **kw)
    e.pack(fill="x" if not width else None,
           anchor="w", ipady=8)
    return frame, e

def action_button(parent, text, command, bg_color, fg_color="white",
                  padx=20, pady=10):
    """Bottone azione primario con padding generoso."""
    import tkinter as tk
    return tk.Button(parent, text=text, command=command,
                     font=(FONT_MAIN, FS_MD, "bold"),
                     bg=bg_color, fg=fg_color,
                     relief="flat", cursor="hand2",
                     padx=padx, pady=pady,
                     activebackground=_shade(bg_color, -15),
                     activeforeground=fg_color)

def ghost_button(parent, text, command, color):
    """Bottone secondario (outline style)."""
    import tkinter as tk
    return tk.Button(parent, text=text, command=command,
                     font=(FONT_MAIN, FS_SM),
                     bg=BG_CARD, fg=color,
                     relief="flat", cursor="hand2",
                     padx=14, pady=7,
                     highlightbackground=color,
                     highlightthickness=1,
                     activebackground=_shade(BG_CARD, -5),
                     activeforeground=color)
