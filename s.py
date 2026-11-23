import ctypes
import time

try:
    x11 = ctypes.cdll.LoadLibrary('libX11.so.6')
except OSError:
    print("Error: Could not load libX11.")
    exit(1)

# Define C types to prevent 64-bit architecture memory crashes
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XOpenDisplay.restype = ctypes.c_void_p

x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
x11.XDefaultRootWindow.restype = ctypes.c_ulong

x11.XWarpPointer.argtypes = [
    ctypes.c_void_p,  # display
    ctypes.c_ulong,   # src_w
    ctypes.c_ulong,   # dest_w
    ctypes.c_int,     # src_x
    ctypes.c_int,     # src_y
    ctypes.c_uint,    # src_width
    ctypes.c_uint,    # src_height
    ctypes.c_int,     # dest_x
    ctypes.c_int      # dest_y
]
x11.XWarpPointer.restype = ctypes.c_int

x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XCloseDisplay.argtypes = [ctypes.c_void_p]


def move_mouse_relative(dx, dy):
    display = x11.XOpenDisplay(None)
    if not display:
        print("Error: Unable to open X Display. Check if you are in a Wayland session.")
        return False

    x11.XWarpPointer(display, 0, 0, 0, 0, 0, 0, dx, dy)
    x11.XFlush(display)
    x11.XCloseDisplay(display)
    return True


print("Na9a 🐪... ")

try:
    while True:
        move_mouse_relative(5, 0)
        time.sleep(1)
        move_mouse_relative(-5, 0)
        
        time.sleep(60)

except KeyboardInterrupt:
    print("\nScript stopped.")
