#!/usr/bin/env python3
"""Clavier visuel complet AZERTY (F1-F12, Ctrl, Alt, AltGr, flèches…) pour KDE Wayland.

Les touches sont envoyées via un clavier virtuel uinput (python-evdev) : le système
les voit comme un vrai clavier, donc la disposition FR s'applique normalement.
La fenêtre ne prend pas le focus grâce à une règle KWin (classe « clavier-complet »).
Modificateurs (Maj, Ctrl, Alt, AltGr) : 1 clic = pour la touche suivante,
2 clics = verrouillé, 3 clics = relâché.
"""
import sys
from evdev import UInput, ecodes as e
# évite 2 s d'attente : evdev cherche le nœud /dev/input/eventX créé (illisible pour nous, et inutile)
UInput._find_device = lambda self, *a, **kw: None
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget, QGridLayout, QPushButton, QSizePolicy

# (étiquette, étiquette Maj, étiquette AltGr, code, largeur)
def k(lab, code, w=1.0, sh=None, ag=None):
    return (lab, sh, ag, code, w)

VIDE = lambda w=1.0: (None, None, None, None, w)   # espace vide

# bloc principal (15 unités de large) + bloc de droite (3 touches) comme un clavier de PC
LIGNES = [
    ([k("Échap", e.KEY_ESC), VIDE(0.5)] + [k(f"F{i}", getattr(e, f"KEY_F{i}")) for i in range(1, 5)] + [VIDE(0.5)]
     + [k(f"F{i}", getattr(e, f"KEY_F{i}")) for i in range(5, 9)] + [VIDE(0.5)]
     + [k(f"F{i}", getattr(e, f"KEY_F{i}")) for i in range(9, 13)],
     [k("Impr", e.KEY_SYSRQ), k("Arrêt défil", e.KEY_SCROLLLOCK), k("Pause", e.KEY_PAUSE)]),
    ([k("²", e.KEY_GRAVE), k("&", e.KEY_1, sh="1"), k("é", e.KEY_2, sh="2", ag="~"), k('"', e.KEY_3, sh="3", ag="#"),
      k("'", e.KEY_4, sh="4", ag="{"), k("(", e.KEY_5, sh="5", ag="["), k("-", e.KEY_6, sh="6", ag="|"),
      k("è", e.KEY_7, sh="7", ag="`"), k("_", e.KEY_8, sh="8", ag="\\"), k("ç", e.KEY_9, sh="9", ag="^"),
      k("à", e.KEY_0, sh="0", ag="@"), k(")", e.KEY_MINUS, sh="°", ag="]"), k("=", e.KEY_EQUAL, sh="+", ag="}"),
      k("⌫", e.KEY_BACKSPACE, 2)],
     [k("Inser", e.KEY_INSERT), k("Début", e.KEY_HOME), k("Pg↑", e.KEY_PAGEUP)]),
    ([k("Tab ↹", e.KEY_TAB, 1.5)] + [k(c, getattr(e, "KEY_" + p), sh=c.upper(), ag="€" if c == "e" else None)
      for c, p in zip("azertyuiop", "QWERTYUIOP")]
     + [k("^", e.KEY_LEFTBRACE, sh="¨"), k("$", e.KEY_RIGHTBRACE, sh="£", ag="¤"), k("Entrée ⏎", e.KEY_ENTER, 1.5)],
     [k("Suppr", e.KEY_DELETE), k("Fin", e.KEY_END), k("Pg↓", e.KEY_PAGEDOWN)]),
    ([k("Verr.Maj", e.KEY_CAPSLOCK, 1.75)] + [k(c, getattr(e, "KEY_" + p), sh=c.upper()) for c, p in
      zip("qsdfghjkl", "ASDFGHJKL")]
     + [k("m", e.KEY_SEMICOLON, sh="M"), k("ù", e.KEY_APOSTROPHE, sh="%"), k("*", e.KEY_BACKSLASH, sh="µ"),
        k("⏎", e.KEY_ENTER, 1.25)],
     []),
    ([k("Maj ⇧", e.KEY_LEFTSHIFT, 1.25), k("<", e.KEY_102ND, sh=">")]
     + [k(c, getattr(e, "KEY_" + p), sh=c.upper()) for c, p in zip("wxcvbn", "ZXCVBN")]
     + [k(",", e.KEY_M, sh="?"), k(";", e.KEY_COMMA, sh="."), k(":", e.KEY_DOT, sh="/"), k("!", e.KEY_SLASH, sh="§"),
        k("Maj ⇧", e.KEY_RIGHTSHIFT, 2.75)],
     [VIDE(), k("↑", e.KEY_UP), VIDE()]),
    ([k("Ctrl", e.KEY_LEFTCTRL, 1.25), k("⊞", e.KEY_LEFTMETA, 1.25), k("Alt", e.KEY_LEFTALT, 1.25),
      k("", e.KEY_SPACE, 7.5), k("AltGr", e.KEY_RIGHTALT, 1.25), k("☰", e.KEY_COMPOSE, 1.25), k("Ctrl", e.KEY_RIGHTCTRL, 1.25)],
     [k("←", e.KEY_LEFT), k("↓", e.KEY_DOWN), k("→", e.KEY_RIGHT)]),
]
TOUTES = [t for principal, droite in LIGNES for t in principal + droite if t[3] is not None]

