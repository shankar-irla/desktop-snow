"""Everything that differs between Windows and macOS."""
import os, sys

MAC = sys.platform == "darwin"

if MAC:
    import objc, Quartz

    def _window(widget):
        return objc.objc_object(c_void_p=int(widget.winId())).window()

    def list_windows(widget):
        """App windows, front to back, in the widget's coordinates."""
        opts = Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements
        origin, out = widget.geometry().topLeft(), []
        for w in Quartz.CGWindowListCopyWindowInfo(opts, Quartz.kCGNullWindowID):
            if w.get("kCGWindowLayer") != 0 or w.get("kCGWindowOwnerPID") == os.getpid() \
                    or w.get("kCGWindowAlpha", 1) == 0:
                continue
            b = w["kCGWindowBounds"]
            l, t = b["X"] - origin.x(), b["Y"] - origin.y()
            out.append((w["kCGWindowNumber"], (l, t, l + b["Width"], t + b["Height"])))
        return out

    def foreground():
        return None  # macOS full-screen apps get their own Space

    def buttons():
        down = Quartz.CGEventSourceButtonState
        ctrl = Quartz.CGEventSourceFlagsState(0) & Quartz.kCGEventFlagMaskControl
        return bool(down(0, 0)), bool(down(0, 1)), bool(ctrl)

    def click_through(widget, on):
        _window(widget).setIgnoresMouseEvents_(on)

    def keep_on_top(widget, level=25):
        w = _window(widget)
        w.setLevel_(level)
        w.setCollectionBehavior_(1 | 16 | 256)  # all Spaces, stationary, over full screen
        w.setHasShadow_(False)

else:
    import ctypes
    from ctypes import wintypes as wt

    user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    user32.GetForegroundWindow.restype = wt.HWND
    user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND] + [ctypes.c_int] * 4 + [wt.UINT]

    def list_windows(widget):
        me = wt.RECT()
        user32.GetWindowRect(wt.HWND(int(widget.winId())), ctypes.byref(me))
        k, found = widget.devicePixelRatioF(), []

        def visit(h, _):
            pid, cloaked, r = wt.DWORD(), ctypes.c_int(0), wt.RECT()
            user32.GetWindowThreadProcessId(wt.HWND(h), ctypes.byref(pid))
            if pid.value == os.getpid() or not user32.IsWindowVisible(wt.HWND(h)) \
                    or user32.IsIconic(wt.HWND(h)):
                return True
            dwm.DwmGetWindowAttribute(wt.HWND(h), 14, ctypes.byref(cloaked), 4)
            name = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(wt.HWND(h), name, 128)
            if cloaked.value or name.value in ("Progman", "WorkerW") \
                    or user32.GetWindowLongW(wt.HWND(h), -20) & (0x20 | 0x80) \
                    or not user32.GetWindowTextLengthW(wt.HWND(h)):
                return True
            if dwm.DwmGetWindowAttribute(wt.HWND(h), 9, ctypes.byref(r), ctypes.sizeof(r)):
                user32.GetWindowRect(wt.HWND(h), ctypes.byref(r))
            found.append((h, ((r.left - me.left) / k, (r.top - me.top) / k,
                              (r.right - me.left) / k, (r.bottom - me.top) / k)))
            return True

        user32.EnumWindows(EnumProc(visit), 0)
        return found

    def foreground():
        return user32.GetForegroundWindow()

    def buttons():
        return tuple(bool(user32.GetAsyncKeyState(k) & 0x8000) for k in (0x01, 0x02, 0x11))

    def click_through(widget, on):
        h = wt.HWND(int(widget.winId()))
        ex = user32.GetWindowLongW(h, -20) | 0x08000000
        user32.SetWindowLongW(h, -20, ex | 0x20 if on else ex & ~0x20)

    def keep_on_top(widget, level=0):
        user32.SetWindowPos(int(widget.winId()), wt.HWND(-1), 0, 0, 0, 0, 0x13)


def set_capture_visible(widget, visible):
    """Whether OS screenshots and screen sharing include this overlay."""
    if MAC:
        try:
            _window(widget).setSharingType_(1 if visible else 0)
            return True
        except Exception:
            return False
    try:
        # WDA_EXCLUDEFROMCAPTURE keeps the desktop private in Win10 2004+.
        return bool(user32.SetWindowDisplayAffinity(
            wt.HWND(int(widget.winId())), 0 if visible else 0x11))
    except (AttributeError, OSError):
        return False
