#!/usr/bin/env python3
"""Clavier complet — full on-screen keyboard for Linux, any keyboard layout.
Clavier visuel complet pour Linux, toutes dispositions.

Keys are sent through a uinput virtual keyboard (python-evdev): the system sees a real keyboard and
applies its own layout. Key labels are read from the active XKB layout (libxkbcommon), so they always
match what will be typed (AZERTY, QWERTY, QWERTZ, …). Interface texts follow the system language.

Modifiers (Shift, Ctrl, Alt, AltGr): 1 click = next key only, 2 clicks = locked, 3 clicks = released.

Layout override: CLAVIER_LAYOUT=de  or  CLAVIER_LAYOUT="fr(oss)"  or  --layout de
"""
import ctypes
import ctypes.util
import locale
import os
import re
import signal
import socket
import subprocess
import sys

from evdev import UInput, ecodes as e
# avoid a 2 s wait: evdev polls for the /dev/input/eventX node it created (unreadable for us, and useless)
UInput._find_device = lambda self, *a, **kw: None
from PySide6.QtCore import Qt, QTimer, QSocketNotifier
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget, QGridLayout, QPushButton, QSizePolicy, QLabel

# ---------------------------------------------------------------- interface language
def _langue():
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        v = os.environ.get(var)
        if v:
            return v.split(":")[0][:2].lower()
    return (locale.getlocale()[0] or "en")[:2].lower()

LANGUE = _langue()

# names of the non-character keys: code -> {language: label}; "en" is the fallback
NOMS = {
    e.KEY_ESC: {"en": "Esc", "fr": "Échap", "de": "Esc", "es": "Esc", "it": "Esc", "pt": "Esc"},
    e.KEY_SYSRQ: {"en": "PrtSc", "fr": "Impr", "de": "Druck", "es": "ImpPt", "it": "Stamp", "pt": "PrtSc"},
    e.KEY_SCROLLLOCK: {"en": "ScrLk", "fr": "Arrêt\ndéfil", "de": "Rollen", "es": "BloqDespl", "it": "BlocScorr", "pt": "ScrLk"},
    e.KEY_PAUSE: {"en": "Pause", "fr": "Pause", "de": "Pause", "es": "Pausa", "it": "Pausa", "pt": "Pause"},
    e.KEY_INSERT: {"en": "Ins", "fr": "Inser", "de": "Einfg", "es": "Insert", "it": "Ins", "pt": "Insert"},
    e.KEY_HOME: {"en": "Home", "fr": "Début", "de": "Pos1", "es": "Inicio", "it": "Home", "pt": "Home"},
    e.KEY_PAGEUP: {"en": "PgUp", "fr": "Pg↑", "de": "Bild↑", "es": "RePág", "it": "PagSu", "pt": "PgUp"},
    e.KEY_DELETE: {"en": "Del", "fr": "Suppr", "de": "Entf", "es": "Supr", "it": "Canc", "pt": "Del"},
    e.KEY_END: {"en": "End", "fr": "Fin", "de": "Ende", "es": "Fin", "it": "Fine", "pt": "End"},
    e.KEY_PAGEDOWN: {"en": "PgDn", "fr": "Pg↓", "de": "Bild↓", "es": "AvPág", "it": "PagGiù", "pt": "PgDn"},
    e.KEY_BACKSPACE: {"en": "⌫"},
    e.KEY_TAB: {"en": "Tab ↹"},
    e.KEY_ENTER: {"en": "Enter ⏎", "fr": "Entrée ⏎", "de": "⏎", "es": "Intro ⏎", "it": "Invio ⏎", "pt": "Enter ⏎"},
    e.KEY_CAPSLOCK: {"en": "Caps", "fr": "Verr.Maj", "de": "Feststell", "es": "BloqMayús", "it": "BlocMaiusc", "pt": "Caps"},
    e.KEY_LEFTSHIFT: {"en": "Shift ⇧", "fr": "Maj ⇧", "de": "⇧", "es": "Mayús ⇧", "it": "Maiusc ⇧", "pt": "Shift ⇧"},
    e.KEY_RIGHTSHIFT: {"en": "Shift ⇧", "fr": "Maj ⇧", "de": "⇧", "es": "Mayús ⇧", "it": "Maiusc ⇧", "pt": "Shift ⇧"},
    e.KEY_LEFTCTRL: {"en": "Ctrl", "de": "Strg"},
    e.KEY_RIGHTCTRL: {"en": "Ctrl", "de": "Strg"},
    e.KEY_LEFTMETA: {"en": "⊞"},
    e.KEY_LEFTALT: {"en": "Alt"},
    e.KEY_RIGHTALT: {"en": "AltGr"},
    e.KEY_COMPOSE: {"en": "☰"},
    e.KEY_SPACE: {"en": ""},
    e.KEY_UP: {"en": "↑"}, e.KEY_DOWN: {"en": "↓"}, e.KEY_LEFT: {"en": "←"}, e.KEY_RIGHT: {"en": "→"},
}
NOMS.update({getattr(e, f"KEY_F{i}"): {"en": f"F{i}"} for i in range(1, 13)})