MODIFS = {e.KEY_LEFTSHIFT: "maj", e.KEY_RIGHTSHIFT: "maj", e.KEY_LEFTCTRL: "ctrl", e.KEY_RIGHTCTRL: "ctrl",
          e.KEY_LEFTALT: "alt", e.KEY_RIGHTALT: "altgr"}
CODE_MODIF = {"maj": e.KEY_LEFTSHIFT, "ctrl": e.KEY_LEFTCTRL, "alt": e.KEY_LEFTALT, "altgr": e.KEY_RIGHTALT}

STYLE = """
QWidget#fond { background: #1e1f22; }
QPushButton { background: #3a3c42; color: #f0f0f0; border: 1px solid #50535a; border-radius: 6px;
              font-size: 15px; min-height: 40px; padding: 0 2px; }
QPushButton:pressed { background: #5b8def; }
QPushButton[etat="1"] { background: #3d6bc4; }
QPushButton[etat="2"] { background: #c47a1e; }
QPushButton[petit="1"] { font-size: 12px; }
"""


class Clavier(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowDoesNotAcceptFocus | Qt.WindowStaysOnTopHint)
        self.setObjectName("fond")
        self.setWindowTitle("Clavier complet")
        self.setStyleSheet(STYLE)
        codes = {t[3] for t in TOUTES}
        self.ui = UInput({e.EV_KEY: sorted(codes)}, name="clavier-complet")
        self.etat = {m: 0 for m in CODE_MODIF}       # 0 relâché, 1 touche suivante, 2 verrouillé
        self.caps = False
        self.boutons = []
        g = QGridLayout(self)                       # grille en quarts d'unité de touche
        g.setContentsMargins(6, 6, 6, 6)
        g.setSpacing(4)
        Q = 4
        for col in range(int((15 + 0.5 + 3) * Q)):
            g.setColumnStretch(col, 1)
        for r, (principal, droite) in enumerate(LIGNES):
            g.setRowStretch(r, 1)
            for depart, touches in ((0, principal), (int(15.5 * Q), droite)):
                x = depart
                for lab, sh, ag, code, w in touches:
                    n = int(round(w * Q))
                    if code is not None:
                        b = QPushButton(lab.replace("&", "&&"))
                        b.setFocusPolicy(Qt.NoFocus)
                        b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
                        if len(lab) > 3:
                            b.setProperty("petit", "1")
                        b.pressed.connect(lambda c=code: self.appui(c))
                        b.released.connect(lambda c=code: self.relache(c))
                        g.addWidget(b, r, x, 1, n)
                        self.boutons.append((b, lab, sh, ag, code))
                    x += n
        self.resize(1300, 340)

    def envoie(self, code, val):
        self.ui.write(e.EV_KEY, code, val)
        self.ui.syn()

    def appui(self, code):
        if code in MODIFS:
            return                                  # géré au relâchement (bascule)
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
        for b, lab, sh, ag, code in self.boutons:
            if code in MODIFS:
                b.setProperty("etat", str(self.etat[MODIFS[code]]))
            elif code == e.KEY_CAPSLOCK:
                b.setProperty("etat", "2" if self.caps else "0")
            texte = lab
            if altgr and ag:
                texte = ag
            elif sh and (maj != (self.caps and len(lab) == 1 and lab.isalpha())):
                texte = sh
            b.setText(texte.replace("&", "&&"))
            b.style().unpolish(b)
            b.style().polish(b)

    def closeEvent(self, ev):
        for code in CODE_MODIF.values():
            self.envoie(code, 0)
        self.ui.close()
        super().closeEvent(ev)


if __name__ == "__main__":
    QGuiApplication.setDesktopFileName("clavier-complet")
    app = QApplication(sys.argv)
    app.setApplicationName("clavier-complet")
    w = Clavier()
    w.show()
    sys.exit(app.exec())
