#!/usr/bin/env bash
# Clavier complet — installer / installateur
#
#   curl -fsSL https://raw.githubusercontent.com/pic38/clavier-complet/main/install.sh | bash
#   (or ./install.sh from a cloned folder / ou ./install.sh depuis le dossier cloné)
#
# Installs for the current user, in ~/.local. sudo is only used (once, with your confirmation shown on screen)
# to install missing system packages and, if needed, to grant access to /dev/uinput.
# Installe pour l'utilisateur courant, dans ~/.local. sudo ne sert (une fois) qu'à installer les paquets
# système manquants et, si besoin, à autoriser l'accès à /dev/uinput.
set -euo pipefail

DEPOT="https://github.com/pic38/clavier-complet"

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m/!\\\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31mxx\033[0m %s\n' "$*"; exit 1; }
# French messages when the system language is French, English otherwise
T() { if [[ "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" == fr* ]]; then printf '%s' "$1"; else printf '%s' "$2"; fi; }
# Ask a yes/no question on the terminal, even when the script comes from « curl | bash »
oui() {
  local r=""
  if [ -r /dev/tty ]; then read -r -p "    $1 " r </dev/tty || r=""; fi
  [[ ! "$r" =~ ^[nN] ]]
}

main() {
  if [ "$(id -u)" -eq 0 ]; then
    fail "$(T "Lance l'installateur avec ton utilisateur normal, pas avec sudo." "Run the installer as your normal user, not with sudo.")"
  fi
  local DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
  local DEST="$DATA/clavier-complet" BIN="$HOME/.local/bin" APPS="$DATA/applications"

  # ------------------------------------------------------------ 0. program files (local folder or download)
  local ICI="" TMP=""
  if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/clavier-complet.py" ]; then
    ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  else
    info "$(T "Téléchargement de Clavier complet" "Downloading Clavier complet")"
    TMP="$(mktemp -d)"
    trap "rm -rf '$TMP'" EXIT       # expanded now: TMP is local to main
    if command -v curl >/dev/null; then curl -fsSL "$DEPOT/archive/refs/heads/main.tar.gz" | tar xz -C "$TMP" --strip-components=1
    elif command -v wget >/dev/null; then wget -qO- "$DEPOT/archive/refs/heads/main.tar.gz" | tar xz -C "$TMP" --strip-components=1
    else fail "$(T "Il faut curl ou wget." "curl or wget is required.")"; fi
    ICI="$TMP"
  fi

  # ------------------------------------------------------------ 1. system packages (installed automatically)
  local PM="" atomic=false
  if command -v rpm-ostree >/dev/null && [ -e /run/ostree-booted ]; then atomic=true
  elif command -v apt-get >/dev/null; then PM=apt
  elif command -v dnf >/dev/null; then PM=dnf
  elif command -v pacman >/dev/null; then PM=pacman
  elif command -v zypper >/dev/null; then PM=zypper; fi

  local manque=()
  if ! command -v python3 >/dev/null; then
    case "$PM" in pacman) manque+=(python) ;; *) manque+=(python3) ;; esac
  elif ! python3 -c "import venv, ensurepip" 2>/dev/null; then
    case "$PM" in apt) manque+=(python3-venv) ;; *) manque+=(python3) ;; esac
  fi
  local kde_wayland=false
  [[ "${XDG_CURRENT_DESKTOP:-}" == *KDE* && "${XDG_SESSION_TYPE:-}" == wayland ]] && kde_wayland=true
  if ! $kde_wayland && ! ldconfig -p 2>/dev/null | grep 'libxcb-cursor\.so\.0' >/dev/null; then
    case "$PM" in apt|zypper) manque+=(libxcb-cursor0) ;; *) manque+=(xcb-util-cursor) ;; esac
  fi

  if [ ${#manque[@]} -gt 0 ]; then
    info "$(T "Paquets système à installer :" "System packages to install:") ${manque[*]}"
    if $atomic || [ -z "$PM" ]; then
      fail "$(T "Installe-les avec le gestionnaire de paquets de ta distribution, puis relance l'installation." "Install them with your distribution's package manager, then run the installer again.")"
    fi
    echo "    $(T "(sudo va demander ton mot de passe)" "(sudo will ask for your password)")"
    case "$PM" in
      apt)    sudo apt-get update -qq && sudo apt-get install -y -qq "${manque[@]}" ;;
      dnf)    sudo dnf install -y -q "${manque[@]}" ;;
      pacman) sudo pacman -S --needed --noconfirm "${manque[@]}" ;;
      zypper) sudo zypper --non-interactive install "${manque[@]}" ;;
    esac || fail "$(T "L'installation des paquets a échoué." "Package installation failed.")"
  fi

  # ------------------------------------------------------------ 2. program + isolated Python environment
  info "$(T "Installation dans" "Installing into") $DEST"
  local ICONES="$DATA/icons/hicolor/scalable/apps" AUTO="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
  mkdir -p "$DEST" "$BIN" "$APPS" "$ICONES" "$AUTO"
  pkill -TERM -u "$(id -u)" -f "^$DEST/venv/bin/python $DEST/clavier-complet.py" 2>/dev/null || true   # update: stop the old one
  install -m 755 "$ICI/clavier-complet.py" "$DEST/clavier-complet.py"
  [ -x "$DEST/venv/bin/python" ] || python3 -m venv "$DEST/venv"
  info "$(T "Téléchargement des bibliothèques Python (PySide6, evdev)…" "Downloading Python libraries (PySide6, evdev)…")"
  "$DEST/venv/bin/pip" install -q --disable-pip-version-check --upgrade pip
  "$DEST/venv/bin/pip" install -q --disable-pip-version-check -r "$ICI/requirements.txt"
  install -m 755 "$ICI/clavier-complet" "$BIN/clavier-complet"
  install -m 755 "$ICI/uninstall.sh" "$DEST/uninstall.sh"
  install -m 755 "$ICI/epingle.py" "$DEST/epingle.py"
  # icon file named after its content: desktops cache icons by path, so a new drawing needs a new name
  local ICONE
  ICONE="$ICONES/clavier-complet-$(md5sum < "$ICI/clavier-complet.svg" | cut -c1-8).svg"
  rm -f "$ICONES"/clavier-complet*.svg
  install -m 644 "$ICI/clavier-complet.svg" "$ICONE"
  # absolute icon path: shown at once, without waiting for the desktop to rescan its icon themes
  sed -e "s|@BIN@|$BIN|" -e "s|^Icon=.*|Icon=$ICONE|" "$ICI/clavier-complet.desktop" > "$APPS/clavier-complet.desktop"
  update-desktop-database "$APPS" 2>/dev/null || true
  # loaded hidden at login, so that the first click shows it instantly (about 60–80 MB of memory)
  cat > "$AUTO/clavier-complet.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Clavier complet
