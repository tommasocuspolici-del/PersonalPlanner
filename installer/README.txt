PersonalPlanner v1.2 — Guida rapida installazione
==================================================

INSTALLAZIONE
-------------
1. Estrai PersonalPlanner_v1.2.zip dove preferisci
   (Desktop, chiavetta USB, cartella Documenti)
2. Apri la cartella  installer/
3. Doppio clic su    install.bat
4. Se compare l'avviso SmartScreen:
   clic "Ulteriori informazioni" → "Esegui comunque"
5. Segui le istruzioni a schermo (3-5 minuti)

Al termine trovi l'icona PersonalPlanner sul Desktop.

COSA FA L'INSTALLER
-------------------
✓ Rileva architettura PC (x64 / ARM64 / x86)
✓ Scarica Python embedded (isolato, non interferisce
  con Python già installato)
✓ Installa tutte le dipendenze Python
✓ Configura avvio automatico con Windows
✓ Crea collegamento Desktop con icona

TRASPORTABILITÀ USB
-------------------
Copia l'intera cartella su chiavetta USB.
Su un altro PC: riesegui install.bat.
I dati utente vengono conservati durante aggiornamenti.

DOVE SONO I DATI
----------------
%LOCALAPPDATA%\PersonalPlanner\data\
  personalplanner.db   ← database principale
  reading_files\       ← file letture caricati

DISINSTALLAZIONE
----------------
Apri  installer/uninstall.bat
Digita  SI  quando richiesto.
Rimuove tutto senza lasciare tracce.

GUIDA COMPLETA
--------------
Vedi  PersonalPlanner_GuidaUtente.pdf
(incluso nel pacchetto ZIP)

SEZIONI DISPONIBILI
-------------------
📝 Note del giorno      📖 Diario (PIN)
✅ To-do list           ⏰ Scadenze
💳 Pagamenti            🛒 Lista spesa
📅 Impegni              🗓 Calendario
📊 Registro esami       🔁 Abitudini
📈 Statistiche          📚 Letture
🎬 Watchlist            🔗 Segnalibri
⚙️  Impostazioni

VERSIONE
--------
v1.2 — build finale Sessione 5
Python 3.12 embedded · SQLite locale · Font Poppins
