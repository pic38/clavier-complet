# Clavier complet — full on-screen keyboard for Linux, any layout

**[English](#english) · [Français](#français)**

![The keyboard](docs/clavier.png)

---

## English

A **full-size on-screen keyboard** for Linux desktops, in **any keyboard layout** (AZERTY, QWERTY, QWERTZ,
Spanish, Nordic, Cyrillic…): Esc, F1–F12, Ctrl, Alt, AltGr, Super,
inverted-T arrow keys and the Insert / Delete / Home / End / PgUp / PgDn block — laid out like a real
PC keyboard. It works on KDE Plasma, Cinnamon (Linux Mint), GNOME (Ubuntu), XFCE, MATE…

### Features

- **Types everywhere** — keys go through a kernel virtual keyboard (`uinput`), so the system sees a real
  keyboard: terminals, games, Wayland and X11 apps alike.
- **Never steals focus** — the window stays on top without taking focus away from the app you type into.
- **Sticky modifiers** — Shift, Ctrl, Alt, AltGr: 1 click = for the next key (blue), 2 clicks = locked
  (orange), 3 clicks = released. Handy for Ctrl+Alt+Del or AltGr+E (€).
- **Any layout, automatically** — labels are read from your active keyboard layout and follow layout
  switches live (the current layout is shown on the right). The interface speaks English, French, German,
  Spanish, Italian and Portuguese, following your system language.

  | US (English) | German |
  |---|---|
  | ![US](docs/clavier-us.png) | ![German](docs/clavier-de.png) |

- **Live labels** — keys show what they will type with Shift, AltGr or Caps Lock.

  | Shift (next key) | AltGr locked |
  |---|---|
  | ![Shift](docs/clavier-maj.png) | ![AltGr](docs/clavier-altgr.png) |

- **One click opens, a second click closes** — ideal from the panel icon the installer adds (next to the system tray on KDE Plasma and Cinnamon, in the dash on GNOME).
- **Appears instantly**: it is preloaded hidden at login (~85 MB of memory). To unload it: `clavier-complet --quit`; to disable preloading, remove `~/.config/autostart/clavier-complet.desktop`.
- Starts fast, no background service.

### Supported systems

| Distribution | Desktop | Status |
|---|---|---|
| Bazzite / Fedora | KDE Plasma 6 (Wayland) | tested |
| Linux Mint 22 | Cinnamon (X11) | tested (installer, panel icon next to the tray, instant show / hide) |
| Ubuntu | GNOME (Wayland → via XWayland), X11 | expected to work |
| Debian, Arch, openSUSE… | KDE, GNOME, XFCE, MATE… | expected to work |

On KDE Plasma the installer adds a KWin window rule. On other desktops the keyboard runs through
X11/XWayland, where "don't take focus" and "always on top" are honoured.

### Installation

Open a terminal and paste this **single line**:

```bash
curl -fsSL https://raw.githubusercontent.com/pic38/clavier-complet/main/install.sh | bash
```

That's it. The installer:

1. **downloads** the keyboard (no git needed);
2. **installs the missing system packages by itself** — e.g. `python3-venv` and `libxcb-cursor0` on
   Ubuntu / Mint. `sudo` asks for your password **once**; nothing is asked on Bazzite / Fedora Atomic;
3. sets everything up **in your home folder** (isolated Python environment, menu entry, launcher);
4. on KDE, adds a window rule (no focus stealing, always on top);
5. checks access to the virtual keyboard (`/dev/uinput`). If needed it offers to add a udev rule granting
   access **only to the user sitting at the screen** (`TAG+="uaccess"`), then may ask you to log out and back in.

Example on Linux Mint:

```text
==> System packages to install: libxcb-cursor0
    (sudo will ask for your password)
==> Installing into /home/you/.local/share/clavier-complet
==> Downloading Python libraries (PySide6, evdev)…
==> Icon added to the panel
==> Virtual keyboard access (/dev/uinput): OK

==> Done! Start "Clavier complet" from the applications menu.
    Or type: clavier-complet   (run it again to close it)
    To uninstall: /home/you/.local/share/clavier-complet/uninstall.sh
```

Then click the keyboard icon added to your panel (next to the system tray on KDE / Cinnamon, Ubuntu Dock on GNOME), or open **Clavier complet**
from the applications menu (Accessibility / Utilities), or run `clavier-complet`.
Run it again (or click its icon again) to close it.

<details>
<summary>Prefer to read the script first, or install from a clone?</summary>

```bash
git clone https://github.com/pic38/clavier-complet.git
cd clavier-complet
less install.sh      # read it
./install.sh
```

Installed files: `~/.local/share/clavier-complet/` (program, Python environment, uninstaller),
`~/.local/bin/clavier-complet` (launcher), `~/.local/share/applications/clavier-complet.desktop` (menu entry),
and on KDE a `[clavier-complet]` rule in `~/.config/kwinrulesrc`. The optional udev rule is
`/etc/udev/rules.d/60-clavier-complet-uinput.rules`.
</details>

### Like the Windows on-screen keyboard

If you are used to Windows' **On-Screen Keyboard** (`osk.exe`), here is how to keep the same habits:

| On Windows | Here |
|---|---|
| Stays on top, doesn't steal focus | built in |
| Shift / Ctrl / Alt stay pressed until the next key | built in (sticky modifiers, plus a locked state) |
| **Win + Ctrl + O** to show / hide | add a custom shortcut running the command `clavier-complet` (see below) |
| Pin to the taskbar | done by the installer (KDE, Cinnamon: next to the system tray; GNOME: dash); otherwise right-click the menu entry ▸ *Pin to Task Manager* (KDE) / *Add to panel* (Cinnamon) / *Add to Favourites* (GNOME) |
| Start at sign-in (Ease of Access settings) | `cp ~/.local/share/applications/clavier-complet.desktop ~/.config/autostart/` |
| Resize the keyboard | drag the window edges |

**Show / hide shortcut** (e.g. Meta + Ctrl + O, the Linux name for Win + Ctrl + O):

- **KDE Plasma**: System Settings ▸ Keyboard ▸ Shortcuts ▸ *Add New* ▸ *Command or Script* ▸ `clavier-complet`
- **Cinnamon (Mint)**: System Settings ▸ Keyboard ▸ Shortcuts ▸ *Custom Shortcuts* ▸ *Add custom shortcut* ▸ command `clavier-complet`
- **GNOME (Ubuntu)**: Settings ▸ Keyboard ▸ *View and Customise Shortcuts* ▸ *Custom Shortcuts* ▸ `+` ▸ command `clavier-complet`

Not (yet) available compared with Windows: numeric keypad, "hover to select", "scan through keys" and
word prediction.

### Keyboard layout

The program sends **physical key codes**, so your system's layout decides which character is typed — and the
labels are read from that same layout (via libxkbcommon), so they always match. Supported detection: KDE Plasma,
any X11 desktop (Cinnamon, MATE, XFCE…) and GNOME on Wayland, with the system default as fallback.

To force a layout (e.g. for a second keyboard), set it at launch:

```bash
CLAVIER_LAYOUT=de clavier-complet        # or "fr(oss)", "us(intl)", "ch(fr)"…
```

### Uninstall

```bash
~/.local/share/clavier-complet/uninstall.sh
```

### License

MIT — see [LICENSE](LICENSE).

---

## Français

Un **clavier visuel complet** pour Linux, dans **toutes les dispositions** (AZERTY, QWERTY, QWERTZ,
espagnol, nordique, cyrillique…) : Échap, F1–F12, Ctrl, Alt, AltGr, touche Windows,
flèches en T inversé et bloc Inser / Suppr / Début / Fin / Pg↑ / Pg↓ — disposés comme sur un vrai clavier
de PC. Il fonctionne sous KDE Plasma, Cinnamon (Linux Mint), GNOME (Ubuntu), XFCE, MATE…

### Points forts

- **Tape partout** : les touches passent par un clavier virtuel du noyau (`uinput`), le système les voit
  comme un vrai clavier (terminal, jeux, applications Wayland ou X11).
- **Ne vole pas le focus** : la fenêtre reste au-dessus sans prendre la main à l'application dans laquelle tu tapes.
- **Modificateurs « collants »** : Maj, Ctrl, Alt, AltGr — 1 clic = pour la touche suivante (bleu),
  2 clics = verrouillé (orange), 3 clics = relâché. Pratique pour Ctrl+Alt+Suppr ou AltGr+E (€).
- **Toutes les dispositions, automatiquement** : les étiquettes sont lues dans la disposition active du
  système et suivent les changements de disposition en direct (la disposition courante s'affiche à droite).
  L'interface parle français, anglais, allemand, espagnol, italien et portugais, selon la langue du système.

  | Anglais (US) | Allemand |
  |---|---|
  | ![US](docs/clavier-us.png) | ![Allemand](docs/clavier-de.png) |

- **Étiquettes dynamiques** : les touches affichent ce qu'elles taperont avec Maj, AltGr ou Verr.Maj.

  | Maj (touche suivante) | AltGr verrouillé |
  |---|---|
  | ![Maj](docs/clavier-maj.png) | ![AltGr](docs/clavier-altgr.png) |

- **Un clic ouvre, un second clic ferme** : idéal depuis l'icône que l'installateur ajoute au tableau de bord (à côté de la zone de notification sur KDE Plasma et Cinnamon, dans le dock sur GNOME).
- **Affichage instantané** : il est préchargé, caché, à l'ouverture de session (~85 Mo de mémoire). Pour le décharger : `clavier-complet --quitter` ; pour ne plus le précharger, supprime `~/.config/autostart/clavier-complet.desktop`.
- Démarrage rapide, aucun service en arrière-plan.

### Systèmes pris en charge

| Distribution | Bureau | État |
|---|---|---|
| Bazzite / Fedora | KDE Plasma 6 (Wayland) | testé |
| Linux Mint 22 | Cinnamon (X11) | testé (installation, icône à côté de la zone de notification, affichage instantané) |
| Ubuntu | GNOME (Wayland → via XWayland), X11 | devrait fonctionner |
| Debian, Arch, openSUSE… | KDE, GNOME, XFCE, MATE… | devrait fonctionner |

Sur KDE Plasma, l'installateur ajoute une règle de fenêtre KWin. Sur les autres bureaux, le clavier passe
par X11/XWayland, où « ne pas prendre le focus » et « toujours au-dessus » sont respectés.

### Installation

Ouvre un terminal et colle cette **seule ligne** :

```bash
curl -fsSL https://raw.githubusercontent.com/pic38/clavier-complet/main/install.sh | bash
```

C'est tout. L'installateur :

1. **télécharge** le clavier (pas besoin de git) ;
2. **installe lui-même les paquets système manquants** — par exemple `python3-venv` et `libxcb-cursor0` sur
   Ubuntu / Mint. `sudo` demande ton mot de passe **une seule fois** ; rien n'est demandé sur Bazzite / Fedora Atomic ;
3. installe tout **dans ton dossier personnel** (environnement Python isolé, entrée de menu, lanceur) ;
4. sur KDE, ajoute une règle de fenêtre (ne vole pas le focus, toujours au-dessus) ;
5. vérifie l'accès au clavier virtuel (`/dev/uinput`). Si besoin, il propose d'ajouter une règle udev qui donne
   l'accès **uniquement à la personne connectée devant l'écran** (`TAG+="uaccess"`), puis peut te demander de
   te déconnecter / reconnecter.

Exemple sur Linux Mint :

```text
==> Paquets système à installer : libxcb-cursor0
    (sudo va demander ton mot de passe)
==> Installation dans /home/toi/.local/share/clavier-complet
==> Téléchargement des bibliothèques Python (PySide6, evdev)…
==> Icône ajoutée au tableau de bord
==> Accès au clavier virtuel (/dev/uinput) : OK

==> Terminé ! Lance « Clavier complet » depuis le menu des applications.
    Ou tape : clavier-complet   (relance-le pour le fermer)
    Pour désinstaller : /home/toi/.local/share/clavier-complet/uninstall.sh
```

Clique ensuite sur l'icône du clavier ajoutée au tableau de bord (à côté de la zone de notification sur KDE / Cinnamon, dock Ubuntu sur GNOME), ou ouvre
**Clavier complet** depuis le menu des applications (Accessibilité / Utilitaires), ou tape
`clavier-complet`. Relance-le (ou reclique sur son icône) pour le fermer.

<details>
<summary>Tu préfères lire le script avant, ou installer depuis un clone ?</summary>

```bash
git clone https://github.com/pic38/clavier-complet.git
cd clavier-complet
less install.sh      # pour le lire
./install.sh
```

Fichiers installés : `~/.local/share/clavier-complet/` (programme, environnement Python, désinstallateur),
`~/.local/bin/clavier-complet` (lanceur), `~/.local/share/applications/clavier-complet.desktop` (entrée de menu),
et sur KDE une règle `[clavier-complet]` dans `~/.config/kwinrulesrc`. La règle udev facultative est
`/etc/udev/rules.d/60-clavier-complet-uinput.rules`.
</details>

### Comme le clavier visuel de Windows

Si tu as l'habitude du **Clavier visuel** de Windows (`osk.exe`), voici comment retrouver les mêmes réflexes :

| Sous Windows | Ici |
|---|---|
| Reste au-dessus, ne vole pas le focus | intégré |
| Maj / Ctrl / Alt restent enfoncés jusqu'à la touche suivante | intégré (modificateurs collants, plus un mode verrouillé) |
| **Win + Ctrl + O** pour l'afficher / le masquer | crée un raccourci personnalisé qui lance la commande `clavier-complet` (voir ci-dessous) |
| Épingler à la barre des tâches | fait par l'installateur (KDE, Cinnamon : à côté de la zone de notification ; GNOME : dock) ; sinon clic droit sur l'entrée du menu ▸ *Épingler au gestionnaire de tâches* (KDE) / *Ajouter au tableau de bord* (Cinnamon) / *Ajouter aux favoris* (GNOME) |
| Démarrer à l'ouverture de session (Options d'ergonomie) | `cp ~/.local/share/applications/clavier-complet.desktop ~/.config/autostart/` |
| Redimensionner le clavier | tirer sur les bords de la fenêtre |

**Raccourci afficher / masquer** (par exemple Meta + Ctrl + O, le nom Linux de Win + Ctrl + O) :

- **KDE Plasma** : Configuration du système ▸ Clavier ▸ Raccourcis ▸ *Ajouter nouveau* ▸ *Commande ou script* ▸ `clavier-complet`
- **Cinnamon (Mint)** : Paramètres système ▸ Clavier ▸ Raccourcis ▸ *Raccourcis personnalisés* ▸ *Ajouter un raccourci personnalisé* ▸ commande `clavier-complet`
- **GNOME (Ubuntu)** : Paramètres ▸ Clavier ▸ *Afficher et personnaliser les raccourcis* ▸ *Raccourcis personnalisés* ▸ `+` ▸ commande `clavier-complet`

Pas (encore) disponible par rapport à Windows : pavé numérique, « pointer pour sélectionner »,
« analyser les touches » et prédiction de texte.

### Disposition du clavier

Le programme envoie des **codes de touches physiques** : c'est la disposition du système qui décide du
caractère tapé — et les étiquettes sont lues dans cette même disposition (via libxkbcommon), donc elles
correspondent toujours. Détection prise en charge : KDE Plasma, tout bureau X11 (Cinnamon, MATE, XFCE…) et
GNOME sous Wayland, avec la disposition par défaut du système en secours.

Pour forcer une disposition (par exemple pour un second clavier), indique-la au lancement :

```bash
CLAVIER_LAYOUT=de clavier-complet        # ou "fr(oss)", "us(intl)", "ch(fr)"…
```

### Désinstallation

```bash
~/.local/share/clavier-complet/uninstall.sh
```

### Licence

MIT — voir [LICENSE](LICENSE).