def nom(code):
    n = NOMS[code]
    return n.get(LANGUE, n["en"])

TITRE = {"fr": "Clavier complet", "de": "Bildschirmtastatur", "es": "Teclado en pantalla",
         "it": "Tastiera su schermo", "pt": "Teclado na tela"}.get(LANGUE, "On-screen keyboard")

# ---------------------------------------------------------------- physical layout (ISO, 105 keys)
# each row = (main block 15 units wide, right block 3 units); a key = (evdev code, width); None = gap
def K(code, w=1.0):
    return (code, w)

VIDE = lambda w=1.0: (None, w)
L = lambda s: [K(getattr(e, "KEY_" + c)) for c in s.split()]

LIGNES = [
    ([K(e.KEY_ESC), VIDE(.5)] + L("F1 F2 F3 F4") + [VIDE(.5)] + L("F5 F6 F7 F8") + [VIDE(.5)] + L("F9 F10 F11 F12"),
     L("SYSRQ SCROLLLOCK PAUSE")),
    (L("GRAVE 1 2 3 4 5 6 7 8 9 0 MINUS EQUAL") + [K(e.KEY_BACKSPACE, 2)], L("INSERT HOME PAGEUP")),
    ([K(e.KEY_TAB, 1.5)] + L("Q W E R T Y U I O P LEFTBRACE RIGHTBRACE") + [K(e.KEY_ENTER, 1.5)],
     L("DELETE END PAGEDOWN")),
    ([K(e.KEY_CAPSLOCK, 1.75)] + L("A S D F G H J K L SEMICOLON APOSTROPHE BACKSLASH") + [K(e.KEY_ENTER, 1.25)], []),
    ([K(e.KEY_LEFTSHIFT, 1.25)] + L("102ND Z X C V B N M COMMA DOT SLASH") + [K(e.KEY_RIGHTSHIFT, 2.75)],
     [VIDE(), K(e.KEY_UP), VIDE()]),
    ([K(e.KEY_LEFTCTRL, 1.25), K(e.KEY_LEFTMETA, 1.25), K(e.KEY_LEFTALT, 1.25), K(e.KEY_SPACE, 7.5),
      K(e.KEY_RIGHTALT, 1.25), K(e.KEY_COMPOSE, 1.25), K(e.KEY_RIGHTCTRL, 1.25)],
     L("LEFT DOWN RIGHT")),
]
TOUTES = [c for principal, droite in LIGNES for c, w in principal + droite if c is not None]

MODIFS = {e.KEY_LEFTSHIFT: "maj", e.KEY_RIGHTSHIFT: "maj", e.KEY_LEFTCTRL: "ctrl", e.KEY_RIGHTCTRL: "ctrl",
          e.KEY_LEFTALT: "alt", e.KEY_RIGHTALT: "altgr"}
CODE_MODIF = {"maj": e.KEY_LEFTSHIFT, "ctrl": e.KEY_LEFTCTRL, "alt": e.KEY_LEFTALT, "altgr": e.KEY_RIGHTALT}

# ---------------------------------------------------------------- active layout detection
def _cmd(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""

def _parse(spec):
    """'fr(oss)' / 'fr+oss' / 'fr' -> ('fr', 'oss')"""
    m = re.match(r"\s*([\w-]+)\s*(?:[(+]\s*([\w-]+)\s*\)?)?", spec or "")
    return (m.group(1), m.group(2) or "") if m else ("us", "")

def _groupe_x11():
    """Index of the active layout group on X11 (XkbGetState)."""
    try:
        x = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XkbGetState.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p]
        x.XCloseDisplay.argtypes = [ctypes.c_void_p]
        d = x.XOpenDisplay(None)
        if not d:
            return 0
        etat = ctypes.create_string_buffer(32)
        ok = x.XkbGetState(d, 0x100, etat) == 0          # XkbUseCoreKbd
        x.XCloseDisplay(d)
        return etat.raw[0] if ok else 0
    except OSError:
        return 0

