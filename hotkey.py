"""Atalho global Ctrl+Shift+V no X11.

Agarra só o acorde pedido (com as variações de Caps Lock e Num Lock) e
avisa o Qt pela conexão X dedicada quando a tecla é pressionada.
Levanta RuntimeError quando não há servidor X11 ou o atalho já está
ocupado por outro aplicativo.
"""

from PyQt5.QtCore import QSocketNotifier
from Xlib import XK, X, display
from Xlib import error as XError


def register(app, callback):
    """Grab only the requested X11 chord. Qt watches the dedicated X connection."""
    try:
        d = display.Display()
    except XError.DisplayError as exc:
        raise RuntimeError(f"Não foi possível conectar ao servidor X11: {exc}") from exc
    root = d.screen().root
    key = d.keysym_to_keycode(XK.string_to_keysym("v"))
    errors = []
    for extra in (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask):
        root.grab_key(
            key,
            X.ControlMask | X.ShiftMask | extra,
            False,
            X.GrabModeAsync,
            X.GrabModeAsync,
            onerror=lambda err, req: errors.append(err) or True,
        )
    d.sync()
    if errors:
        d.close()
        raise RuntimeError("Atalho ocupado por outro aplicativo.")
    notifier = QSocketNotifier(d.fileno(), QSocketNotifier.Read, app)

    def drain(_):
        while d.pending_events():
            if d.next_event().type == X.KeyPress:
                callback()

    notifier.activated.connect(drain)
    app.aboutToQuit.connect(d.close)
    return notifier