Comment=$(T "Charge le clavier visuel en arrière-plan (caché) pour qu'il s'affiche instantanément" "Preloads the on-screen keyboard (hidden) so it appears instantly")
Exec=$BIN/clavier-complet --cache
Icon=$ICONE
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF

  # ------------------------------------------------------------ 3. KDE Plasma: KWin window rule
  local KW KR
  KW=$(command -v kwriteconfig6 || command -v kwriteconfig5 || true)
  KR=$(command -v kreadconfig6 || command -v kreadconfig5 || true)
  if [[ "${XDG_CURRENT_DESKTOP:-}" == *KDE* ]] && [ -n "$KW" ] && [ -n "$KR" ]; then
    info "$(T "Ajout de la règle de fenêtre KWin" "Adding the KWin window rule")"
    local G=clavier-complet kv cle liste n
    for kv in "Description=Clavier complet" wmclass=clavier-complet wmclassmatch=1 \
              acceptfocus=false acceptfocusrule=2 above=true aboverule=2 \
              skiptaskbar=true skiptaskbarrule=2 skippager=true skippagerrule=2 \
              skipswitcher=true skipswitcherrule=2; do
      "$KW" --file kwinrulesrc --group "$G" --key "${kv%%=*}" "${kv#*=}"
    done
    for cle in Order rules; do                       # Plasma 6: Order ; Plasma 5: rules + count
      liste=$("$KR" --file kwinrulesrc --group General --key "$cle" 2>/dev/null || true)
      if [[ ",$liste," != *",$G,"* ]]; then
        "$KW" --file kwinrulesrc --group General --key "$cle" "${liste:+$liste,}$G"
      fi
    done
    n=$("$KR" --file kwinrulesrc --group General --key rules | tr ',' '\n' | grep -c . || true)
    "$KW" --file kwinrulesrc --group General --key count "$n"
    dbus-send --session --type=method_call --dest=org.kde.KWin /KWin org.kde.KWin.reconfigure 2>/dev/null || true
  fi

  # ------------------------------------------------------------ 4. panel icon (Cinnamon: next to the tray; GNOME, KDE: taskbar)
  if python3 "$DEST/epingle.py" ajoute; then
    info "$(T "Icône ajoutée au tableau de bord" "Icon added to the panel")"
  else
    echo "    $(T "(icône non ajoutée automatiquement sur ce bureau : clic droit sur l'application dans le menu → épingler)" "(icon not added automatically on this desktop: right-click the app in the menu → pin)")"
  fi

  # ------------------------------------------------------------ 5. access to /dev/uinput (to type like a real keyboard)
  local relog=false
  if [ -w /dev/uinput ]; then
    info "$(T "Accès au clavier virtuel (/dev/uinput) : OK" "Virtual keyboard access (/dev/uinput): OK")"
  else
    warn "$(T "Ton utilisateur ne peut pas encore écrire dans /dev/uinput : le clavier ne pourrait pas taper." "Your user cannot write to /dev/uinput yet: the keyboard would not be able to type.")"
    echo "    $(T "Correctif : une règle udev qui donne l'accès à la personne connectée devant l'écran (pas à tout le monde)." "Fix: a udev rule granting access to the user sitting at the screen only (not everyone).")"
    if oui "$(T "L'installer maintenant avec sudo ? [O/n]" "Install it now with sudo? [Y/n]")"; then
      echo 'KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"' |
        sudo tee /etc/udev/rules.d/60-clavier-complet-uinput.rules >/dev/null
      echo uinput | sudo tee /etc/modules-load.d/clavier-complet-uinput.conf >/dev/null
      sudo modprobe uinput || true
      sudo udevadm control --reload-rules
      sudo udevadm trigger --name-match=uinput || true
      sleep 1
      if [ -w /dev/uinput ]; then info "$(T "Accès au clavier virtuel : OK" "Virtual keyboard access: OK")"
      else relog=true; fi
    fi
  fi

  # preload now (hidden) when installed from the desktop session itself
  if ! $relog && [ -w /dev/uinput ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    (setsid "$BIN/clavier-complet" --cache >/dev/null 2>&1 &)
  fi

  echo
  info "$(T "Terminé ! Lance « Clavier complet » depuis le menu des applications." "Done! Start \"Clavier complet\" from the applications menu.")"
  case ":$PATH:" in
    *":$BIN:"*) echo "    $(T "Ou tape : clavier-complet   (relance-le pour le fermer)" "Or type: clavier-complet   (run it again to close it)")" ;;
    *) echo "    $(T "Ou tape :" "Or type:") $BIN/clavier-complet" ;;
  esac
  echo "    $(T "Pour désinstaller :" "To uninstall:") $DEST/uninstall.sh"
  if $relog; then
    warn "$(T "Déconnecte-toi puis reconnecte-toi (ou redémarre) pour que l'accès au clavier virtuel s'applique." "Log out and back in (or reboot) for the virtual keyboard access to apply.")"
  fi
}

main "$@"