def disposition_active():
    """Return (layout, variant) of the layout currently in use."""
    force = os.environ.get("CLAVIER_LAYOUT")
    if force:
        return _parse(force)
    bureau = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    session = os.environ.get("XDG_SESSION_TYPE", "")
    if "KDE" in bureau:                                    # Plasma (Wayland or X11)
        idx = re.search(r"\d+", _cmd("gdbus", "call", "--session", "--dest", "org.kde.keyboard", "--object-path",
                                     "/Layouts", "--method", "org.kde.KeyboardLayouts.getLayout"))
        lst = re.findall(r"\('([^']*)', '([^']*)'", _cmd("gdbus", "call", "--session", "--dest", "org.kde.keyboard",
                                                         "--object-path", "/Layouts", "--method",
                                                         "org.kde.KeyboardLayouts.getLayoutsList"))
        if idx and lst:
            i = min(int(idx.group()), len(lst) - 1)
            variante = ""
            try:
                with open(os.path.expanduser("~/.config/kxkbrc"), encoding="utf-8") as f:
                    m = re.search(r"^VariantList=(.*)$", f.read(), re.M)
                variantes = m.group(1).split(",") if m else []
                variante = variantes[i] if i < len(variantes) else ""
            except OSError:
                pass
            return lst[i][0], variante
    if session == "x11":                                   # Cinnamon, MATE, XFCE, GNOME on Xorg…
        q = _cmd("setxkbmap", "-query")
        lay = re.search(r"^layout:\s*(\S+)", q, re.M)
        var = re.search(r"^variant:\s*(\S+)", q, re.M)
        if lay:
            lays = lay.group(1).split(",")
            vars_ = var.group(1).split(",") if var else []
            g = min(_groupe_x11(), len(lays) - 1)
            return lays[g], (vars_[g] if g < len(vars_) else "")
    if "GNOME" in bureau or "UNITY" in bureau:             # GNOME on Wayland
        for cle in ("mru-sources", "sources"):
            m = re.search(r"\('xkb', '([^']+)'\)", _cmd("gsettings", "get", "org.gnome.desktop.input-sources", cle))
            if m:
                return _parse(m.group(1))
    q = _cmd("localectl", "status")                        # system default
    lay = re.search(r"X11 Layout:\s*([^\s,]+)", q)
    var = re.search(r"X11 Variant:\s*([^\s,]+)", q)
    if lay:
        return lay.group(1), (var.group(1) if var else "")
    return "us", ""

# ---------------------------------------------------------------- key labels from XKB (libxkbcommon)
class _Noms(ctypes.Structure):
    _fields_ = [(n, ctypes.c_char_p) for n in ("rules", "model", "layout", "variant", "options")]

MORTES = {"grave": "`", "acute": "´", "circumflex": "^", "tilde": "~", "diaeresis": "¨", "cedilla": "¸",
          "abovering": "°", "caron": "ˇ", "macron": "¯", "breve": "˘", "doubleacute": "˝", "ogonek": "˛",
          "abovedot": "˙", "stroke": "/", "currency": "¤", "greek": "µ"}

