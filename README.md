# Clavier complet

Clavier visuel **AZERTY complet** pour Linux : F1–F12, Échap, Ctrl, Alt, AltGr, touche Super,
flèches en T inversé et bloc Inser / Suppr / Début / Fin / Pg↑ / Pg↓, comme sur un clavier de PC.

*Full AZERTY on-screen keyboard for Linux (KDE Plasma, Cinnamon, GNOME, XFCE…), with function keys,
modifiers and navigation block. It types through a virtual uinput keyboard, so it works in every app.*

## Points forts

- **Tape partout** : les touches passent par un clavier virtuel du noyau (`uinput`), le système les voit
  comme un vrai clavier (jeux, terminal, applications Wayland ou X11).
- **Ne vole pas le focus** : la fenêtre reste au-dessus sans prendre la main à l'application dans laquelle tu tapes.
- **Modificateurs « collants »** : Maj, Ctrl, Alt, AltGr — 1 clic = pour la touche suivante (bleu),
  2 clics = verrouillé (orange), 3 clics = relâché. Pratique pour Ctrl+Alt+Suppr ou AltGr+E (€).
- **Étiquettes dynamiques** : les touches affichent ce qu'elles tapent avec Maj, AltGr ou Verr.Maj.
- **Un clic ouvre, un second clic ferme** (pratique depuis une icône de la barre des tâches).
- Démarrage rapide, aucun service en arrière-plan.

## Distributions

| Distribution | Bureau | État |
|---|---|---|
| Bazzite / Fedora | KDE Plasma 6 (Wayland) | testé |
| Linux Mint | Cinnamon, MATE, XFCE (X11) | prévu, à confirmer |
| Ubuntu | GNOME (Wayland → via XWayland), X11 | prévu, à confirmer |
| Debian, Arch, openSUSE… | KDE, GNOME, XFCE… | devrait fonctionner |

Sur KDE Plasma, l'installation ajoute une règle de fenêtre KWin. Sur les autres bureaux, le clavier
s'affiche via X11/XWayland, où « ne pas prendre le focus » et « toujours au-dessus » sont respectés.

## Installation

```bash
git clone https://github.com/pic38/clavier-complet.git
cd clavier-complet
./install.sh
```

Le script installe tout dans `~/.local` (environnement Python isolé, aucun paquet système modifié) :

- `~/.local/share/clavier-complet/` : le programme et son environnement Python (PySide6, evdev) ;
- `~/.local/bin/clavier-complet` : le lanceur (ouvre / ferme) ;
- une entrée **« Clavier complet »** dans le menu des applications ;
- sur KDE : une règle KWin (pas de focus, au-dessus, hors barre des tâches).

Ensuite, lance **Clavier complet** depuis le menu, ou épingle-le dans la barre des tâches / un panneau.

### Prérequis selon la distribution

Le script vérifie tout et indique la commande à lancer s'il manque quelque chose :

- **Ubuntu / Mint / Debian** : `sudo apt install python3-venv libxcb-cursor0`
- **Fedora** : `sudo dnf install xcb-util-cursor`
- **Arch** : `sudo pacman -S python xcb-util-cursor`
- **Bazzite / Fedora Atomic** : rien à installer.

### Accès au clavier virtuel (`/dev/uinput`)

Pour taper, le programme doit pouvoir écrire dans `/dev/uinput`. C'est déjà le cas sur Bazzite et
souvent sur KDE. Sinon, `install.sh` propose d'ajouter (avec `sudo`, une seule fois) une règle udev qui
donne cet accès **à l'utilisateur connecté devant l'écran uniquement** (`TAG+="uaccess"`) :

```
/etc/udev/rules.d/60-clavier-complet-uinput.rules
KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"
```

Déconnecte-toi / reconnecte-toi si le script le demande.

## Disposition du clavier

Le programme envoie des **codes de touches physiques** : c'est la disposition configurée dans le système
qui décide du caractère tapé. Les étiquettes affichées correspondent à l'**AZERTY français** ;
avec une autre disposition, les touches marchent mais les étiquettes ne correspondent plus.

## Désinstallation

```bash
./uninstall.sh
```

## Licence

MIT — voir [LICENSE](LICENSE).
