# Stays connected to Termux:X11: without any client, the server resets and forgets the external monitor. Ends with the server.
import ctypes as C
X = C.CDLL('libX11.so.6'); X.XOpenDisplay.restype = C.c_void_p
d = X.XOpenDisplay(b':0')
e = C.create_string_buffer(256)
while d: X.XNextEvent(C.c_void_p(d), e)