class Xkb:
    def __init__(self):
        lib = ctypes.CDLL(ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0")
        lib.xkb_context_new.restype = ctypes.c_void_p
        lib.xkb_context_new.argtypes = [ctypes.c_int]
        lib.xkb_keymap_new_from_names.restype = ctypes.c_void_p
        lib.xkb_keymap_new_from_names.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Noms), ctypes.c_int]
        lib.xkb_keymap_unref.argtypes = [ctypes.c_void_p]
        lib.xkb_keymap_key_get_syms_by_level.restype = ctypes.c_int
        lib.xkb_keymap_key_get_syms_by_level.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
                                                         ctypes.c_uint32, ctypes.POINTER(ctypes.POINTER(ctypes.c_uint32))]
        lib.xkb_keysym_to_utf32.restype = ctypes.c_uint32
        lib.xkb_keysym_to_utf32.argtypes = [ctypes.c_uint32]
        lib.xkb_keysym_get_name.argtypes = [ctypes.c_uint32, ctypes.c_char_p, ctypes.c_size_t]
        self.lib = lib
        self.ctx = lib.xkb_context_new(0)

    def _texte(self, sym):
        u = self.lib.xkb_keysym_to_utf32(sym)
        if u >= 0x20 and u != 0x7F:
            return chr(u)
        buf = ctypes.create_string_buffer(64)
        self.lib.xkb_keysym_get_name(sym, buf, 64)
        n = buf.value.decode()
        if n.startswith("dead_"):
            return MORTES.get(n[5:], n[5:6])
        return None

    def etiquettes(self, layout, variant):
        """{evdev code: (base, shift, altgr)} for the character keys of this layout, or None."""
        noms = _Noms(b"evdev", b"pc105", layout.encode(), (variant or "").encode(), b"")
        km = self.lib.xkb_keymap_new_from_names(self.ctx, ctypes.byref(noms), 0)
        if not km:
            return None
        res = {}
        try:
            for code in TOUTES:
                if code in NOMS:
                    continue
                niv = []
                for level in range(3):
                    p = ctypes.POINTER(ctypes.c_uint32)()
                    n = self.lib.xkb_keymap_key_get_syms_by_level(km, code + 8, 0, level, ctypes.byref(p))
                    niv.append(self._texte(p[0]) if n > 0 else None)
                base, sh, ag = niv
                res[code] = (base or "", sh if sh != base else None, ag if ag not in (base, sh) else None)
        finally:
            self.lib.xkb_keymap_unref(km)
        return res

# ---------------------------------------------------------------- window
STYLE = """
QWidget#fond { background: #1e1f22; }
QPushButton { background: #3a3c42; color: #f0f0f0; border: 1px solid #50535a; border-radius: 6px;
              font-size: 15px; min-height: 40px; padding: 0 2px; }
QPushButton:pressed { background: #5b8def; }
QPushButton[etat="1"] { background: #3d6bc4; }
QPushButton[etat="2"] { background: #c47a1e; }
QPushButton[petit="1"] { font-size: 12px; }
QLabel#dispo { color: #8b8f98; font-size: 13px; }
"""


