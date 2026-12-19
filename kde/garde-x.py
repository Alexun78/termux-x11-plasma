# Reste connecté à Termux:X11 : sans aucun client, le serveur se remet à zéro et oublie l'écran externe. Finit avec le serveur.
import ctypes as C
X = C.CDLL('libX11.so.6'); X.XOpenDisplay.restype = C.c_void_p
d = X.XOpenDisplay(b':0')
e = C.create_string_buffer(256)
while d: X.XNextEvent(C.c_void_p(d), e)
