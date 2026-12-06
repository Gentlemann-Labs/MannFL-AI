"""Capture a preview of the FL Studio window on Windows, on user request."""
import base64
import ctypes
from ctypes import wintypes
import io
import os
from pathlib import PureWindowsPath


def _find_fl_window():
    if os.name != 'nt':
        raise RuntimeError('FL Studio window capture currently requires Windows')
    user32=ctypes.WinDLL('user32',use_last_error=True)
    kernel32=ctypes.WinDLL('kernel32',use_last_error=True)
    user32.IsWindowVisible.argtypes=[wintypes.HWND]
    user32.IsIconic.argtypes=[wintypes.HWND]
    user32.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    kernel32.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel32.OpenProcess.restype=wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes=[wintypes.HANDLE]
    callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    candidates=[]
    @callback_type
    def visit(hwnd,_):
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd): return True
        pid=wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        process=kernel32.OpenProcess(0x1000,False,pid.value)
        if not process: return True
        try:
            path=ctypes.create_unicode_buffer(32768); size=wintypes.DWORD(len(path))
            if not kernel32.QueryFullProcessImageNameW(process,0,path,ctypes.byref(size)): return True
            exe=PureWindowsPath(path.value).name.lower()
            if exe not in ('fl64.exe','fl.exe','fl64 (scaled).exe','fl studio.exe'): return True
            rect=wintypes.RECT()
            if not user32.GetWindowRect(hwnd,ctypes.byref(rect)): return True
            width,height=rect.right-rect.left,rect.bottom-rect.top
            if width>=500 and height>=350: candidates.append((width*height,int(hwnd)))
        finally: kernel32.CloseHandle(process)
        return True
    user32.EnumWindows.argtypes=[callback_type,wintypes.LPARAM]
    if not user32.EnumWindows(visit,0): raise RuntimeError('Could not enumerate Windows applications')
    if not candidates: raise RuntimeError('Could not find a visible FL Studio window; open FL Studio and try again')
    return max(candidates)[1]


def capture_fl_window():
    try:
        from PIL import ImageGrab
    except ImportError as exc:
        raise RuntimeError('Screenshot support needs Pillow; reinstall the desktop dependencies') from exc
    hwnd=_find_fl_window()
    try:
        image=ImageGrab.grab(window=hwnd).convert('RGB')
        if image.width < 100 or image.height < 100: raise RuntimeError('FL Studio capture is empty')
        image.thumbnail((1920,1920))
        out=io.BytesIO(); image.save(out,format='JPEG',quality=85,optimize=True)
        content=out.getvalue()
    except Exception as exc:
        raise RuntimeError('Could not capture FL Studio window: %s' % exc) from exc
    if len(content)>4*1024*1024: raise RuntimeError('Screenshot is too large')
    return {'mime_type':'image/jpeg','data':base64.b64encode(content).decode('ascii')}
