import os

APP_NAME    = "PersonalPlanner"
USER_NAME   = "Tommaso"
WINDOW_SIZE = "maximized"
DB_PATH     = "data/personalplanner.db"

# Font
FONTS_DIR     = os.path.join("assets", "fonts")
FONT_REGULAR  = os.path.join(FONTS_DIR, "Poppins-Regular.ttf")
FONT_MEDIUM   = os.path.join(FONTS_DIR, "Poppins-Medium.ttf")
FONT_SEMIBOLD = os.path.join(FONTS_DIR, "Poppins-SemiBold.ttf")
FONT_MAIN     = "Poppins"
FONT_FALLBACK = "Segoe UI"

# Palette Vivido
COLORS = {
    "note":      {"bg": "#EEEDFE", "accent": "#534AB7", "text": "#3C3489"},
    "diary":     {"bg": "#E1F5EE", "accent": "#0F6E56", "text": "#085041"},
    "todo":      {"bg": "#FAECE7", "accent": "#D85A30", "text": "#712B13"},
    "deadlines": {"bg": "#E6F1FB", "accent": "#185FA5", "text": "#0C447C"},
    "payments":  {"bg": "#FAEEDA", "accent": "#BA7517", "text": "#633806"},
    "shopping":  {"bg": "#FBEAF0", "accent": "#993556", "text": "#72243E"},
    "impegni":   {"bg": "#EAF3DE", "accent": "#3B6D11", "text": "#27500A"},
    "calendario":{"bg": "#E6F1FB", "accent": "#185FA5", "text": "#0C447C"},
    "exams":     {"bg": "#EEEDFE", "accent": "#7F77DD", "text": "#3C3489"},
    "habits":    {"bg": "#E1F5EE", "accent": "#1D9E75", "text": "#085041"},
    "stats":     {"bg": "#FAEEDA", "accent": "#EF9F27", "text": "#633806"},
    "books":     {"bg": "#FAECE7", "accent": "#D85A30", "text": "#712B13"},
    "watchlist": {"bg": "#E6F1FB", "accent": "#378ADD", "text": "#0C447C"},
    "bookmarks": {"bg": "#FBEAF0", "accent": "#D4537E", "text": "#72243E"},
    "settings":  {"bg": "#F4F3EE", "accent": "#5F5E5A", "text": "#2C2C2A"},
}

TYPE_COLORS = {
    "Studio":   "#534AB7",
    "Lavoro":   "#0F6E56",
    "Personale":"#D85A30",
    "Altro":    "#BA7517",
}

# UI neutri
BG_MAIN      = "#F7F6F3"
BG_SIDEBAR   = "#FFFFFF"
BG_STATSBAR  = "#FFFFFF"
BG_CARD      = "#FFFFFF"
TEXT_PRI     = "#1A1A18"
TEXT_SEC     = "#6B6B67"
TEXT_TER     = "#A0A09C"
BORDER       = "#E4E3DC"
RADIUS       = 16   # border-radius in pixel (usato dove supportato)

# Spaziatura standard
PAD_SM  = 8
PAD_MD  = 16
PAD_LG  = 24
PAD_XL  = 32

# Font sizes
FS_XS   = 9
FS_SM   = 10
FS_MD   = 11
FS_LG   = 13
FS_XL   = 16
FS_XXL  = 20

IMPEGNO_TYPES   = ["Studio", "Lavoro", "Personale", "Altro"]
BOOK_CATEGORIES = ["Saggistica", "Narrativa", "Tecnico/Accademico",
                   "Articoli & Blog", "Manuali", "Altro"]
