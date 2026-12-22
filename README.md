# FolioPrint

**Lecteur et imprimante PDF par lot multiplateforme (Windows, macOS, Linux).**

Glissez-déposez des dizaines de fichiers PDF (fiches de paie, factures, relevés…), vérifiez-les dans la visionneuse intégrée et imprimez tout en un seul clic — sans doublons et sans mélanger deux documents sur la même feuille recto-verso.

---

## Pourquoi FolioPrint ?

Sous Windows, le menu contextuel « Imprimer » disparaît dès que vous sélectionnez plus de 15 fichiers ou lorsque Microsoft Edge est le lecteur PDF par défaut. **FolioPrint** contourne cette limite en communiquant directement avec le spouleur d'impression du système (WinSpool sur Windows, CUPS sur macOS et Linux).

## Fonctionnalités

- **Glisser-déposer natif** : déposez un ensemble de PDF ou un dossier complet d'un seul geste.
- **Anti-doublons automatique (SHA-256)** : ignore les fichiers déjà dans la liste **et** détecte les fichiers au contenu identique même s'ils portent un nom différent (ex. `paie.pdf` et `paie (1).pdf`).
- **Protection contre la double impression** : suit l'état de chaque document (`En attente`, `Imprimé ✓`) et vous avertit avant toute réimpression.
- **Mode « 1 travail par fichier » (par défaut)** : chaque PDF est envoyé comme un document distinct afin que deux fichiers différents ne soient **jamais** imprimés l'un au dos de l'autre en recto-verso.
- **Lecteur PDF intégré** : prévisualisation rapide, navigation page par page et zoom (`Ctrl + Molette`).
- **Tri naturel (A→Z)**, réorganisation manuelle (`↑` / `↓`), sélection par cases à cocher, barre de progression et annulation instantanée.
- **Multiplateforme** : fonctionne sur **Windows**, **macOS** et **Linux**.

---

## Installation & Utilisation

### Windows (exécutable autonome)
1. Téléchargez **`FolioPrint.exe`** depuis la page [Releases](../../releases).
2. Double-cliquez sur `FolioPrint.exe` (aucune installation de Python requise).

### macOS & Linux
Vous pouvez soit :
- Télécharger le binaire précompilé (`FolioPrint-macOS.zip` ou `FolioPrint`) depuis les [Releases](../../releases) ou les artefacts GitHub Actions ;
- Ou lancer directement depuis les sources :
  ```bash
  git clone https://github.com/bouyous/FolioPrint.git
  cd FolioPrint
  chmod +x launch.sh
  ./launch.sh
  ```

### Lancer depuis les sources (tous systèmes)
```bash
python -m venv .venv
# Windows : .venv\Scripts\activate
# macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Compiler un exécutable soi-même
```bash
pip install pyinstaller
python build.py
```
Le binaire généré se trouve dans le dossier `dist/`.

---

## Licence

MIT — voir [LICENSE](LICENSE).
