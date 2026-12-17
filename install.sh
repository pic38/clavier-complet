#!/usr/bin/env bash
# Installe le clavier complet pour l'utilisateur courant.
# Tout va dans ~/.local ; seul l'accès à /dev/uinput peut demander sudo (une fois).
set -euo pipefail
ICI="$(cd "$(dirname "$0")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATA/clavier-complet"
BIN="$HOME/.local/bin"
APPS="$DATA/applications"

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m/!\\\033[0m %s\n' "$*"; }

# Gestionnaire de paquets, pour donner la bonne commande en cas de manque
if command -v apt >/dev/null; then PM="sudo apt install"
elif command -v dnf >/dev/null && ! command -v rpm-ostree >/dev/null; then PM="sudo dnf install"
elif command -v pacman >/dev/null; then PM="sudo pacman -S"
elif command -v zypper >/dev/null; then PM="sudo zypper install"
else PM=""; fi

# 1-2. Dépendances système : on liste tout ce qui manque, puis une seule commande à lancer
manque=()
command -v python3 >/dev/null || manque+=(python3)
if command -v python3 >/dev/null && ! python3 -c "import venv, ensurepip" 2>/dev/null; then
  manque+=(python3-venv)
fi
kde_wayland=false
[[ "${XDG_CURRENT_DESKTOP:-}" == *KDE* && "${XDG_SESSION_TYPE:-}" == wayland ]] && kde_wayland=true
if ! $kde_wayland && ! ldconfig -p 2>/dev/null | grep -q 'libxcb-cursor\.so\.0'; then
  case "$PM" in *apt*) manque+=(libxcb-cursor0) ;; *) manque+=(xcb-util-cursor) ;; esac
fi
if [ ${#manque[@]} -gt 0 ]; then
  warn "Paquets système manquants : ${manque[*]}"
  if [ -n "$PM" ]; then echo "    Installe-les puis relance ./install.sh :"; echo "    $PM ${manque[*]}"
  else echo "    Installe-les avec le gestionnaire de paquets de ta distribution, puis relance ./install.sh"; fi
  exit 1
fi

# 3. Programme + environnement Python isolé
info "Installation dans $DEST"
mkdir -p "$DEST" "$BIN" "$APPS"
install -m 755 "$ICI/clavier-complet.py" "$DEST/clavier-complet.py"
[ -x "$DEST/venv/bin/python" ] || python3 -m venv "$DEST/venv"
"$DEST/venv/bin/pip" install -q --upgrade pip
"$DEST/venv/bin/pip" install -q -r "$ICI/requirements.txt"
install -m 755 "$ICI/clavier-complet" "$BIN/clavier-complet"
sed "s|@BIN@|$BIN|" "$ICI/clavier-complet.desktop" > "$APPS/clavier-complet.desktop"
update-desktop-database "$APPS" 2>/dev/null || true

# 4. KDE Plasma : règle KWin (pas de focus, toujours au-dessus, hors barre des tâches)
KW=$(command -v kwriteconfig6 || command -v kwriteconfig5 || true)
KR=$(command -v kreadconfig6 || command -v kreadconfig5 || true)
if [ -n "$KW" ] && [ -n "$KR" ]; then
  info "Ajout de la règle de fenêtre KWin"
  G=clavier-complet
  for kv in "Description=Clavier complet" wmclass=clavier-complet wmclassmatch=1 \
            acceptfocus=false acceptfocusrule=2 above=true aboverule=2 \
            skiptaskbar=true skiptaskbarrule=2 skippager=true skippagerrule=2 \
            skipswitcher=true skipswitcherrule=2; do
    "$KW" --file kwinrulesrc --group "$G" --key "${kv%%=*}" "${kv#*=}"
  done
  # Plasma 6 : liste « Order » ; Plasma 5 : « rules » + « count »
  for cle in Order rules; do
    liste=$("$KR" --file kwinrulesrc --group General --key "$cle" 2>/dev/null || true)
    if [[ ",$liste," != *",$G,"* ]]; then
      "$KW" --file kwinrulesrc --group General --key "$cle" "${liste:+$liste,}$G"
    fi
  done
  n=$("$KR" --file kwinrulesrc --group General --key rules | tr ',' '\n' | grep -c . || true)
  "$KW" --file kwinrulesrc --group General --key count "$n"
  dbus-send --session --type=method_call --dest=org.kde.KWin /KWin org.kde.KWin.reconfigure 2>/dev/null || true
fi

# 5. Accès à /dev/uinput (pour « taper » les touches comme un vrai clavier)
if [ -w /dev/uinput ]; then
  info "Accès à /dev/uinput : OK"
else
  warn "Ton utilisateur ne peut pas écrire dans /dev/uinput : le clavier ne pourrait pas taper."
  echo "    Correctif : une règle udev qui donne l'accès à l'utilisateur connecté (pas à tout le monde)."
  read -r -p "    L'installer maintenant avec sudo ? [O/n] " r
  if [[ ! "$r" =~ ^[nN] ]]; then
    echo 'KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"' |
      sudo tee /etc/udev/rules.d/60-clavier-complet-uinput.rules >/dev/null
    echo uinput | sudo tee /etc/modules-load.d/clavier-complet-uinput.conf >/dev/null
    sudo modprobe uinput || true
    sudo udevadm control --reload-rules
    sudo udevadm trigger --name-match=uinput || true
    if [ -w /dev/uinput ]; then info "Accès à /dev/uinput : OK"
    else warn "Règle installée : déconnecte-toi puis reconnecte-toi (ou redémarre) pour qu'elle s'applique."; fi
  fi
fi

case ":$PATH:" in *":$BIN:"*) ;; *) warn "$BIN n'est pas dans ton PATH : utilise le menu des applications ou $BIN/clavier-complet" ;; esac
info "Terminé. Lance « Clavier complet » depuis le menu des applications (ou la commande clavier-complet)."
