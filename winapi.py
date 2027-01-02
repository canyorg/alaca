# SPDX-License-Identifier: MIT
"""The few things Windows does differently: toasts, sound, topmost, single instance."""

import ctypes as C
import os
import subprocess
import sys
import winreg
import winsound
from ctypes import wintypes as W
from pathlib import Path
from xml.sax.saxutils import escape

user32 = C.WinDLL("user32", use_last_error=True)
kernel32 = C.WinDLL("kernel32", use_last_error=True)
kernel32.CreateEventW.restype = W.HANDLE
kernel32.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
kernel32.SetEvent.argtypes = [W.HANDLE]
kernel32.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
user32.SetWindowPos.argtypes = [W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT]
_event = None


def first_instance(app_id):
    """False if Alaca already runs; then that one is asked to show its window."""
    global _event
    _event = kernel32.CreateEventW(None, False, False, f"Local\\{app_id}.show")
    if C.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        user32.AllowSetForegroundWindow(-1)
        kernel32.SetEvent(_event)
        return False
    return True


def show_requested():
    return bool(_event) and kernel32.WaitForSingleObject(_event, 0) == 0


def register(app_id, name, icon):
    """Gives toasts our name and icon, and the taskbar its own group."""
    C.windll.shell32.SetCurrentProcessExplicitAppUserModelID(C.c_wchar_p(app_id))
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Classes\AppUserModelId\{app_id}") as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, name)
            if Path(icon).exists():
                winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, str(icon))
    except OSError:
        pass


_TOAST = """
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType=WindowsRuntime] > $null
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml($env:ALACA_TOAST)
$t = [Windows.UI.Notifications.ToastNotification]::new($x)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:ALACA_ID).Show($t)
"""


def toast(app_id, title, body):
    # The text travels in an environment variable, so it can never run as a command.
    xml = (f'<toast><visual><binding template="ToastGeneric"><text>{escape(title)}</text>'
           f'<text>{escape(body)}</text></binding></visual><audio silent="true"/></toast>')
    return subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", _TOAST],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env={**os.environ, "ALACA_TOAST": xml, "ALACA_ID": app_id},
                            creationflags=subprocess.CREATE_NO_WINDOW)


def ring(wav):
    try:
        winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
    except RuntimeError:  # no sound device
        winsound.MessageBeep()


def silence():
    winsound.PlaySound(None, 0)


def own_windows():
    found = []

    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def visit(hwnd, _):
        pid = W.DWORD()
        user32.GetWindowThreadProcessId(hwnd, C.byref(pid))
        if pid.value == os.getpid() and user32.IsWindowVisible(hwnd) and not user32.GetWindow(hwnd, 4):
            text = C.create_unicode_buffer(64)
            user32.GetWindowTextW(hwnd, text, 64)
            if text.value == "Alaca":
                found.append(hwnd)
        return True
    user32.EnumWindows(visit, 0)
    return found


def autostart(on=None):
    run = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, run, 0, winreg.KEY_READ | winreg.KEY_WRITE) as k:
        if on:
            script = "" if getattr(sys, "frozen", False) else f' "{Path(__file__).with_name("alaca.py")}"'
            winreg.SetValueEx(k, "Alaca", 0, winreg.REG_SZ, f'"{sys.executable}"{script}')
        elif on is not None:
            try:
                winreg.DeleteValue(k, "Alaca")
            except FileNotFoundError:
                pass
        try:
            winreg.QueryValueEx(k, "Alaca")
            return True
        except FileNotFoundError:
            return False


def set_topmost(on):
    for hwnd in own_windows():
        user32.SetWindowPos(hwnd, W.HWND(-1 if on else -2), 0, 0, 0, 0, 0x0013)  # no size, move or focus


def is_topmost():
    return any(user32.GetWindowLongW(h, -20) & 0x8 for h in own_windows())


def place():
    for hwnd in own_windows():
        r = W.RECT()
        user32.GetWindowRect(hwnd, C.byref(r))
        return [r.left, r.top]
    return []


def move(x, y):
    for hwnd in own_windows():
        r = W.RECT()
        user32.GetWindowRect(hwnd, C.byref(r))
        new = W.RECT(x, y, x + r.right - r.left, y + r.bottom - r.top)
        if user32.MonitorFromRect(C.byref(new), 0):  # not onto a screen that is gone
            user32.SetWindowPos(hwnd, None, x, y, 0, 0, 0x0015)  # no size, order or focus