class Clavier(QWidget):
    def __init__(self, xkb=None):
        super().__init__(None, Qt.WindowDoesNotAcceptFocus | Qt.WindowStaysOnTopHint)
        self.setObjectName("fond")
        self.setWindowTitle(TITRE)
        self.setStyleSheet(STYLE)
        self.ui = UInput({e.EV_KEY: sorted(set(TOUTES))}, name="clavier-complet")
        self.etat = {m: 0 for m in CODE_MODIF}       # 0 released, 1 next key, 2 locked
        self.caps = False
        self.boutons = []                           # (button, code, fixed label)
        self.labels = {}                            # code -> (base, shift, altgr)
        try:
            self.xkb = xkb or Xkb()
        except OSError:
            self.xkb = None
        g = QGridLayout(self)                       # grid in quarter key units
        g.setContentsMargins(6, 6, 6, 6)
        g.setSpacing(4)
        Q = 4
        for col in range(int((15 + 0.5 + 3) * Q)):
            g.setColumnStretch(col, 1)
        for r, (principal, droite) in enumerate(LIGNES):
            g.setRowStretch(r, 1)
            for depart, touches in ((0, principal), (int(15.5 * Q), droite)):
                x = depart
                for code, w in touches:
                    n = int(round(w * Q))
                    if code is not None:
                        b = QPushButton()
                        b.setFocusPolicy(Qt.NoFocus)
                        b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
                        b.pressed.connect(lambda c=code: self.appui(c))
                        b.released.connect(lambda c=code: self.relache(c))
                        g.addWidget(b, r, x, 1, n)
                        fixe = "⏎" if code == e.KEY_ENTER and r == 3 else None   # lower half of the ISO Enter key
                        self.boutons.append((b, code, fixe))
                    x += n
        self.dispo = QLabel(objectName="dispo", alignment=Qt.AlignCenter)   # active layout, under Del/End/PgDn
        g.addWidget(self.dispo, 3, int(15.5 * Q), 1, 3 * Q)
        self.resize(1300, 340)
        self.courante = None
        self.verifie_disposition()
        self.minuteur = QTimer(self, interval=1500, timeout=self.verifie_disposition)   # follow layout switches
        self.resident = False       # True: closing only hides the window, the next click shows it instantly

    def showEvent(self, ev):
        self.verifie_disposition()
        self.minuteur.start()       # layout polling only while visible
        super().showEvent(ev)

    def hideEvent(self, ev):
        self.minuteur.stop()
        super().hideEvent(ev)

    def relache_modificateurs(self):
        for code in CODE_MODIF.values():
            self.envoie(code, 0)
        self.etat = {m: 0 for m in CODE_MODIF}
        self.maj_affichage()

    def bascule(self):
        """Show / hide (sent by the launcher with SIGUSR1)."""
        if self.isVisible():
            self.relache_modificateurs()
            self.hide()
        else:
            self.show()
            self.raise_()

    def verifie_disposition(self):
        d = disposition_active()
        if d == self.courante:
            return
        self.courante = d
        lab = self.xkb.etiquettes(*d) if self.xkb else None
        if lab is None and self.xkb:
            lab = self.xkb.etiquettes("us", "")
        self.labels = lab or {}
        self.dispo.setText(d[0].upper() + (f"\n{d[1]}" if d[1] else ""))
        self.maj_affichage()

    def envoie(self, code, val):
        self.ui.write(e.EV_KEY, code, val)
        self.ui.syn()

    def appui(self, code):
        if code in MODIFS:
            return                                  # handled on release (toggle)
        for m, s in self.etat.items():
            if s:
                self.envoie(CODE_MODIF[m], 1)
        self.envoie(code, 1)

    def relache(self, code):
        if code in MODIFS:
            m = MODIFS[code]
            self.etat[m] = (self.etat[m] + 1) % 3
            self.maj_affichage()
            return
        self.envoie(code, 0)
        for m, s in self.etat.items():
            if s:
                self.envoie(CODE_MODIF[m], 0)
            if s == 1:
                self.etat[m] = 0
        if code == e.KEY_CAPSLOCK:
            self.caps = not self.caps
        self.maj_affichage()

    def maj_affichage(self):
        maj, altgr = self.etat["maj"] > 0, self.etat["altgr"] > 0
        for b, code, fixe in self.boutons:
            if fixe:
                lab, sh, ag = fixe, None, None
            elif code in NOMS:
                lab, sh, ag = nom(code), None, None
            else:
                lab, sh, ag = self.labels.get(code, ("", None, None))
            if code in MODIFS:
                b.setProperty("etat", str(self.etat[MODIFS[code]]))
            elif code == e.KEY_CAPSLOCK:
                b.setProperty("etat", "2" if self.caps else "0")
            texte = lab
            if altgr and ag:
                texte = ag
            elif sh and (maj != (self.caps and len(lab) == 1 and lab.isalpha())):
                texte = sh
            b.setProperty("petit", "1" if len(texte) > 3 or "\n" in texte else "0")
            b.setText(texte.replace("&", "&&"))
            b.style().unpolish(b)
            b.style().polish(b)

    def closeEvent(self, ev):
        self.relache_modificateurs()
        if self.resident:
            ev.ignore()
            self.hide()
        else:
            super().closeEvent(ev)


if __name__ == "__main__":
    if "--layout" in sys.argv:
        i = sys.argv.index("--layout")
        if i + 1 < len(sys.argv):
            os.environ["CLAVIER_LAYOUT"] = sys.argv[i + 1]
    QGuiApplication.setDesktopFileName("clavier-complet")
    app = QApplication(sys.argv)
    app.setApplicationName("clavier-complet")
    w = Clavier()
    w.resident = True
    app.setQuitOnLastWindowClosed(False)
    app.aboutToQuit.connect(lambda: (w.relache_modificateurs(), w.ui.close()))

    # Unix signals reach Qt through a socket: SIGUSR1 = show/hide, SIGTERM/SIGINT = quit
    lecture, ecriture = socket.socketpair()
    lecture.setblocking(False)
    ecriture.setblocking(False)
    signal.set_wakeup_fd(ecriture.fileno())
    for sig in (signal.SIGUSR1, signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *a: None)

    def recu():
        for n in lecture.recv(64):
            if n == signal.SIGUSR1:
                w.bascule()
            elif n in (signal.SIGTERM, signal.SIGINT):
                app.quit()
    notif = QSocketNotifier(lecture.fileno(), QSocketNotifier.Read)
    notif.activated.connect(recu)

    if "--cache" not in sys.argv:        # --cache: start hidden (session autostart), shown on the first click
        w.show()
    sys.exit(app.exec())
