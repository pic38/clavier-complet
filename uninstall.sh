#!/usr/bin/env bash
# Désinstalle le clavier complet (fichiers utilisateur + règle KWin).
set -uo pipefail
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
pkill -f "^$DATA/clavier-complet/venv/bin/python" 2>/dev/null
[ -f "$DATA/clavier-complet/epingle.py" ] && python3 "$DATA/clavier-complet/epingle.py" retire
rm -rf "$DATA/clavier-complet" "$HOME/.local/bin/clavier-complet" "$DATA/applications/clavier-complet.desktop" \
  "$DATA"/icons/hicolor/scalable/apps/clavier-complet*.svg "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/clavier-complet.desktop"
KW=$(command -v kwriteconfig6 || command -v kwriteconfig5 || true)
KR=$(command -v kreadconfig6 || command -v kreadconfig5 || true)
if [ -n "$KW" ] && [ -n "$KR" ] && [ -f "${XDG_CONFIG_HOME:-$HOME/.config}/kwinrulesrc" ]; then
  sed -i '/^\[clavier-complet\]$/,/^\[/{/^\[clavier-complet\]$/d;/^\[/!d}' "${XDG_CONFIG_HOME:-$HOME/.config}/kwinrulesrc"
  for cle in Order rules; do
    liste=$("$KR" --file kwinrulesrc --group General --key "$cle" 2>/dev/null || true)
    [ -n "$liste" ] && "$KW" --file kwinrulesrc --group General --key "$cle" \
      "$(tr ',' '\n' <<<"$liste" | grep -vx clavier-complet | paste -sd,)"
  done
  dbus-send --session --type=method_call --dest=org.kde.KWin /KWin org.kde.KWin.reconfigure 2>/dev/null || true
fi
if [ -f /etc/udev/rules.d/60-clavier-complet-uinput.rules ]; then
  echo "La règle udev reste en place (elle peut servir à d'autres outils). Pour l'enlever :"
  echo "  sudo rm /etc/udev/rules.d/60-clavier-complet-uinput.rules /etc/modules-load.d/clavier-complet-uinput.conf"
fi
echo "Clavier complet désinstallé."
