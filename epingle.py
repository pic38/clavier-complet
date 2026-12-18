#!/usr/bin/env python3
"""Add / remove the Clavier complet icon in the panel (Cinnamon, KDE: next to the system tray; GNOME: dash).
Épingle / désépingle Clavier complet dans la barre des tâches du bureau.

    epingle.py ajoute     # pin   — exit code 0 if done, 1 if this desktop is not supported
    epingle.py retire     # unpin
"""
import glob
import json
import os
import subprocess
import sys

APP = os.environ.get("CLAVIER_APP_TEST", "clavier-complet.desktop")   # test hook


def cinnamon(ajoute):
    """Grouped window list (Mint default) or panel launchers applet: JSON settings, reloaded live by Cinnamon."""
    fait, recharge = False, set()
    for base in ("~/.config/cinnamon/spices", "~/.cinnamon/configs"):
        for applet, cle in (("grouped-window-list@cinnamon.org", "pinned-apps"),
                            ("panel-launchers@cinnamon.org", "launcherList")):
            for f in glob.glob(os.path.join(os.path.expanduser(base), applet, "*.json")):
                try:
                    with open(f) as fh:
                        d = json.load(fh)
                except (OSError, ValueError):
                    continue
                v = d.get(cle)
                if not isinstance(v, dict) or not isinstance(v.get("value"), list):
                    continue
                liste = v["value"]
                if ajoute and APP not in liste:
                    liste.append(APP)
                elif not ajoute and APP in liste:
                    liste.remove(APP)
                else:
                    fait = True
                    continue
                with open(f, "w") as fh:
                    json.dump(d, fh, indent=4)
                fait = True
                recharge.add(applet)
        if fait:
            break
    for applet in recharge:                     # Cinnamon does not reload the applet by itself
        subprocess.run(["gdbus", "call", "--session", "--dest", "org.Cinnamon", "--object-path", "/org/Cinnamon",
                        "--method", "org.Cinnamon.ReloadXlet", applet, "APPLET"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return fait


def _gs(*args):
    return subprocess.run(["gsettings", *args], capture_output=True, text=True).stdout.strip()


def cinnamon_zone(ajoute):
    """A launcher applet holding only the keyboard, just left of the system tray (like the icon on Plasma).
    Returns False when there is no system tray applet, to fall back to pinning in the window list."""
    import ast
    import time
    dossier = os.path.expanduser("~/.config/cinnamon/spices/panel-launchers@cinnamon.org")
    try:
        applets = list(ast.literal_eval(_gs("get", "org.cinnamon", "enabled-applets")))
    except (ValueError, SyntaxError):
        return False

    def a_nous(inst):
        try:
            with open(os.path.join(dossier, inst + ".json")) as fh:
                return json.load(fh)["launcherList"]["value"] == [APP]
        except (OSError, ValueError, KeyError, TypeError):
            return False

    nos = [a for a in applets if a.split(":")[3] == "panel-launchers@cinnamon.org" and a_nous(a.split(":")[4])]
    if not ajoute:
        if nos:
            _gs("set", "org.cinnamon", "enabled-applets", str([a for a in applets if a not in nos]))
            for a in nos:
                try:
                    os.remove(os.path.join(dossier, a.split(":")[4] + ".json"))
                except OSError:
                    pass
        return True
    if nos:                                     # already there: reload it so that an updated icon shows up
        import time
        time.sleep(2)                           # let Cinnamon notice the rewritten .desktop file first
        subprocess.run(["gdbus", "call", "--session", "--dest", "org.Cinnamon", "--object-path", "/org/Cinnamon",
                        "--method", "org.Cinnamon.ReloadXlet", "panel-launchers@cinnamon.org", "APPLET"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    tray = next((a for a in applets if a.split(":")[3] in ("systray@cinnamon.org", "xapp-status@cinnamon.org")), None)
    if not tray:
        return False
    panneau, zone, ordre = tray.split(":")[:3]
    ordre = int(ordre)
    decale = []                                 # make room: shift the applets from the tray onwards
    for a in applets:
        c = a.split(":")
        if c[0] == panneau and c[1] == zone and int(c[2]) >= ordre:
            c[2] = str(int(c[2]) + 1)
        decale.append(":".join(c))
    inst = str(max(int(a.split(":")[4]) for a in applets) + 1)
    decale.append(f"{panneau}:{zone}:{ordre}:panel-launchers@cinnamon.org:{inst}")
    _gs("set", "org.cinnamon", "enabled-applets", str(decale))
    f = os.path.join(dossier, inst + ".json")
    for _ in range(50):                         # Cinnamon writes the applet settings file when it loads it
        if os.path.exists(f):
            break
        time.sleep(0.1)
    try:
        with open(f) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {"launcherList": {"type": "generic", "default": [], "value": []}}
    d["launcherList"]["value"] = [APP]
    os.makedirs(dossier, exist_ok=True)
    with open(f, "w") as fh:
        json.dump(d, fh, indent=4)
    subprocess.run(["gdbus", "call", "--session", "--dest", "org.Cinnamon", "--object-path", "/org/Cinnamon",
                    "--method", "org.Cinnamon.ReloadXlet", "panel-launchers@cinnamon.org", "APPLET"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def gnome(ajoute):
    """Dash / Ubuntu Dock favourites."""
    try:
        val = subprocess.run(["gsettings", "get", "org.gnome.shell", "favorite-apps"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return False
    if val.startswith("@as"):
        val = val[3:].strip()
    import ast
    liste = list(ast.literal_eval(val))
    if ajoute and APP not in liste:
        liste.append(APP)
    elif not ajoute and APP in liste:
        liste.remove(APP)
    else:
        return True
    nouv = "[" + ", ".join("'%s'" % a.replace("'", "\\'") for a in liste) + "]"
    return subprocess.run(["gsettings", "set", "org.gnome.shell", "favorite-apps", nouv]).returncode == 0


def kde(ajoute):
    """An icon widget just before the system tray (plasmashell scripting API, applied live).
    An existing icon widget pointing to our launcher is kept as is."""
    fichier = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "applications", APP)
    js = """
var app = "/%s", url = "file://%s", ajoute = %s, n = 0;
panels().forEach(function (p) {
  var tray = null, nos = [];
  p.widgets().forEach(function (w) {
    if (w.type == "org.kde.plasma.systemtray") tray = w;
    if (w.type == "org.kde.plasma.icon") {
      w.currentConfigGroup = ["General"];
      var u = String(w.readConfig("url", ""));
      if (u.slice(-app.length) == app) nos.push(w);
    }
  });
  if (!ajoute) { nos.forEach(function (w) { w.remove(); n++; }); return; }
  if (nos.length) { n++; return; }
  if (!tray || n) return;
  var w = p.addWidget("org.kde.plasma.icon");
  w.currentConfigGroup = ["General"];
  w.writeConfig("url", url);
  n++;
});
print(n);
""" % (APP, fichier, "true" if ajoute else "false")
    # second call: the panel rewrites AppletOrder right after addWidget, so the icon is moved before the tray afterwards
    js_ordre = """
var app = "/%s";
panels().forEach(function (p) {
  var tray = null, nous = null;
  p.widgets().forEach(function (w) {
    if (w.type == "org.kde.plasma.systemtray") tray = w;
    if (w.type == "org.kde.plasma.icon") {
      w.currentConfigGroup = ["General"];
      if (String(w.readConfig("url", "")).slice(-app.length) == app) nous = w;
    }
  });
  if (!tray || !nous) return;
  p.currentConfigGroup = ["General"];
  var ordre = String(p.readConfig("AppletOrder", "")).split(";").filter(function (x) { return x && x != String(nous.id); });
  var i = ordre.indexOf(String(tray.id));
  ordre.splice(i < 0 ? ordre.length : i, 0, String(nous.id));
  p.writeConfig("AppletOrder", ordre.join(";"));
});
""" % APP

    def evalue(script):
        return subprocess.run(["dbus-send", "--session", "--print-reply", "--dest=org.kde.plasmashell",
                               "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", "string:" + script],
                              capture_output=True, text=True, timeout=20)
    try:
        r = evalue(js)
        if ajoute and r.returncode == 0:
            import time
            time.sleep(1)
            evalue(js_ordre)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0 and (not ajoute or '"0"' not in r.stdout)


def main():
    ajoute = len(sys.argv) < 2 or sys.argv[1] != "retire"
    bureau = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    if "CINNAMON" in bureau:
        if ajoute:
            ok = cinnamon_zone(True) or cinnamon(True)
        else:
            ok = cinnamon_zone(False) and cinnamon(False)
    elif "KDE" in bureau:
        ok = kde(ajoute)
    elif "GNOME" in bureau or "UNITY" in bureau:
        ok = gnome(ajoute)
    else:
        ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
