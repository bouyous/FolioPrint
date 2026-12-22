<p align="center">
  <img src="assets/icon.png" alt="FolioPrint Logo" width="96" />
</p>

<h1 align="center">FolioPrint</h1>

<p align="center">
  <strong>Batch PDF Reader &amp; Printer for Windows, macOS &amp; Linux</strong><br />
  <em>Lecteur et imprimante PDF par lot multiplateforme — sans doublons, sans limite de 15 fichiers.</em>
</p>

<p align="center">
  <a href="https://github.com/bouyous/FolioPrint/releases/latest">
    <img src="https://img.shields.io/github/v/release/bouyous/FolioPrint?style=flat-square&color=2563eb&label=Download" alt="Latest Release" />
  </a>
  <a href="https://github.com/bouyous/FolioPrint/actions/workflows/build.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/bouyous/FolioPrint/build.yml?style=flat-square&label=Build" alt="Build Status" />
  </a>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-0f172a?style=flat-square" alt="Platforms" />
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/bouyous/FolioPrint?style=flat-square&color=16a34a" alt="MIT License" />
  </a>
</p>

<p align="center">
  <img src="assets/screenshot.png" alt="FolioPrint Screenshot" width="900" />
</p>

---

## Français

### Pourquoi FolioPrint ?

Sous Windows, l'option **« Imprimer »** du clic droit disparaît dès que vous sélectionnez plus de **15 fichiers** (ou lorsque Microsoft Edge est votre lecteur PDF par défaut). Lorsque vous avez 37 fiches de paie ou des dizaines de factures à imprimer, devoir les ouvrir une par une fait perdre du temps et expose au risque d'imprimer des doublons.

**FolioPrint** règle ce problème simplement : glissez-déposez tous vos PDF (ou un dossier complet), vérifiez-les dans la visionneuse intégrée et cliquez sur **Imprimer tout**.

### Fonctionnalités clés
- **Glisser-déposer illimité** : déposez 10, 37 ou 200 fichiers PDF (ou un dossier entier) d'un seul coup.
- **Anti-doublons intelligent (SHA-256)** : ignore automatiquement les fichiers déjà présents **et** les copies au contenu identique même si le nom diffère (ex. `paie.pdf` et `paie (1).pdf`).
- **Recto-verso par document (`1 travail par fichier`)** : activé par défaut pour garantir que deux documents différents (ex. décembre et janvier) ne soient **jamais** imprimés l'un au dos de l'autre.
- **Protection contre la double impression** : suit le statut de chaque document (`En attente`, `Imprimé ✓`) et vous avertit avant toute réimpression.
- **Lecteur PDF intégré** : prévisualisation rapide, navigation page par page et zoom (`Ctrl + Molette`).
- **Impression directe système** : communique directement avec le spouleur natif (WinSpool sur Windows, CUPS sur macOS & Linux) — aucun lecteur PDF tiers requis.

### Téléchargement & Installation
- **Windows** : téléchargez [`FolioPrint.exe`](https://github.com/bouyous/FolioPrint/releases/latest) et double-cliquez dessus (aucune installation requise).
- **macOS & Linux** : téléchargez le binaire sur la page [Releases](https://github.com/bouyous/FolioPrint/releases/latest), ou lancez depuis les sources :
  ```bash
  git clone https://github.com/bouyous/FolioPrint.git
  cd FolioPrint
  chmod +x launch.sh
  ./launch.sh
  ```

---

## English

### Why FolioPrint?

On Windows, File Explorer hides the right-click **Print** option whenever more than **15 files** are selected (or when Microsoft Edge is the default PDF handler). Printing dozens of payslips, invoices, or reports one by one is tedious and error-prone.

**FolioPrint** is a lightweight, open-source desktop app for **Windows, macOS, and Linux** that lets you drag & drop all your PDFs at once, preview them, automatically skip duplicates, and print everything in one click.

### Key Features
- **Drag & Drop Batch Queue** — Drop individual PDFs or entire folders (naturally sorted `1, 2, …, 10`).
- **Content-Based Duplicate Detection (SHA-256)** — Automatically skips identical files even if renamed (e.g. `payslip.pdf` and `payslip (1).pdf`).
- **Per-Document Duplex Safety ("1 job per file")** — Sends each PDF as its own print job by default so two separate documents never end up printed back-to-back on the same sheet.
- **Double-Print Guard** — Tracks printed status (`Imprimé ✓`) and prompts before re-printing already-printed files.
- **Built-in PDF Reader** — Inspect pages and zoom (`Ctrl + Wheel`) before sending to the printer.
- **Zero External PDF Dependencies** — Powered by PySide6 (`QtPrintSupport`) and PyMuPDF, talking directly to Windows WinSpool and macOS/Linux CUPS.

### Download & Run
- **Prebuilt binaries**: Download from [GitHub Releases](https://github.com/bouyous/FolioPrint/releases/latest) (`FolioPrint.exe`, `FolioPrint-macOS.zip`, `FolioPrint` for Linux).
- **From source (Windows / macOS / Linux)**:
  ```bash
  git clone https://github.com/bouyous/FolioPrint.git
  cd FolioPrint
  python -m venv .venv
  # Windows: .venv\Scripts\activate
  # macOS / Linux: source .venv/bin/activate
  pip install -r requirements.txt
  python app.py
  ```
- **Build your own binary**:
  ```bash
  pip install pyinstaller
  python build.py
  ```

---

## License

MIT — see [LICENSE](LICENSE).
