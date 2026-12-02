#!/usr/bin/env python3
"""Dependency-free, process-whitelisted Windows desktop MCP server for HOI4 testing.

Security model:
- Local stdio MCP JSON-RPC only; no network sockets, no telemetry, no external pip packages.
- Strict process whitelist: only windows owned by HOI4, Paradox Launcher, or Steam
  (`hoi4.exe`, `dowser.exe`, `paradox launcher.exe`, `steam.exe`, `steamwebhelper.exe`)
  may be listed, captured, focused, or receive mouse/keyboard input.
- Captures are restricted to verified target window bounds (never full-desktop scraping
  of unrelated applications).
- Every input action re-verifies target process identity, foreground ownership, window
  client-area bounds, and a top-left corner emergency failsafe (x <= 4, y <= 4).
- Separate from the read-only `hoi4_local` MCP server (`hoi4_mcp.py`) by design:
  opt-in only, disabled by default, and intended strictly for user-authorized HOI4 tests.
"""

from __future__ import annotations

import base64
import binascii
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import time
from typing import Any
import zlib

_SERVER_DIR = str(Path(__file__).resolve().parent)
if _SERVER_DIR not in sys.path:
    sys.path.insert(0, _SERVER_DIR)

from hoi4_console_catalog import (  # noqa: E402
    CATEGORIES as CONSOLE_CATEGORIES,
    inspect_console_command,
    lookup_console_commands,
)


SERVER_NAME = "hoi4-desktop-control"
SERVER_VERSION = "1.1.0"
LATEST_PROTOCOL = "2025-11-25"
SUPPORTED_PROTOCOLS = {
    "2024-11-05",
    "2025-03-26",
    "2025-06-18",
    "2025-11-25",
}
MAX_MESSAGE_BYTES = 4 * 1024 * 1024
MAX_CAPTURE_FILES = 20
MAX_CACHED_CAPTURES = 8
MAX_CACHED_ZOOMS = 16
HOI4_STEAM_APP_ID = "394360"

ALLOWED_PROCESSES = frozenset(
    {
        "hoi4.exe",
        "dowser.exe",
        "paradox launcher.exe",
        "steam.exe",
        "steamwebhelper.exe",
    }
)
HOI4_GAME_PROCESSES = frozenset({"hoi4.exe"})

# MCP stdio must always be UTF-8 regardless of Windows console code page.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="strict", newline="\n")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace", newline="\n")


class ToolInputError(ValueError):
    """Actionable validation, whitelist, or local-desktop error."""


IS_WINDOWS = sys.platform == "win32"


# ---------------------------------------------------------------------------
# Pure-Python PNG encoder & nearest/box downscaler (zero external packages)
# ---------------------------------------------------------------------------


def downsample_rgb(
    rgb: bytes, width: int, height: int, max_width: int
) -> tuple[bytes, int, int]:
    """Downscale an RGB24 buffer to at most `max_width` preserving aspect ratio."""
    if max_width <= 0 or width <= max_width or width <= 0 or height <= 0:
        return rgb, width, height
    new_w = max(1, min(max_width, width))
    new_h = max(1, int(round(height * (new_w / width))))
    out = bytearray(new_w * new_h * 3)
    src_stride = width * 3
    dst_idx = 0
    for dy in range(new_h):
        sy = min(height - 1, int(dy * height / new_h))
        row_off = sy * src_stride
        for dx in range(new_w):
            sx = min(width - 1, int(dx * width / new_w))
            off = row_off + sx * 3
            out[dst_idx] = rgb[off]
            out[dst_idx + 1] = rgb[off + 1]
            out[dst_idx + 2] = rgb[off + 2]
            dst_idx += 3
    return bytes(out), new_w, new_h


def bgra_to_rgb(bgra: bytes, width: int, height: int) -> bytes:
    """Convert top-down 32-bit BGRA Win32 DIB bytes into tightly packed RGB24."""
    total = width * height
    if len(bgra) < total * 4:
        raise ToolInputError("Captured bitmap buffer was shorter than expected.")
    out = bytearray(total * 3)
    # Slice assignment in C speed (CPython byte-stepped slices).
    out[0::3] = bgra[2 : total * 4 : 4]
    out[1::3] = bgra[1 : total * 4 : 4]
    out[2::3] = bgra[0 : total * 4 : 4]
    return bytes(out)


def encode_png_rgb(rgb: bytes, width: int, height: int) -> bytes:
    """Encode an RGB24 buffer into a standards-compliant PNG using stdlib zlib."""
    if width <= 0 or height <= 0:
        raise ToolInputError("PNG dimensions must be positive.")
    row_bytes = width * 3
    if len(rgb) != row_bytes * height:
        raise ToolInputError("RGB buffer length does not match width * height * 3.")

    raw_rows = bytearray((row_bytes + 1) * height)
    dst = 0
    for y in range(height):
        raw_rows[dst] = 0  # Filter type 0 (None)
        dst += 1
        src = y * row_bytes
        raw_rows[dst : dst + row_bytes] = rgb[src : src + row_bytes]
        dst += row_bytes

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = binascii.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def is_uniform_black(rgb: bytes) -> bool:
    """Quick sample check to detect black DirectX PrintWindow frames."""
    if not rgb:
        return True
    step = max(3, (len(rgb) // 3 // 2000) * 3)
    for i in range(0, len(rgb) - 2, step):
        if rgb[i] > 2 or rgb[i + 1] > 2 or rgb[i + 2] > 2:
            return False
    return True


def crop_rgb(
    rgb: bytes,
    width: int,
    height: int,
    x: int,
    y: int,
    crop_w: int,
    crop_h: int,
) -> bytes:
    """Extract a tight RGB24 sub-rectangle from a full RGB24 frame."""
    if width <= 0 or height <= 0 or len(rgb) != width * height * 3:
        raise ToolInputError("Source RGB buffer does not match its declared dimensions.")
    if crop_w <= 0 or crop_h <= 0 or x < 0 or y < 0 or x + crop_w > width or y + crop_h > height:
        raise ToolInputError(
            f"Crop rect ({x}, {y}, {crop_w}x{crop_h}) falls outside {width}x{height}."
        )
    stride = width * 3
    row_bytes = crop_w * 3
    out = bytearray(row_bytes * crop_h)
    dst = 0
    for row in range(y, y + crop_h):
        src = row * stride + x * 3
        out[dst : dst + row_bytes] = rgb[src : src + row_bytes]
        dst += row_bytes
    return bytes(out)


def compute_crop_rect(
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    width: int,
    height: int,
    pad_ratio: float = 0.15,
    min_w: int = 120,
    min_h: int = 60,
) -> tuple[int, int, int, int]:
    """Normalize, pad, enforce minimum legible size, and clamp a zoom crop rect."""
    if width <= 0 or height <= 0:
        raise ToolInputError("Cannot crop a zero-sized capture.")
    left = max(0, min(width - 1, min(x1, x2)))
    right = max(0, min(width - 1, max(x1, x2)))
    top = max(0, min(height - 1, min(y1, y2)))
    bottom = max(0, min(height - 1, max(y1, y2)))

    raw_w = max(1, right - left + 1)
    raw_h = max(1, bottom - top + 1)
    pad = max(0.0, min(0.5, float(pad_ratio)))
    pad_x = int(round(raw_w * pad))
    pad_y = int(round(raw_h * pad))

    left = max(0, left - pad_x)
    right = min(width - 1, right + pad_x)
    top = max(0, top - pad_y)
    bottom = min(height - 1, bottom + pad_y)

    cw = right - left + 1
    ch = bottom - top + 1
    target_min_w = min(width, max(1, min_w))
    target_min_h = min(height, max(1, min_h))
    if cw < target_min_w:
        cx = (left + right) / 2.0
        left = int(round(cx - target_min_w / 2.0))
        left = max(0, min(width - target_min_w, left))
        cw = target_min_w
    if ch < target_min_h:
        cy = (top + bottom) / 2.0
        top = int(round(cy - target_min_h / 2.0))
        top = max(0, min(height - target_min_h, top))
        ch = target_min_h
    return left, top, cw, ch


def rgb_frame_diff(
    rgb_a: bytes,
    w_a: int,
    h_a: int,
    rgb_b: bytes,
    w_b: int,
    h_b: int,
    channel_threshold: int = 12,
) -> dict[str, Any]:
    """Fast sampled pixel difference between two RGB24 frames (pure Python)."""
    if (w_a, h_a) != (w_b, h_b) or len(rgb_a) != len(rgb_b):
        return {
            "dimensions_changed": True,
            "mean_abs_diff": 255.0,
            "changed_pixel_ratio": 1.0,
            "sampled_pixels": 0,
        }
    total_pixels = w_a * h_a
    if total_pixels <= 0:
        return {
            "dimensions_changed": False,
            "mean_abs_diff": 0.0,
            "changed_pixel_ratio": 0.0,
            "sampled_pixels": 0,
        }
    # Sample ~6,000 evenly distributed pixels (prime stride avoids grid aliasing).
    pixel_step = max(1, total_pixels // 6000)
    if pixel_step > 1 and pixel_step % 2 == 0:
        pixel_step += 1
    byte_step = pixel_step * 3
    total_abs = 0
    changed_px = 0
    sampled = 0
    for i in range(0, len(rgb_a) - 2, byte_step):
        dr = abs(rgb_a[i] - rgb_b[i])
        dg = abs(rgb_a[i + 1] - rgb_b[i + 1])
        db = abs(rgb_a[i + 2] - rgb_b[i + 2])
        total_abs += dr + dg + db
        if dr >= channel_threshold or dg >= channel_threshold or db >= channel_threshold:
            changed_px += 1
        sampled += 1
    mean_abs = (total_abs / (sampled * 3.0)) if sampled else 0.0
    ratio = (changed_px / sampled) if sampled else 0.0
    return {
        "dimensions_changed": False,
        "mean_abs_diff": round(mean_abs, 3),
        "changed_pixel_ratio": round(ratio, 5),
        "sampled_pixels": sampled,
    }


_CAPTURE_SEQ = 0
_ZOOM_SEQ = 0
_CAPTURE_CACHE: dict[str, dict[str, Any]] = {}
_LAST_CAPTURE_BY_HWND: dict[int, str] = {}
_ZOOM_CACHE: dict[str, dict[str, Any]] = {}


def cache_capture(
    hwnd: int,
    pid: int,
    process_name: str,
    client_w: int,
    client_h: int,
    image_w: int,
    image_h: int,
    native_rgb: bytes,
) -> str:
    global _CAPTURE_SEQ
    _CAPTURE_SEQ += 1
    capture_id = f"cap_{_CAPTURE_SEQ}"
    _CAPTURE_CACHE[capture_id] = {
        "capture_id": capture_id,
        "hwnd": hwnd,
        "pid": pid,
        "process_name": process_name,
        "client_width": client_w,
        "client_height": client_h,
        "image_width": image_w,
        "image_height": image_h,
        "native_rgb": native_rgb,
        "timestamp": time.time(),
    }
    _LAST_CAPTURE_BY_HWND[hwnd] = capture_id
    while len(_CAPTURE_CACHE) > MAX_CACHED_CAPTURES:
        oldest = next(iter(_CAPTURE_CACHE))
        _CAPTURE_CACHE.pop(oldest, None)
    return capture_id


def cache_zoom(
    capture_id: str,
    hwnd: int,
    client_w: int,
    client_h: int,
    crop_x: int,
    crop_y: int,
    crop_w: int,
    crop_h: int,
    zoom_w: int,
    zoom_h: int,
) -> str:
    global _ZOOM_SEQ
    _ZOOM_SEQ += 1
    zoom_id = f"zoom_{_ZOOM_SEQ}"
    _ZOOM_CACHE[zoom_id] = {
        "zoom_id": zoom_id,
        "capture_id": capture_id,
        "hwnd": hwnd,
        "client_width": client_w,
        "client_height": client_h,
        "crop_x": crop_x,
        "crop_y": crop_y,
        "crop_w": crop_w,
        "crop_h": crop_h,
        "zoom_width": zoom_w,
        "zoom_height": zoom_h,
        "timestamp": time.time(),
    }
    while len(_ZOOM_CACHE) > MAX_CACHED_ZOOMS:
        oldest = next(iter(_ZOOM_CACHE))
        _ZOOM_CACHE.pop(oldest, None)
    return zoom_id


def map_zoom_coords(
    x: float,
    y: float,
    zoom_id: str,
    hwnd: int,
    client_w: int,
    client_h: int,
) -> tuple[int, int]:
    """Map pixel coordinates inside a cached zoom_hoi4_capture image back to client pixels."""
    entry = _ZOOM_CACHE.get(zoom_id)
    if entry is None:
        raise ToolInputError(
            f"Unknown or expired zoom_id '{zoom_id}'. Call zoom_hoi4_capture again before acting."
        )
    if entry["hwnd"] != hwnd or entry["client_width"] != client_w or entry["client_height"] != client_h:
        raise ToolInputError(
            f"zoom_id '{zoom_id}' is stale (window handle or dimensions changed since capture). "
            "Recapture and zoom again before acting."
        )
    zw, zh = entry["zoom_width"], entry["zoom_height"]
    if not (0 <= x < zw and 0 <= y < zh):
        raise ToolInputError(
            f"Zoom coordinates ({x}, {y}) are outside zoom image bounds {zw}x{zh}."
        )
    cx = entry["crop_x"] + int(round((x + 0.5) * entry["crop_w"] / zw))
    cy = entry["crop_y"] + int(round((y + 0.5) * entry["crop_h"] / zh))
    cx = max(entry["crop_x"], min(entry["crop_x"] + entry["crop_w"] - 1, cx))
    cy = max(entry["crop_y"], min(entry["crop_y"] + entry["crop_h"] - 1, cy))
    if not (0 <= cx < client_w and 0 <= cy < client_h):
        raise ToolInputError(
            f"Resolved zoom client coordinates ({cx}, {cy}) fall outside window bounds {client_w}x{client_h}."
        )
    return cx, cy


def resolve_action_coords(
    args: dict[str, Any],
    info: dict[str, Any],
    x: float,
    y: float,
) -> tuple[int, int]:
    """Resolve client pixels from zoom_id, capture_id, or normalized/image/client coord_space."""
    cw, ch = info["client_width"], info["client_height"]
    zoom_id = args.get("zoom_id")
    raw_space = args.get("coord_space")
    if zoom_id:
        return map_zoom_coords(x, y, str(zoom_id), info["hwnd"], cw, ch)
    if raw_space == "zoom":
        raise ToolInputError("zoom_id is required when coord_space='zoom'.")

    image_w = args.get("image_width")
    image_h = args.get("image_height")
    capture_id = args.get("capture_id")
    if capture_id:
        cap = _CAPTURE_CACHE.get(str(capture_id))
        if cap is None:
            raise ToolInputError(
                f"Unknown or expired capture_id '{capture_id}'. Call capture_hoi4_window again before acting."
            )
        if cap["hwnd"] != info["hwnd"] or cap["client_width"] != cw or cap["client_height"] != ch:
            raise ToolInputError(
                f"capture_id '{capture_id}' is stale (window handle or dimensions changed). "
                "Recapture before acting."
            )
        if image_w is None and image_h is None:
            image_w = cap["image_width"]
            image_h = cap["image_height"]

    coord_space = str(raw_space or ("image" if (capture_id and image_w and image_h and (x > 1.0 or y > 1.0)) else "normalized"))
    return validate_client_coords(x, y, cw, ch, coord_space, image_w, image_h)


def normalize_process_name(path_or_name: str) -> str:
    return os.path.basename(path_or_name.strip()).lower()


def is_allowed_process(process_name: str) -> bool:
    return normalize_process_name(process_name) in ALLOWED_PROCESSES


def validate_client_coords(
    x: float,
    y: float,
    client_w: int,
    client_h: int,
    coord_space: str,
    image_w: int | None = None,
    image_h: int | None = None,
) -> tuple[int, int]:
    """Convert normalized/image/client coordinates into strict in-bounds client pixels."""
    if client_w <= 0 or client_h <= 0:
        raise ToolInputError("Target window has zero client area (it may be minimized).")
    if coord_space == "normalized":
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise ToolInputError("Normalized coordinates must be within [0.0, 1.0].")
        cx = int(round(x * (client_w - 1)))
        cy = int(round(y * (client_h - 1)))
    elif coord_space == "image":
        if not image_w or not image_h or image_w <= 0 or image_h <= 0:
            raise ToolInputError("image_width and image_height are required when coord_space='image'.")
        if not (0 <= x < image_w and 0 <= y < image_h):
            raise ToolInputError(
                f"Image coordinates ({x}, {y}) are outside captured image bounds {image_w}x{image_h}."
            )
        cx = int(round((x + 0.5) * client_w / image_w))
        cy = int(round((y + 0.5) * client_h / image_h))
    elif coord_space == "client":
        cx = int(round(x))
        cy = int(round(y))
    else:
        raise ToolInputError("coord_space must be one of: 'normalized', 'client', 'image'.")

    if not (0 <= cx < client_w and 0 <= cy < client_h):
        raise ToolInputError(
            f"Resolved client coordinates ({cx}, {cy}) fall outside window bounds {client_w}x{client_h}."
        )
    return cx, cy


# ---------------------------------------------------------------------------
# Win32 bindings (only initialized on Windows)
# ---------------------------------------------------------------------------

if IS_WINDOWS:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)

    # Enable Per-Monitor V2 DPI awareness so rects, captures, and SendInput match 1:1.
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = (HANDLE)-4
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext.restype = wintypes.BOOL
        if not user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            user32.SetProcessDPIAware()
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass

    ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

    class POINT(ctypes.Structure):
        _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [
            ("mi", MOUSEINPUT),
            ("ki", KEYBDINPUT),
            ("hi", HARDWAREINPUT),
        ]

    class INPUT(ctypes.Structure):
        _anonymous_ = ("u",)
        _fields_ = [("type", wintypes.DWORD), ("u", _INPUT_UNION)]

    INPUT_MOUSE = 0
    INPUT_KEYBOARD = 1

    MOUSEEVENTF_MOVE = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP = 0x0010
    MOUSEEVENTF_MIDDLEDOWN = 0x0020
    MOUSEEVENTF_MIDDLEUP = 0x0040
    MOUSEEVENTF_WHEEL = 0x0800
    MOUSEEVENTF_HWHEEL = 0x01000
    MOUSEEVENTF_VIRTUALDESK = 0x4000
    MOUSEEVENTF_ABSOLUTE = 0x8000
    GA_ROOT = 2

    KEYEVENTF_EXTENDEDKEY = 0x0001
    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_UNICODE = 0x0004
    KEYEVENTF_SCANCODE = 0x0008

    MAPVK_VK_TO_VSC = 0
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    SW_RESTORE = 9
    SW_SHOW = 5
    SRCCOPY = 0x00CC0020
    PW_CLIENTONLY = 0x00000001
    PW_RENDERFULLCONTENT = 0x00000002
    BI_RGB = 0
    DIB_RGB_COLORS = 0

    SM_XVIRTUALSCREEN = 76
    SM_YVIRTUALSCREEN = 77
    SM_CXVIRTUALSCREEN = 78
    SM_CYVIRTUALSCREEN = 79

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.GetClientRect.restype = wintypes.BOOL
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(POINT)]
    user32.ClientToScreen.restype = wintypes.BOOL
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.BringWindowToTop.restype = wintypes.BOOL
    user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    user32.AttachThreadInput.restype = wintypes.BOOL
    user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.WindowFromPoint.argtypes = [POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetThreadDesktop.argtypes = [wintypes.DWORD]
    user32.GetThreadDesktop.restype = wintypes.HANDLE
    user32.GetUserObjectInformationW.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)
    ]
    user32.GetUserObjectInformationW.restype = wintypes.BOOL
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    user32.PrintWindow.restype = wintypes.BOOL
    user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.SendInput.restype = wintypes.UINT
    user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
    user32.MapVirtualKeyW.restype = wintypes.UINT
    user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
    user32.VkKeyScanW.restype = ctypes.c_short

    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.DeleteDC.restype = wintypes.BOOL
    gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.BitBlt.argtypes = [
        wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
    ]
    gdi32.BitBlt.restype = wintypes.BOOL
    gdi32.GetDIBits.argtypes = [
        wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
        ctypes.c_void_p, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
    ]
    gdi32.GetDIBits.restype = ctypes.c_int

    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
    ]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL

    shell32.ShellExecuteW.argtypes = [
        wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR,
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int,
    ]
    shell32.ShellExecuteW.restype = ctypes.c_void_p


VK_MAP: dict[str, int] = {
    "backspace": 0x08,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "lshift": 0x10,
    "shift_l": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "lctrl": 0x11,
    "control_l": 0x11,
    "alt": 0x12,
    "lalt": 0x12,
    "alt_l": 0x12,
    "pause": 0x13,
    "capslock": 0x14,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "pageup": 0x21,
    "pgup": 0x21,
    "pagedown": 0x22,
    "pgdn": 0x22,
    "end": 0x23,
    "home": 0x24,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "printscreen": 0x2C,
    "insert": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "tilde": 0xC0,
    "grave": 0xC0,
    "`": 0xC0,
    "minus": 0xBD,
    "-": 0xBD,
    "equals": 0xBB,
    "=": 0xBB,
    "+": 0x6B,  # Numpad add (HOI4 speed up)
    "numpad_multiply": 0x6A,
    "kp_multiply": 0x6A,
    "numpad_add": 0x6B,
    "kp_add": 0x6B,
    "numpad_subtract": 0x6D,
    "kp_subtract": 0x6D,
    "numpad_decimal": 0x6E,
    "kp_decimal": 0x6E,
    "numpad_divide": 0x6F,
    "kp_divide": 0x6F,
    "numpad_enter": 0x0D,
    "kp_enter": 0x0D,
    "comma": 0xBC,
    "less": 0xBC,
    "period": 0xBE,
    "greater": 0xBE,
    "slash": 0xBF,
    "question": 0xBF,
    "semicolon": 0xBA,
    "quote": 0xDE,
    "lbracket": 0xDB,
    "rbracket": 0xDD,
    "backslash": 0xDC,
}
for _i in range(1, 13):
    VK_MAP[f"f{_i}"] = 0x6F + _i
for _c in "abcdefghijklmnopqrstuvwxyz":
    VK_MAP[_c] = ord(_c.upper())
for _d in "0123456789":
    VK_MAP[_d] = ord(_d)
for _n in range(10):
    VK_MAP[f"numpad_{_n}"] = 0x60 + _n
    VK_MAP[f"kp_{_n}"] = 0x60 + _n

BLOCKED_SYSTEM_KEYS = frozenset(
    {"win", "lwin", "rwin", "windows", "meta", "super", "cmd", "command", "os"}
)
EXTENDED_VKS = frozenset({0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x6F})


def parse_key_chord(key_chord: str) -> list[list[str]]:
    """Parse a space-separated sequence of '+'-joined key chords (e.g. 'ctrl+s', 'esc space')."""
    text = str(key_chord or "").strip()
    if not text:
        raise ToolInputError("key_chord must be a non-empty string.")
    if len(text) > 100:
        raise ToolInputError("key_chord is capped at 100 characters.")
    tokens = text.split()
    if len(tokens) > 8:
        raise ToolInputError("key_chord supports at most 8 sequential presses per call.")
    chords: list[list[str]] = []
    for tok in tokens:
        if tok == "+":
            chords.append(["+"])
            continue
        parts = [p.strip() for p in tok.split("+") if p.strip()]
        if not parts or len(parts) > 4:
            raise ToolInputError(f"Invalid key chord segment: {tok!r} (expected 1..4 keys).")
        chords.append(parts)
    return chords


def validate_key_combo(keys: list[str]) -> list[int]:
    """Validate key names and enforce OS-boundary key safety policy."""
    if not keys or len(keys) > 4:
        raise ToolInputError("keys must contain 1 to 4 key names.")
    vks: list[int] = []
    norm_set: set[str] = set()
    for k in keys:
        norm = str(k).strip().lower()
        if norm in BLOCKED_SYSTEM_KEYS:
            raise ToolInputError(
                f"System key {k!r} (Windows/Meta/Super) is blocked by policy."
            )
        if norm not in VK_MAP:
            raise ToolInputError(f"Unsupported key name: {k!r}")
        norm_set.add(norm)
        vks.append(VK_MAP[norm])
    has_ctrl = bool(norm_set & {"ctrl", "control", "lctrl", "control_l"})
    has_alt = bool(norm_set & {"alt", "lalt", "alt_l"})
    has_shift = bool(norm_set & {"shift", "lshift", "shift_l"})
    if (has_alt and "tab" in norm_set) or (has_alt and "f4" in norm_set):
        raise ToolInputError("Window-switching or force-close combos (Alt+Tab / Alt+F4) are blocked by policy.")
    if has_ctrl and has_alt and ({"delete", "del"} & norm_set):
        raise ToolInputError("Ctrl+Alt+Delete is blocked by policy.")
    if has_ctrl and has_shift and ({"esc", "escape"} & norm_set):
        raise ToolInputError("Ctrl+Shift+Esc (Task Manager) is blocked by policy.")
    return vks


def require_windows() -> None:
    if not IS_WINDOWS:
        raise ToolInputError("hoi4_desktop MCP currently supports Windows only.")


def check_failsafe() -> None:
    require_windows()
    pt = POINT()
    if user32.GetCursorPos(ctypes.byref(pt)):
        if pt.x <= 4 and pt.y <= 4:
            raise ToolInputError(
                "Emergency failsafe triggered: mouse cursor is in the top-left corner (<=4, <=4). "
                "Move the cursor away to resume input."
            )
    fg = _foreground_hwnd()
    if fg:
        fg_pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(fg, ctypes.byref(fg_pid))
        fg_proc = get_process_name_for_pid(fg_pid.value)
        if fg_proc == "lockapp.exe":
            raise ToolInputError(
                "Windows desktop is locked (LockApp.exe is in the foreground). "
                "Unlock the desktop before resuming input."
            )


def verify_point_not_occluded(sx: int, sy: int, expected_hwnd: int, expected_pid: int) -> None:
    """Refuse pointer input if an unrelated non-target window covers (sx, sy)."""
    hit = int(user32.WindowFromPoint(POINT(sx, sy)) or 0)
    if not hit:
        return
    root = int(user32.GetAncestor(hit, GA_ROOT) or hit)
    if root == expected_hwnd or hit == expected_hwnd:
        return
    hit_pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(root, ctypes.byref(hit_pid))
    if hit_pid.value == expected_pid:
        return
    hit_proc = get_process_name_for_pid(hit_pid.value) or "unknown"
    raise ToolInputError(
        f"Target point ({sx}, {sy}) is occluded by another window (hwnd={root}, process={hit_proc}), "
        "not the verified HOI4/Launcher/Steam target. Bring the target window cleanly to the front and retry."
    )


def get_process_name_for_pid(pid: int) -> str | None:
    if pid <= 0:
        return None
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return normalize_process_name(buf.value)
        return None
    finally:
        kernel32.CloseHandle(handle)


def _foreground_hwnd() -> int:
    """Return the current foreground HWND as int, or 0 when Windows reports NULL."""
    return int(user32.GetForegroundWindow() or 0)


def _opt_int(args: dict[str, Any], key: str, default: int) -> int:
    val = args.get(key)
    return default if val is None else int(val)


def _opt_float(args: dict[str, Any], key: str, default: float) -> float:
    val = args.get(key)
    return default if val is None else float(val)


def _opt_bool(args: dict[str, Any], key: str, default: bool) -> bool:
    val = args.get(key)
    return default if val is None else bool(val)


def describe_window(hwnd: int) -> dict[str, Any] | None:
    if not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    proc = get_process_name_for_pid(pid.value)
    if not proc or proc not in ALLOWED_PROCESSES:
        return None

    title_len = user32.GetWindowTextLengthW(hwnd)
    title_buf = ctypes.create_unicode_buffer(title_len + 1)
    if title_len > 0:
        user32.GetWindowTextW(hwnd, title_buf, title_len + 1)
    title = title_buf.value

    crect = RECT()
    user32.GetClientRect(hwnd, ctypes.byref(crect))
    client_w = max(0, crect.right - crect.left)
    client_h = max(0, crect.bottom - crect.top)

    origin = POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))

    wrect = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wrect))

    # Skip tiny invisible helper windows (0x0 or 1x1 Chromium/Steam message windows).
    if client_w < 64 or client_h < 64:
        return None

    return {
        "hwnd": int(hwnd),
        "pid": int(pid.value),
        "process_name": proc,
        "title": title,
        "is_minimized": bool(user32.IsIconic(hwnd)),
        "is_foreground": _foreground_hwnd() == int(hwnd),
        "client_width": client_w,
        "client_height": client_h,
        "client_screen_origin": {"x": int(origin.x), "y": int(origin.y)},
        "window_rect": {
            "left": int(wrect.left),
            "top": int(wrect.top),
            "right": int(wrect.right),
            "bottom": int(wrect.bottom),
        },
    }


def list_allowed_windows() -> list[dict[str, Any]]:
    require_windows()
    found: list[dict[str, Any]] = []

    def _callback(hwnd: int, _lparam: int) -> bool:
        info = describe_window(hwnd)
        if info is not None:
            found.append(info)
        return True

    user32.EnumWindows(WNDENUMPROC(_callback), 0)
    # Sort HOI4 first, then Paradox Launcher, then Steam, preferring foreground & larger area.
    priority = {
        "hoi4.exe": 0,
        "paradox launcher.exe": 1,
        "dowser.exe": 2,
        "steam.exe": 3,
        "steamwebhelper.exe": 4,
    }
    found.sort(
        key=lambda w: (
            priority.get(w["process_name"], 9),
            0 if w["is_foreground"] else 1,
            -(w["client_width"] * w["client_height"]),
        )
    )
    return found


def resolve_target_window(
    args: dict[str, Any],
    allowed_subset: frozenset[str] = ALLOWED_PROCESSES,
) -> dict[str, Any]:
    """Resolve and strictly re-verify a whitelisted window by hwnd or target/process."""
    require_windows()
    raw_hwnd = args.get("hwnd")
    if raw_hwnd is not None:
        if not isinstance(raw_hwnd, int) or raw_hwnd <= 0:
            raise ToolInputError("hwnd must be a positive integer window handle.")
        info = describe_window(raw_hwnd)
        if info is None:
            raise ToolInputError(
                f"Window hwnd={raw_hwnd} is not visible or does not belong to an allowed process "
                f"({', '.join(sorted(allowed_subset))})."
            )
        if info["process_name"] not in allowed_subset:
            raise ToolInputError(
                f"Window hwnd={raw_hwnd} belongs to {info['process_name']}, "
                f"which is not allowed for this tool (allowed: {', '.join(sorted(allowed_subset))})."
            )
        return info

    target = str(args.get("target") or "hoi4").strip().lower()
    target_groups = {
        "hoi4": {"hoi4.exe"},
        "launcher": {"paradox launcher.exe", "dowser.exe"},
        "steam": {"steam.exe", "steamwebhelper.exe"},
        "any": set(ALLOWED_PROCESSES),
    }
    wanted = target_groups.get(target)
    if wanted is None:
        if target.endswith(".exe") and target in ALLOWED_PROCESSES:
            wanted = {target}
        else:
            raise ToolInputError("target must be one of: 'hoi4', 'launcher', 'steam', 'any'.")
    wanted = wanted & set(allowed_subset)
    if not wanted:
        raise ToolInputError(f"target='{target}' is not permitted for this operation.")

    windows = [w for w in list_allowed_windows() if w["process_name"] in wanted]
    if not windows:
        raise ToolInputError(
            f"No visible whitelisted window found for target='{target}'. "
            "Call list_hoi4_windows first to inspect running HOI4/Launcher/Steam windows."
        )
    return windows[0]


def ensure_foreground(hwnd: int, auto_focus: bool = True) -> dict[str, Any]:
    """Focus a verified whitelisted window and confirm it actually holds foreground."""
    info = describe_window(hwnd)
    if info is None:
        raise ToolInputError(f"Window hwnd={hwnd} is no longer valid or whitelisted.")
    if info["is_minimized"]:
        if not auto_focus:
            raise ToolInputError("Target window is minimized; pass auto_focus=true or call focus_hoi4_window.")
        user32.ShowWindow(hwnd, SW_RESTORE)
        time.sleep(0.15)
    if _foreground_hwnd() != hwnd:
        if not auto_focus:
            raise ToolInputError(
                "Target window is not in the foreground; pass auto_focus=true or call focus_hoi4_window first."
            )
        user32.ShowWindow(hwnd, SW_SHOW)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        for _ in range(6):
            if _foreground_hwnd() == hwnd:
                break
            time.sleep(0.04)
        # Fallback for Windows ForegroundLockTimeout when called from a background MCP process:
        # temporarily attach thread input to the current foreground thread to hand off focus cleanly.
        if _foreground_hwnd() != hwnd:
            fg_hwnd = _foreground_hwnd()
            cur_tid = int(kernel32.GetCurrentThreadId())
            fg_tid = int(user32.GetWindowThreadProcessId(fg_hwnd, None)) if fg_hwnd else 0
            tgt_tid = int(user32.GetWindowThreadProcessId(hwnd, None))
            attached_fg = False
            attached_tgt = False
            try:
                if fg_tid and fg_tid != cur_tid:
                    attached_fg = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
                if tgt_tid and tgt_tid != cur_tid and tgt_tid != fg_tid:
                    attached_tgt = bool(user32.AttachThreadInput(cur_tid, tgt_tid, True))
                user32.ShowWindow(hwnd, SW_SHOW)
                user32.BringWindowToTop(hwnd)
                user32.SetForegroundWindow(hwnd)
            finally:
                if attached_tgt:
                    user32.AttachThreadInput(cur_tid, tgt_tid, False)
                if attached_fg:
                    user32.AttachThreadInput(cur_tid, fg_tid, False)
            for _ in range(10):
                if _foreground_hwnd() == hwnd:
                    break
                time.sleep(0.05)
    if _foreground_hwnd() != hwnd:
        raise ToolInputError(
            "Could not bring the target window to the foreground (Windows focus lock). "
            "Click the HOI4/Launcher window once manually and retry."
        )
    refreshed = describe_window(hwnd)
    if refreshed is None:
        raise ToolInputError("Target window closed or changed during focus check.")
    return refreshed


def capture_window_rgb(hwnd: int) -> tuple[bytes, int, int, str]:
    """Capture ONLY the client area of a verified whitelisted window."""
    info = describe_window(hwnd)
    if info is None:
        raise ToolInputError(f"Window hwnd={hwnd} is not visible or whitelisted.")
    if info["is_minimized"]:
        raise ToolInputError("Cannot capture a minimized window; restore/focus it first.")
    w = info["client_width"]
    h = info["client_height"]

    def _read_dib(mem_dc: int, hbmp: int) -> bytes:
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h  # top-down DIB
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        buf = ctypes.create_string_buffer(w * h * 4)
        rows = gdi32.GetDIBits(mem_dc, hbmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
        if rows != h:
            raise ToolInputError(f"GetDIBits failed (copied {rows}/{h} rows).")
        return bgra_to_rgb(buf.raw, w, h)

    # Attempt 1: PrintWindow(PW_CLIENTONLY | PW_RENDERFULLCONTENT)
    src_dc = user32.GetDC(hwnd)
    if not src_dc:
        raise ToolInputError("GetDC failed for target window.")
    mem_dc = gdi32.CreateCompatibleDC(src_dc)
    hbmp = gdi32.CreateCompatibleBitmap(src_dc, w, h)
    old_obj = gdi32.SelectObject(mem_dc, hbmp)
    rgb = b""
    method = "print_window"
    try:
        ok = user32.PrintWindow(hwnd, mem_dc, PW_CLIENTONLY | PW_RENDERFULLCONTENT)
        if ok:
            rgb = _read_dib(mem_dc, hbmp)
    finally:
        gdi32.SelectObject(mem_dc, old_obj)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(hwnd, src_dc)

    if rgb and not is_uniform_black(rgb):
        return rgb, w, h, method

    # Attempt 2 (DX11 fallback): Screen BitBlt STRICTLY clipped to the target client rect,
    # ONLY when the verified whitelisted window is confirmed foreground (never leaks other apps).
    if _foreground_hwnd() != hwnd:
        if rgb:
            return rgb, w, h, "print_window_black_background"
        raise ToolInputError(
            "DirectX window returned a blank frame while unfocused. "
            "Focus the window first (or use Borderless/Windowed mode) and retry."
        )

    origin = info["client_screen_origin"]
    screen_dc = user32.GetDC(0)
    if not screen_dc:
        raise ToolInputError("GetDC(0) failed for foreground client-rect capture.")
    mem_dc2 = gdi32.CreateCompatibleDC(screen_dc)
    hbmp2 = gdi32.CreateCompatibleBitmap(screen_dc, w, h)
    old_obj2 = gdi32.SelectObject(mem_dc2, hbmp2)
    try:
        ok2 = gdi32.BitBlt(mem_dc2, 0, 0, w, h, screen_dc, origin["x"], origin["y"], SRCCOPY)
        if not ok2:
            raise ToolInputError("Foreground client-area BitBlt capture failed.")
        rgb2 = _read_dib(mem_dc2, hbmp2)
        return rgb2, w, h, "foreground_client_bitblt"
    finally:
        gdi32.SelectObject(mem_dc2, old_obj2)
        gdi32.DeleteObject(hbmp2)
        gdi32.DeleteDC(mem_dc2)
        user32.ReleaseDC(0, screen_dc)


def save_capture_png(png_bytes: bytes, process_name: str) -> str:
    cap_dir = Path(tempfile.gettempdir()) / "hoi4-desktop-mcp"
    cap_dir.mkdir(parents=True, exist_ok=True)
    stem = process_name.replace(".exe", "").replace(" ", "_")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    ms = int((time.time() % 1) * 1000)
    path = cap_dir / f"capture_{stem}_{stamp}_{ms:03d}.png"
    path.write_bytes(png_bytes)

    # Prune old captures to keep temp directory bounded.
    existing = sorted(cap_dir.glob("capture_*.png"), key=lambda p: p.stat().st_mtime)
    for stale in existing[:-MAX_CAPTURE_FILES]:
        try:
            stale.unlink()
        except OSError:
            pass
    return str(path)


def screen_to_virtual_abs(sx: int, sy: int) -> tuple[int, int]:
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = max(1, user32.GetSystemMetrics(SM_CXVIRTUALSCREEN))
    vh = max(1, user32.GetSystemMetrics(SM_CYVIRTUALSCREEN))
    nx = int(round(((sx - vx) * 65535) / max(1, vw - 1)))
    ny = int(round(((sy - vy) * 65535) / max(1, vh - 1)))
    return max(0, min(65535, nx)), max(0, min(65535, ny))


def _send_inputs(items: list[INPUT]) -> None:
    if not items:
        return
    arr = (INPUT * len(items))(*items)
    sent = user32.SendInput(len(items), arr, ctypes.sizeof(INPUT))
    if sent != len(items):
        err = ctypes.get_last_error()
        raise ToolInputError(
            f"SendInput delivered {sent}/{len(items)} events (WinError {err}). "
            "If HOI4 runs as Administrator, the MCP client must run at matching privilege."
        )


def move_mouse_screen(sx: int, sy: int) -> None:
    nx, ny = screen_to_virtual_abs(sx, sy)
    inp = INPUT(
        type=INPUT_MOUSE,
        mi=MOUSEINPUT(
            dx=nx,
            dy=ny,
            mouseData=0,
            dwFlags=MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
            time=0,
            dwExtraInfo=0,
        ),
    )
    _send_inputs([inp])


def click_screen(sx: int, sy: int, button: str = "left", clicks: int = 1, hold_ms: int = 40) -> None:
    down_up = {
        "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    }
    if button not in down_up:
        raise ToolInputError("button must be 'left', 'right', or 'middle'.")
    down_flag, up_flag = down_up[button]
    move_mouse_screen(sx, sy)
    time.sleep(0.03)
    for i in range(clicks):
        _send_inputs([INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dwFlags=down_flag))])
        time.sleep(max(0.015, min(0.5, hold_ms / 1000.0)))
        _send_inputs([INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dwFlags=up_flag))])
        if i + 1 < clicks:
            time.sleep(0.06)


def key_event_scancode(vk: int, key_up: bool = False) -> INPUT:
    sc = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)
    flags = KEYEVENTF_SCANCODE if sc else 0
    if vk in EXTENDED_VKS:
        flags |= KEYEVENTF_EXTENDEDKEY
    if key_up:
        flags |= KEYEVENTF_KEYUP
    return INPUT(
        type=INPUT_KEYBOARD,
        ki=KEYBDINPUT(wVk=0 if sc else vk, wScan=sc, dwFlags=flags, time=0, dwExtraInfo=0),
    )


def send_key_combo(keys: list[str], hold_ms: int = 40) -> None:
    vks = validate_key_combo(keys)

    for vk in vks:
        _send_inputs([key_event_scancode(vk, key_up=False)])
        time.sleep(0.02)
    time.sleep(max(0.02, min(0.5, hold_ms / 1000.0)))
    for vk in reversed(vks):
        _send_inputs([key_event_scancode(vk, key_up=True)])
        time.sleep(0.015)


def type_text_directx(text: str, interval_ms: int = 18) -> None:
    if not isinstance(text, str) or not text:
        raise ToolInputError("text must be a non-empty string.")
    if len(text) > 500:
        raise ToolInputError("text is capped at 500 characters per call.")
    delay = max(0.005, min(0.15, interval_ms / 1000.0))
    for ch in text:
        if ch in ("\r", "\n"):
            send_key_combo(["enter"], hold_ms=30)
            time.sleep(delay)
            continue
        code = ord(ch)
        if code < 32:
            raise ToolInputError(f"Control character U+{code:04X} is not allowed in type_text.")
        # Inject UTF-16 code units via KEYEVENTF_UNICODE so CJK/non-US IMEs
        # (e.g. Microsoft Pinyin) cannot hijack spaces or convert commands like
        # 'cp 100' / 'pp 500' into composed IME candidates.
        utf16 = ch.encode("utf-16-le")
        for off in range(0, len(utf16), 2):
            unit = int.from_bytes(utf16[off : off + 2], "little")
            _send_inputs(
                [
                    INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=unit, dwFlags=KEYEVENTF_UNICODE)),
                    INPUT(
                        type=INPUT_KEYBOARD,
                        ki=KEYBDINPUT(wVk=0, wScan=unit, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP),
                    ),
                ]
            )
        time.sleep(delay)


# ---------------------------------------------------------------------------
# MCP Tool Registry & Handlers
# ---------------------------------------------------------------------------


def make_tool(
    name: str,
    title: str,
    description: str,
    properties: dict[str, Any],
    required: list[str] | None = None,
    read_only: bool = False,
) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    return {
        "name": name,
        "title": title,
        "description": description,
        "inputSchema": schema,
        "annotations": {
            "readOnlyHint": read_only,
            "destructiveHint": False,
            "idempotentHint": read_only,
            "openWorldHint": False,
        },
    }


TARGET_PROPS: dict[str, Any] = {
    "hwnd": {
        "type": "integer",
        "description": "Optional exact window handle returned by list_hoi4_windows.",
    },
    "target": {
        "type": "string",
        "enum": ["hoi4", "launcher", "steam", "any"],
        "description": "Whitelisted target app when hwnd is omitted (default: 'hoi4').",
    },
}

COORD_REF_PROPS: dict[str, Any] = {
    "coord_space": {
        "type": "string",
        "enum": ["normalized", "client", "image", "zoom"],
        "description": "Coordinate mode: 'normalized' (0..1, default), 'client' (window client px), 'image' (captured PNG px), or 'zoom' (zoom_hoi4_capture px when zoom_id is supplied).",
    },
    "capture_id": {
        "type": "string",
        "description": "Optional capture_id from capture_hoi4_window/wait_hoi4_screen; validates window handle/size hasn't gone stale and auto-fills image_width/image_height.",
    },
    "zoom_id": {
        "type": "string",
        "description": "Optional zoom_id from zoom_hoi4_capture; maps (x, y) in zoomed-image pixels precisely back to window client pixels.",
    },
    "image_width": {"type": "integer", "description": "Required when coord_space='image' without capture_id."},
    "image_height": {"type": "integer", "description": "Required when coord_space='image' without capture_id."},
}

TOOLS: list[dict[str, Any]] = [
    make_tool(
        "list_hoi4_windows",
        "List HOI4 / Launcher / Steam windows",
        "List visible top-level windows belonging strictly to the HOI4 process whitelist (hoi4.exe, Paradox Launcher, dowser.exe, Steam). Never lists unrelated desktop apps.",
        {},
        read_only=True,
    ),
    make_tool(
        "capture_hoi4_window",
        "Capture a whitelisted HOI4 window screenshot",
        "Capture only the client area of a verified HOI4, Paradox Launcher, or Steam window as PNG. Returns a capture_id (for stale-window validation, zoom_hoi4_capture, and wait_hoi4_screen), coordinate metadata, a saved temp PNG path, and an inline MCP image block.",
        {
            **TARGET_PROPS,
            "max_width": {
                "type": "integer",
                "minimum": 320,
                "maximum": 3840,
                "description": "Downscale screenshot width to keep payloads fast (default: 1280).",
            },
            "return_inline_image": {
                "type": "boolean",
                "description": "Include base64 PNG MCP image block in tool response (default: true).",
            },
        },
        read_only=True,
    ),
    make_tool(
        "zoom_hoi4_capture",
        "Zoom a region of a HOI4 capture at native resolution",
        "Crop a region from a cached native-resolution HOI4 capture (or take a fresh capture) so dense text, tooltips, or small buttons become crisp. Returns zoom_id, zoom_width, zoom_height, and an inline PNG; pass zoom_id to click/move/scroll/drag with pixel coordinates inside the zoomed image.",
        {
            **TARGET_PROPS,
            "capture_id": {
                "type": "string",
                "description": "Optional capture_id to crop from (defaults to the latest cached capture for the target window, or captures fresh).",
            },
            "x1": {"type": "number", "description": "Top-left x of the crop box in coord_space."},
            "y1": {"type": "number", "description": "Top-left y of the crop box in coord_space."},
            "x2": {"type": "number", "description": "Bottom-right x of the crop box in coord_space."},
            "y2": {"type": "number", "description": "Bottom-right y of the crop box in coord_space."},
            "coord_space": {
                "type": "string",
                "enum": ["normalized", "client", "image"],
                "description": "Coordinate mode for x1,y1,x2,y2 (default: 'normalized').",
            },
            "image_width": {"type": "integer"},
            "image_height": {"type": "integer"},
            "pad_ratio": {
                "type": "number",
                "minimum": 0.0,
                "maximum": 0.5,
                "description": "Extra padding fraction around the crop box (default: 0.15).",
            },
            "max_width": {
                "type": "integer",
                "minimum": 120,
                "maximum": 2048,
                "description": "Max returned PNG width; smaller crops remain 1:1 native pixels (default: 1024).",
            },
            "return_inline_image": {"type": "boolean", "description": "Include inline PNG block (default: true)."},
        },
        required=["x1", "y1", "x2", "y2"],
        read_only=True,
    ),
    make_tool(
        "wait_hoi4_screen",
        "Wait for a HOI4 window to settle or change",
        "Wait for animations, popups, loading screens, or countdowns without sending redundant screenshots. In 'settle' mode, waits wait_ms and returns a fresh PNG only if pixels changed since the baseline capture. In 'until_change' mode, polls until pixels change or wait_ms expires.",
        {
            **TARGET_PROPS,
            "capture_id": {
                "type": "string",
                "description": "Optional baseline capture_id to compare against (defaults to the latest capture for the window, or takes one immediately).",
            },
            "mode": {
                "type": "string",
                "enum": ["settle", "until_change"],
                "description": "'settle' (wait once and check change, default) or 'until_change' (poll until changed or timeout).",
            },
            "wait_ms": {
                "type": "integer",
                "minimum": 100,
                "maximum": 30000,
                "description": "Wait duration / timeout in ms (default: 1000 for settle, 5000 for until_change).",
            },
            "poll_ms": {
                "type": "integer",
                "minimum": 100,
                "maximum": 2000,
                "description": "Polling interval in ms when mode='until_change' (default: 250).",
            },
            "min_change_ratio": {
                "type": "number",
                "minimum": 0.0001,
                "maximum": 0.5,
                "description": "Minimum fraction of sampled pixels that must change (default: 0.002).",
            },
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
            "return_inline_image": {"type": "boolean", "description": "Return inline PNG when changed (default: true)."},
        },
        read_only=True,
    ),
    make_tool(
        "focus_hoi4_window",
        "Focus a whitelisted HOI4 window",
        "Restore (if minimized) and bring a verified HOI4, Paradox Launcher, or Steam window to the foreground.",
        {**TARGET_PROPS},
        read_only=False,
    ),
    make_tool(
        "move_hoi4_cursor",
        "Hover mouse cursor inside a whitelisted HOI4 window",
        "Move the mouse pointer inside a verified HOI4/Launcher/Steam window without clicking—ideal for inspecting HOI4 tooltips, requirements, and character traits. Verifies the target point is not occluded and captures a screenshot by default.",
        {
            **TARGET_PROPS,
            "x": {"type": "number", "description": "Horizontal coordinate in the selected coord_space or zoom image."},
            "y": {"type": "number", "description": "Vertical coordinate in the selected coord_space or zoom image."},
            **COORD_REF_PROPS,
            "auto_focus": {"type": "boolean", "description": "Focus the target window before hovering (default: true)."},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000, "description": "Pause after hover so tooltips render (default: 350)."},
            "capture_after": {"type": "boolean", "description": "Capture and return a screenshot after hovering (default: true)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        required=["x", "y"],
        read_only=False,
    ),
    make_tool(
        "click_hoi4_window",
        "Click inside a whitelisted HOI4 window",
        "Click inside a verified HOI4, Paradox Launcher, or Steam window using window-relative or zoom_id coordinates. Supports single/double/triple click, stale capture_id/zoom_id verification, and pre-click occlusion checks.",
        {
            **TARGET_PROPS,
            "x": {"type": "number", "description": "Horizontal coordinate in the selected coord_space or zoom image."},
            "y": {"type": "number", "description": "Vertical coordinate in the selected coord_space or zoom image."},
            **COORD_REF_PROPS,
            "button": {"type": "string", "enum": ["left", "right", "middle"], "description": "Mouse button (default: 'left')."},
            "clicks": {"type": "integer", "minimum": 1, "maximum": 3, "description": "Click count 1, 2, or 3 (default: 1)."},
            "hold_ms": {"type": "integer", "minimum": 15, "maximum": 500, "description": "Button hold duration in ms (default: 40)."},
            "auto_focus": {"type": "boolean", "description": "Focus the target window before clicking (default: true)."},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000, "description": "Pause after click in ms (default: 200)."},
            "capture_after": {"type": "boolean", "description": "Capture and return a screenshot after the click (default: false)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        required=["x", "y"],
        read_only=False,
    ),
    make_tool(
        "drag_hoi4_window",
        "Drag inside a whitelisted HOI4 window",
        "Press, smoothly drag along a line (start_x/start_y -> end_x/end_y) or multi-point path (2..32 points), and release inside a verified HOI4/Launcher/Steam window (useful for map panning, battleplans, sliders, or movable panels).",
        {
            **TARGET_PROPS,
            "start_x": {"type": "number"},
            "start_y": {"type": "number"},
            "end_x": {"type": "number"},
            "end_y": {"type": "number"},
            "path": {
                "type": "array",
                "minItems": 2,
                "maxItems": 32,
                "items": {
                    "type": "object",
                    "properties": {"x": {"type": "number"}, "y": {"type": "number"}},
                    "required": ["x", "y"],
                    "additionalProperties": False,
                },
                "description": "Optional multi-point drag path [{x, y}, ...] replacing start_x/start_y/end_x/end_y.",
            },
            **COORD_REF_PROPS,
            "button": {"type": "string", "enum": ["left", "right", "middle"]},
            "steps": {"type": "integer", "minimum": 2, "maximum": 40, "description": "Interpolation steps per segment (default: 12)."},
            "auto_focus": {"type": "boolean"},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000, "description": "Pause after drag in ms (default: 150)."},
            "capture_after": {"type": "boolean", "description": "Capture and return a screenshot after dragging (default: false)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        read_only=False,
    ),
    make_tool(
        "scroll_hoi4_window",
        "Scroll mouse wheel inside a whitelisted HOI4 window",
        "Move to a point inside a verified HOI4/Launcher/Steam window and scroll vertically or horizontally. Accepts signed notches (+ up / - down), horizontal_notches (+ right / - left), or direction ('up'/'down'/'left'/'right') + amount.",
        {
            **TARGET_PROPS,
            "x": {"type": "number", "description": "Target x coordinate (default: 0.5 normalized, or zoom center when zoom_id is given)."},
            "y": {"type": "number", "description": "Target y coordinate (default: 0.5 normalized, or zoom center when zoom_id is given)."},
            **COORD_REF_PROPS,
            "notches": {"type": "integer", "minimum": -20, "maximum": 20, "description": "Vertical wheel notches (+ up / - down)."},
            "horizontal_notches": {"type": "integer", "minimum": -20, "maximum": 20, "description": "Horizontal wheel notches (+ right / - left)."},
            "direction": {
                "type": "string",
                "enum": ["up", "down", "left", "right"],
                "description": "Optional directional shorthand paired with amount (alternative to notches/horizontal_notches).",
            },
            "amount": {"type": "integer", "minimum": 1, "maximum": 20, "description": "Wheel ticks for direction (default: 3)."},
            "auto_focus": {"type": "boolean"},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000, "description": "Pause after scrolling in ms (default: 150)."},
            "capture_after": {"type": "boolean", "description": "Capture and return a screenshot after scrolling (default: false)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        read_only=False,
    ),
    make_tool(
        "send_hoi4_keys",
        "Send hardware-scancode key or chord to a whitelisted window",
        "Send DirectX-compatible hardware-scancode keys, chords, or short sequences (e.g. keys=['ctrl', 's'] or key_chord='ctrl+s' or key_chord='esc space'; supports numpad/kp_0..9). System-escaping combos (Win/Meta, Alt+Tab, Alt+F4, Ctrl+Alt+Del, Ctrl+Shift+Esc) are blocked.",
        {
            **TARGET_PROPS,
            "keys": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 4,
                "description": "Key names pressed together, e.g. ['space'], ['esc'], ['tilde'], ['f1'], ['kp_add'].",
            },
            "key_chord": {
                "type": "string",
                "minLength": 1,
                "maxLength": 100,
                "description": "Alternative string chord/sequence, e.g. 'ctrl+s', 'kp_add', or 'esc space' (up to 8 presses).",
            },
            "hold_ms": {"type": "integer", "minimum": 20, "maximum": 500},
            "auto_focus": {"type": "boolean"},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000},
            "capture_after": {"type": "boolean", "description": "Capture and return a screenshot after key input (default: false)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        read_only=False,
    ),
    make_tool(
        "type_hoi4_text",
        "Type text into a whitelisted HOI4 window",
        "Type a short string (up to 500 chars) into a verified HOI4/Launcher/Steam window using IME-safe Unicode keystroke injection.",
        {
            **TARGET_PROPS,
            "text": {"type": "string", "minLength": 1, "maxLength": 500},
            "press_enter": {"type": "boolean", "description": "Press Enter after typing (default: false)."},
            "interval_ms": {"type": "integer", "minimum": 5, "maximum": 150},
            "auto_focus": {"type": "boolean"},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000, "description": "Pause after typing in ms (default: 120)."},
            "capture_after": {"type": "boolean", "description": "Capture and return a screenshot after typing (default: false)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        required=["text"],
        read_only=False,
    ),
    make_tool(
        "lookup_hoi4_console_commands",
        "Look up HOI4 console commands",
        "Search the verified HOI4 console command & tweakable variable catalog before calling run_hoi4_console_command. Returns exact syntax, aliases, examples, AI-impact warnings, and retail release-build availability.",
        {
            "query": {
                "type": "string",
                "maxLength": 120,
                "description": "Optional command name, alias, or English/Chinese keyword (e.g. 'eval_effect', 'flag', 'focus', 'tdebug', '决议', '变量').",
            },
            "category": {
                "type": "string",
                "enum": ["all", *sorted(CONSOLE_CATEGORIES)],
                "description": "Optional category filter (default: 'all').",
            },
            "release_only": {
                "type": "boolean",
                "description": "Filter to commands available in retail Steam builds (default: true). Dev-only queries still surface a warning.",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 100,
                "description": "Maximum matches to return (default: 20).",
            },
            "game_root": {
                "type": "string",
                "description": "Optional absolute HOI4 install path to live-merge documentation/console_commands_documentation.md.",
            },
        },
        read_only=True,
    ),
    make_tool(
        "run_hoi4_console_command",
        "Run a console command inside hoi4.exe",
        "Strictly targets hoi4.exe: opens the debug console (`), types one single-line HOI4 console command, presses Enter, and optionally closes the console and captures a screenshot. Call lookup_hoi4_console_commands first whenever unsure of exact syntax (e.g. use 'eval_effect' for inline PDX effects, not 'effect').",
        {
            "hwnd": {"type": "integer", "description": "Optional exact hoi4.exe window handle."},
            "command": {
                "type": "string",
                "minLength": 1,
                "maxLength": 300,
                "description": "Single-line HOI4 console command (e.g. 'pp 100', 'event foo.1', 'reloadinterface').",
            },
            "close_console": {"type": "boolean", "description": "Press ` again after running the command (default: true)."},
            "wait_after_ms": {"type": "integer", "minimum": 0, "maximum": 5000, "description": "Wait after command execution (default: 400)."},
            "capture_after": {"type": "boolean", "description": "Return a screenshot after execution (default: false)."},
            "max_width": {"type": "integer", "minimum": 320, "maximum": 3840},
        },
        required=["command"],
        read_only=False,
    ),
    make_tool(
        "launch_hoi4_steam",
        "Launch HOI4 via Steam (explicit authorization required)",
        "Open Steam URI steam://rungameid/394360 to start Hearts of Iron IV / Paradox Launcher. Hardcoded to AppID 394360; requires confirm_user_authorized=true.",
        {
            "confirm_user_authorized": {
                "type": "boolean",
                "description": "Must be true, confirming the user explicitly authorized launching HOI4 in this session.",
            },
        },
        required=["confirm_user_authorized"],
        read_only=False,
    ),
]


def _capture_payload(
    hwnd: int,
    max_width: int = 1280,
    return_inline: bool = True,
    pre_captured: tuple[bytes, int, int, str] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    info = describe_window(hwnd)
    if info is None:
        raise ToolInputError("Target window is not visible or whitelisted.")
    if pre_captured is not None:
        rgb, cw, ch, method = pre_captured
    else:
        rgb, cw, ch, method = capture_window_rgb(hwnd)
    scaled_rgb, iw, ih = downsample_rgb(rgb, cw, ch, max_width)
    png_bytes = encode_png_rgb(scaled_rgb, iw, ih)
    saved_path = save_capture_png(png_bytes, info["process_name"])
    capture_id = cache_capture(
        hwnd=info["hwnd"],
        pid=info["pid"],
        process_name=info["process_name"],
        client_w=cw,
        client_h=ch,
        image_w=iw,
        image_h=ih,
        native_rgb=rgb,
    )
    meta = {
        "capture_id": capture_id,
        "hwnd": info["hwnd"],
        "process_name": info["process_name"],
        "title": info["title"],
        "capture_method": method,
        "client_width": cw,
        "client_height": ch,
        "image_width": iw,
        "image_height": ih,
        "png_bytes": len(png_bytes),
        "saved_path": saved_path,
        "note": (
            "Pass capture_id for stale-window checks (and automatic image_width/image_height), "
            "or call zoom_hoi4_capture on small/dense UI regions to get a native-resolution zoom_id."
        ),
    }
    extra_blocks: list[dict[str, Any]] = []
    if return_inline:
        extra_blocks.append(
            {
                "type": "image",
                "data": base64.b64encode(png_bytes).decode("ascii"),
                "mimeType": "image/png",
            }
        )
    return meta, extra_blocks


def _resolve_zoom_source_capture(args: dict[str, Any]) -> dict[str, Any]:
    """Return a cached native capture for zoom_hoi4_capture (capturing fresh if needed)."""
    raw_cid = args.get("capture_id")
    if raw_cid:
        cap = _CAPTURE_CACHE.get(str(raw_cid))
        if cap is None:
            raise ToolInputError(
                f"Unknown or expired capture_id '{raw_cid}'. Call capture_hoi4_window first."
            )
        if args.get("hwnd") is not None and int(args["hwnd"]) != cap["hwnd"]:
            raise ToolInputError(
                f"capture_id '{raw_cid}' belongs to hwnd={cap['hwnd']}, not hwnd={args['hwnd']}."
            )
        return cap

    info = resolve_target_window(args)
    latest_id = _LAST_CAPTURE_BY_HWND.get(info["hwnd"])
    if latest_id and latest_id in _CAPTURE_CACHE:
        cap = _CAPTURE_CACHE[latest_id]
        if cap["client_width"] == info["client_width"] and cap["client_height"] == info["client_height"]:
            return cap

    meta, _ = _capture_payload(info["hwnd"], max_width=1280, return_inline=False)
    return _CAPTURE_CACHE[meta["capture_id"]]


def handle_zoom_capture(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    cap = _resolve_zoom_source_capture(args)
    cw, ch = cap["client_width"], cap["client_height"]
    coord_space = str(args.get("coord_space") or "normalized")
    image_w = args.get("image_width") if args.get("image_width") is not None else cap["image_width"]
    image_h = args.get("image_height") if args.get("image_height") is not None else cap["image_height"]
    px1, py1 = validate_client_coords(float(args["x1"]), float(args["y1"]), cw, ch, coord_space, image_w, image_h)
    px2, py2 = validate_client_coords(float(args["x2"]), float(args["y2"]), cw, ch, coord_space, image_w, image_h)
    pad_ratio = _opt_float(args, "pad_ratio", 0.15)
    crop_x, crop_y, crop_w, crop_h = compute_crop_rect(px1, py1, px2, py2, cw, ch, pad_ratio=pad_ratio)
    cropped_rgb = crop_rgb(cap["native_rgb"], cw, ch, crop_x, crop_y, crop_w, crop_h)
    max_width = _opt_int(args, "max_width", 1024)
    scaled_rgb, zw, zh = downsample_rgb(cropped_rgb, crop_w, crop_h, max_width)
    png_bytes = encode_png_rgb(scaled_rgb, zw, zh)
    saved_path = save_capture_png(png_bytes, f"zoom_{cap['process_name']}")
    zoom_id = cache_zoom(
        capture_id=cap["capture_id"],
        hwnd=cap["hwnd"],
        client_w=cw,
        client_h=ch,
        crop_x=crop_x,
        crop_y=crop_y,
        crop_w=crop_w,
        crop_h=crop_h,
        zoom_w=zw,
        zoom_h=zh,
    )
    meta = {
        "zoom_id": zoom_id,
        "capture_id": cap["capture_id"],
        "hwnd": cap["hwnd"],
        "process_name": cap["process_name"],
        "client_width": cw,
        "client_height": ch,
        "client_rect": {"x": crop_x, "y": crop_y, "width": crop_w, "height": crop_h},
        "zoom_width": zw,
        "zoom_height": zh,
        "png_bytes": len(png_bytes),
        "saved_path": saved_path,
        "note": (
            f"Pass zoom_id='{zoom_id}' with (x, y) in [0..{zw - 1}, 0..{zh - 1}] to "
            "click_hoi4_window, move_hoi4_cursor, scroll_hoi4_window, or drag_hoi4_window."
        ),
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "return_inline_image", True):
        extra.append(
            {
                "type": "image",
                "data": base64.b64encode(png_bytes).decode("ascii"),
                "mimeType": "image/png",
            }
        )
    return meta, extra


def handle_wait_screen(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    info = resolve_target_window(args)
    hwnd = info["hwnd"]
    mode = str(args.get("mode") or "settle").strip().lower()
    if mode not in {"settle", "until_change"}:
        raise ToolInputError("mode must be 'settle' or 'until_change'.")
    default_wait = 1000 if mode == "settle" else 5000
    wait_ms = max(100, min(30000, _opt_int(args, "wait_ms", default_wait)))
    poll_ms = max(100, min(2000, _opt_int(args, "poll_ms", 250)))
    min_change_ratio = max(0.0001, min(0.5, _opt_float(args, "min_change_ratio", 0.002)))
    max_width = _opt_int(args, "max_width", 1280)
    return_inline = _opt_bool(args, "return_inline_image", True)

    baseline: dict[str, Any] | None = None
    raw_cid = args.get("capture_id")
    if raw_cid:
        baseline = _CAPTURE_CACHE.get(str(raw_cid))
        if baseline is None:
            raise ToolInputError(f"Unknown or expired capture_id '{raw_cid}'.")
        if baseline["hwnd"] != hwnd:
            raise ToolInputError(f"capture_id '{raw_cid}' belongs to hwnd={baseline['hwnd']}, not hwnd={hwnd}.")
    else:
        latest_id = _LAST_CAPTURE_BY_HWND.get(hwnd)
        if latest_id and latest_id in _CAPTURE_CACHE:
            baseline = _CAPTURE_CACHE[latest_id]
        else:
            meta, _ = _capture_payload(hwnd, max_width=max_width, return_inline=False)
            baseline = _CAPTURE_CACHE[meta["capture_id"]]

    start_t = time.monotonic()
    last_diff: dict[str, Any] = {"dimensions_changed": False, "mean_abs_diff": 0.0, "changed_pixel_ratio": 0.0}
    changed = False
    latest_frame: tuple[bytes, int, int, str] | None = None

    if mode == "settle":
        time.sleep(wait_ms / 1000.0)
        latest_frame = capture_window_rgb(hwnd)
        rgb, cw, ch, _ = latest_frame
        last_diff = rgb_frame_diff(
            baseline["native_rgb"], baseline["client_width"], baseline["client_height"], rgb, cw, ch
        )
        changed = bool(last_diff["dimensions_changed"] or last_diff["changed_pixel_ratio"] >= min_change_ratio)
    else:
        deadline = start_t + (wait_ms / 1000.0)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(poll_ms / 1000.0, remaining))
            latest_frame = capture_window_rgb(hwnd)
            rgb, cw, ch, _ = latest_frame
            last_diff = rgb_frame_diff(
                baseline["native_rgb"], baseline["client_width"], baseline["client_height"], rgb, cw, ch
            )
            if last_diff["dimensions_changed"] or last_diff["changed_pixel_ratio"] >= min_change_ratio:
                changed = True
                break

    elapsed_ms = int(round((time.monotonic() - start_t) * 1000))
    payload: dict[str, Any] = {
        "hwnd": hwnd,
        "mode": mode,
        "changed": changed,
        "timed_out": (mode == "until_change" and not changed),
        "elapsed_ms": elapsed_ms,
        "baseline_capture_id": baseline["capture_id"],
        "diff": last_diff,
    }
    extra: list[dict[str, Any]] = []
    if changed and latest_frame is not None:
        cap_meta, extra = _capture_payload(
            hwnd, max_width=max_width, return_inline=return_inline, pre_captured=latest_frame
        )
        payload["capture"] = cap_meta
    else:
        payload["note"] = "Screen unchanged since baseline capture; previous screenshot still stands."
    return payload, extra


def handle_move_cursor(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    info = resolve_target_window(args)
    info = ensure_foreground(info["hwnd"], auto_focus=_opt_bool(args, "auto_focus", True))
    cx, cy = resolve_action_coords(args, info, float(args["x"]), float(args["y"]))
    sx = info["client_screen_origin"]["x"] + cx
    sy = info["client_screen_origin"]["y"] + cy
    verify_point_not_occluded(sx, sy, info["hwnd"], info["pid"])
    move_mouse_screen(sx, sy)
    wait_ms = _opt_int(args, "wait_after_ms", 350)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "moved": True,
        "hwnd": info["hwnd"],
        "process_name": info["process_name"],
        "client_xy": {"x": cx, "y": cy},
        "screen_xy": {"x": sx, "y": sy},
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", True):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def get_current_desktop_name() -> str | None:
    if not IS_WINDOWS:
        return None
    desk = user32.GetThreadDesktop(kernel32.GetCurrentThreadId())
    if not desk:
        return None
    buf = ctypes.create_unicode_buffer(256)
    needed = wintypes.DWORD(0)
    if user32.GetUserObjectInformationW(desk, 2, buf, ctypes.sizeof(buf), ctypes.byref(needed)):
        return buf.value
    return None


def handle_list_windows(_args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    windows = list_allowed_windows()
    desktop_name = get_current_desktop_name()
    payload: dict[str, Any] = {
        "allowed_processes": sorted(ALLOWED_PROCESSES),
        "desktop_name": desktop_name,
        "window_count": len(windows),
        "windows": windows,
    }
    if not windows and desktop_name and desktop_name.lower() != "default":
        payload["warning"] = (
            f"MCP server is running on isolated desktop '{desktop_name}' instead of the interactive 'Default' "
            "desktop, so Win32 EnumWindows cannot see HOI4/Launcher/Steam windows on your screen. "
            "Run hoi4_desktop directly from an unsandboxed host MCP runtime (not inside a sandboxed shell)."
        )
    return payload, []


def handle_capture_window(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    info = resolve_target_window(args)
    max_width = _opt_int(args, "max_width", 1280)
    return_inline = _opt_bool(args, "return_inline_image", True)
    return _capture_payload(info["hwnd"], max_width=max_width, return_inline=return_inline)


def handle_focus_window(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    info = resolve_target_window(args)
    focused = ensure_foreground(info["hwnd"], auto_focus=True)
    return {"focused": True, "window": focused}, []


def handle_click_window(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    info = resolve_target_window(args)
    auto_focus = _opt_bool(args, "auto_focus", True)
    info = ensure_foreground(info["hwnd"], auto_focus=auto_focus)
    cx, cy = resolve_action_coords(args, info, float(args["x"]), float(args["y"]))
    sx = info["client_screen_origin"]["x"] + cx
    sy = info["client_screen_origin"]["y"] + cy
    verify_point_not_occluded(sx, sy, info["hwnd"], info["pid"])
    button = str(args.get("button") or "left")
    clicks = _opt_int(args, "clicks", 1)
    if not 1 <= clicks <= 3:
        raise ToolInputError("clicks must be 1, 2, or 3.")
    hold_ms = _opt_int(args, "hold_ms", 40)
    click_screen(sx, sy, button=button, clicks=clicks, hold_ms=hold_ms)
    wait_ms = _opt_int(args, "wait_after_ms", 200)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "clicked": True,
        "hwnd": info["hwnd"],
        "process_name": info["process_name"],
        "client_xy": {"x": cx, "y": cy},
        "screen_xy": {"x": sx, "y": sy},
        "button": button,
        "clicks": clicks,
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", False):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def handle_drag_window(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    info = resolve_target_window(args)
    info = ensure_foreground(info["hwnd"], auto_focus=_opt_bool(args, "auto_focus", True))

    raw_path = args.get("path")
    waypoints: list[tuple[int, int]] = []
    if raw_path is not None:
        if not isinstance(raw_path, list) or not (2 <= len(raw_path) <= 32):
            raise ToolInputError("path must be an array of 2 to 32 {x, y} points.")
        for pt in raw_path:
            if not isinstance(pt, dict) or "x" not in pt or "y" not in pt:
                raise ToolInputError("Each point in path must be an object with numeric x and y.")
            waypoints.append(resolve_action_coords(args, info, float(pt["x"]), float(pt["y"])))
    else:
        for req_key in ("start_x", "start_y", "end_x", "end_y"):
            if args.get(req_key) is None:
                raise ToolInputError("Provide either path=[{x,y}, ...] or start_x, start_y, end_x, end_y.")
        waypoints.append(resolve_action_coords(args, info, float(args["start_x"]), float(args["start_y"])))
        waypoints.append(resolve_action_coords(args, info, float(args["end_x"]), float(args["end_y"])))

    ox, oy = info["client_screen_origin"]["x"], info["client_screen_origin"]["y"]
    verify_point_not_occluded(ox + waypoints[0][0], oy + waypoints[0][1], info["hwnd"], info["pid"])

    button = str(args.get("button") or "left")
    down_up = {
        "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    }
    if button not in down_up:
        raise ToolInputError("button must be 'left', 'right', or 'middle'.")
    down_flag, up_flag = down_up[button]
    seg_count = len(waypoints) - 1
    steps_per_seg = max(2, min(40, _opt_int(args, "steps", 12)))
    if steps_per_seg * seg_count > 120:
        steps_per_seg = max(2, 120 // seg_count)

    move_mouse_screen(ox + waypoints[0][0], oy + waypoints[0][1])
    time.sleep(0.03)
    _send_inputs([INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dwFlags=down_flag))])
    try:
        for seg_idx in range(seg_count):
            sx1, sy1 = waypoints[seg_idx]
            sx2, sy2 = waypoints[seg_idx + 1]
            for i in range(1, steps_per_seg + 1):
                check_failsafe()
                tx = ox + int(round(sx1 + (sx2 - sx1) * i / steps_per_seg))
                ty = oy + int(round(sy1 + (sy2 - sy1) * i / steps_per_seg))
                move_mouse_screen(tx, ty)
                time.sleep(0.015)
    finally:
        _send_inputs([INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dwFlags=up_flag))])

    wait_ms = _opt_int(args, "wait_after_ms", 150)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "dragged": True,
        "hwnd": info["hwnd"],
        "start_client": {"x": waypoints[0][0], "y": waypoints[0][1]},
        "end_client": {"x": waypoints[-1][0], "y": waypoints[-1][1]},
        "waypoints": len(waypoints),
        "button": button,
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", False):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def handle_scroll_window(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    info = resolve_target_window(args)
    info = ensure_foreground(info["hwnd"], auto_focus=_opt_bool(args, "auto_focus", True))

    default_x = 0.5
    default_y = 0.5
    if args.get("zoom_id") and str(args["zoom_id"]) in _ZOOM_CACHE:
        z = _ZOOM_CACHE[str(args["zoom_id"])]
        default_x = z["zoom_width"] / 2.0
        default_y = z["zoom_height"] / 2.0
    cx, cy = resolve_action_coords(args, info, _opt_float(args, "x", default_x), _opt_float(args, "y", default_y))

    v_notches = _opt_int(args, "notches", 0)
    h_notches = _opt_int(args, "horizontal_notches", 0)
    direction = args.get("direction")
    if direction is not None:
        dir_norm = str(direction).strip().lower()
        amt = _opt_int(args, "amount", 3)
        if not 1 <= amt <= 20:
            raise ToolInputError("amount must be within [1, 20].")
        if dir_norm == "up":
            v_notches = amt
        elif dir_norm == "down":
            v_notches = -amt
        elif dir_norm == "right":
            h_notches = amt
        elif dir_norm == "left":
            h_notches = -amt
        else:
            raise ToolInputError("direction must be one of: 'up', 'down', 'left', 'right'.")

    if v_notches == 0 and h_notches == 0:
        raise ToolInputError("Provide non-zero notches, horizontal_notches, or direction.")
    if abs(v_notches) > 20 or abs(h_notches) > 20:
        raise ToolInputError("notches and horizontal_notches must be within [-20, 20].")

    sx = info["client_screen_origin"]["x"] + cx
    sy = info["client_screen_origin"]["y"] + cy
    verify_point_not_occluded(sx, sy, info["hwnd"], info["pid"])
    move_mouse_screen(sx, sy)
    time.sleep(0.03)
    if v_notches != 0:
        delta_v = (v_notches * 120) & 0xFFFFFFFF
        _send_inputs([INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(mouseData=delta_v, dwFlags=MOUSEEVENTF_WHEEL))])
    if h_notches != 0:
        delta_h = (h_notches * 120) & 0xFFFFFFFF
        _send_inputs([INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(mouseData=delta_h, dwFlags=MOUSEEVENTF_HWHEEL))])

    wait_ms = _opt_int(args, "wait_after_ms", 150)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "scrolled": True,
        "hwnd": info["hwnd"],
        "client_xy": {"x": cx, "y": cy},
        "notches": v_notches,
        "horizontal_notches": h_notches,
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", False):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def handle_send_keys(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    info = resolve_target_window(args)
    info = ensure_foreground(info["hwnd"], auto_focus=_opt_bool(args, "auto_focus", True))

    chords: list[list[str]] = []
    if args.get("key_chord") is not None:
        chords = parse_key_chord(str(args["key_chord"]))
    elif args.get("keys") is not None:
        keys = args.get("keys")
        if not isinstance(keys, list):
            raise ToolInputError("keys must be an array of key names.")
        chords = [keys]
    else:
        raise ToolInputError("Provide either keys=[...] or key_chord='...'.")

    # Validate every chord up front before sending any input.
    for chord in chords:
        validate_key_combo(chord)

    hold_ms = _opt_int(args, "hold_ms", 40)
    for idx, chord in enumerate(chords):
        send_key_combo(chord, hold_ms=hold_ms)
        if idx + 1 < len(chords):
            time.sleep(0.05)

    wait_ms = _opt_int(args, "wait_after_ms", 120)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "sent_keys": chords[0] if len(chords) == 1 else chords,
        "hwnd": info["hwnd"],
        "process_name": info["process_name"],
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", False):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def handle_type_text(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    info = resolve_target_window(args)
    info = ensure_foreground(info["hwnd"], auto_focus=_opt_bool(args, "auto_focus", True))
    text = str(args["text"])
    type_text_directx(text, interval_ms=_opt_int(args, "interval_ms", 18))
    press_enter = _opt_bool(args, "press_enter", False)
    if press_enter:
        time.sleep(0.04)
        send_key_combo(["enter"], hold_ms=35)
    wait_ms = _opt_int(args, "wait_after_ms", 120)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "typed_chars": len(text),
        "pressed_enter": press_enter,
        "hwnd": info["hwnd"],
        "process_name": info["process_name"],
    }
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", False):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def handle_lookup_console_commands(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    query = str(args.get("query") or "")
    if len(query) > 120 or "\n" in query or "\r" in query:
        raise ToolInputError("query must be a single line of at most 120 characters.")
    category = str(args.get("category") or "all")
    release_only = _opt_bool(args, "release_only", True)
    limit = _opt_int(args, "limit", 20)
    if not 1 <= limit <= 100:
        raise ToolInputError("limit must be between 1 and 100.")
    raw_game_root = args.get("game_root")
    game_root: Path | None = None
    if raw_game_root:
        candidate = Path(os.path.expandvars(os.path.expanduser(str(raw_game_root)))).resolve()
        if not candidate.is_dir():
            raise ToolInputError(f"game_root is not an existing directory: {candidate}")
        game_root = candidate
    try:
        payload = lookup_console_commands(
            query=query,
            category=category,
            release_only=release_only,
            limit=limit,
            game_root=game_root,
        )
    except ValueError as exc:
        raise ToolInputError(str(exc)) from exc
    return payload, []


def handle_run_console_command(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    check_failsafe()
    command = str(args.get("command") or "").strip()
    if not command or "\n" in command or "\r" in command:
        raise ToolInputError("command must be a non-empty single-line HOI4 console command.")
    if len(command) > 300:
        raise ToolInputError("command is capped at 300 characters.")
    advisory = inspect_console_command(command)
    info = resolve_target_window({"hwnd": args.get("hwnd"), "target": "hoi4"}, allowed_subset=HOI4_GAME_PROCESSES)
    info = ensure_foreground(info["hwnd"], auto_focus=True)

    # Open console (`), type command, press Enter, optionally close console (`).
    send_key_combo(["tilde"], hold_ms=45)
    time.sleep(0.18)
    type_text_directx(command, interval_ms=16)
    time.sleep(0.06)
    send_key_combo(["enter"], hold_ms=45)
    time.sleep(0.18)
    close_console = _opt_bool(args, "close_console", True)
    if close_console:
        send_key_combo(["tilde"], hold_ms=45)

    wait_ms = _opt_int(args, "wait_after_ms", 400)
    if wait_ms > 0:
        time.sleep(min(5.0, wait_ms / 1000.0))

    payload: dict[str, Any] = {
        "executed": True,
        "hwnd": info["hwnd"],
        "command": command,
        "closed_console": close_console,
    }
    if advisory:
        payload["command_advisory"] = advisory
    extra: list[dict[str, Any]] = []
    if _opt_bool(args, "capture_after", False):
        cap_meta, extra = _capture_payload(info["hwnd"], max_width=_opt_int(args, "max_width", 1280))
        payload["capture"] = cap_meta
    return payload, extra


def handle_launch_hoi4_steam(args: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    require_windows()
    if args.get("confirm_user_authorized") is not True:
        raise ToolInputError(
            "Refused to launch HOI4: confirm_user_authorized must be true after explicit user approval."
        )
    uri = f"steam://rungameid/{HOI4_STEAM_APP_ID}"
    res = shell32.ShellExecuteW(None, "open", uri, None, None, SW_SHOW)
    if (res or 0) <= 32:
        raise ToolInputError(f"ShellExecuteW failed to open {uri} (code {res}). Is Steam installed?")
    return {"launched": True, "uri": uri, "note": "Wait for Paradox Launcher / hoi4.exe and call list_hoi4_windows."}, []


TOOL_HANDLERS = {
    "list_hoi4_windows": handle_list_windows,
    "capture_hoi4_window": handle_capture_window,
    "zoom_hoi4_capture": handle_zoom_capture,
    "wait_hoi4_screen": handle_wait_screen,
    "focus_hoi4_window": handle_focus_window,
    "move_hoi4_cursor": handle_move_cursor,
    "click_hoi4_window": handle_click_window,
    "drag_hoi4_window": handle_drag_window,
    "scroll_hoi4_window": handle_scroll_window,
    "send_hoi4_keys": handle_send_keys,
    "type_hoi4_text": handle_type_text,
    "lookup_hoi4_console_commands": handle_lookup_console_commands,
    "run_hoi4_console_command": handle_run_console_command,
    "launch_hoi4_steam": handle_launch_hoi4_steam,
}


# ---------------------------------------------------------------------------
# MCP JSON-RPC Stdio Transport
# ---------------------------------------------------------------------------


def write_message(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def rpc_result(request_id: Any, result: dict[str, Any]) -> None:
    write_message({"jsonrpc": "2.0", "id": request_id, "result": result})


def rpc_error(request_id: Any, code: int, message: str) -> None:
    write_message({"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}})


def as_tool_result(
    payload: dict[str, Any],
    extra_content: list[dict[str, Any]] | None = None,
    is_error: bool = False,
) -> dict[str, Any]:
    content: list[dict[str, Any]] = [
        {"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}
    ]
    if extra_content:
        content.extend(extra_content)
    return {
        "content": content,
        "structuredContent": payload,
        "isError": is_error,
    }


def handle_request(message: dict[str, Any]) -> None:
    method = message.get("method")
    request_id = message.get("id")
    if request_id is None:
        return
    if method == "initialize":
        requested = str((message.get("params") or {}).get("protocolVersion") or "")
        protocol = requested if requested in SUPPORTED_PROTOCOLS else LATEST_PROTOCOL
        rpc_result(
            request_id,
            {
                "protocolVersion": protocol,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Process-whitelisted local Windows desktop automation strictly for user-authorized "
                    "Hearts of Iron IV testing (hoi4.exe, Paradox Launcher, Steam). Always follow "
                    "hoi4-content-builder/workflows/test-mod.md authorization and restoration rules."
                ),
            },
        )
        return
    if method == "ping":
        rpc_result(request_id, {})
        return
    if method == "tools/list":
        rpc_result(request_id, {"tools": TOOLS})
        return
    if method == "tools/call":
        params = message.get("params") or {}
        name = params.get("name")
        if name not in TOOL_HANDLERS:
            rpc_error(request_id, -32602, f"Unknown tool: {name}")
            return
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            rpc_error(request_id, -32602, "Tool arguments must be an object")
            return
        try:
            result_data, extra_blocks = TOOL_HANDLERS[name](arguments)
        except ToolInputError as exc:
            rpc_result(request_id, as_tool_result({"error": str(exc)}, is_error=True))
        except Exception as exc:
            print(f"{name} failed: {type(exc).__name__}: {exc}", file=sys.stderr)
            rpc_result(
                request_id,
                as_tool_result(
                    {"error": f"{name} failed locally: {type(exc).__name__}: {exc}"},
                    is_error=True,
                ),
            )
        else:
            rpc_result(request_id, as_tool_result(result_data, extra_blocks))
        return
    rpc_error(request_id, -32601, f"Method not found: {method}")


def main() -> int:
    for raw in sys.stdin.buffer:
        if len(raw) > MAX_MESSAGE_BYTES:
            print("Rejected oversized MCP message", file=sys.stderr)
            return 65
        if not raw.strip():
            continue
        try:
            message = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            rpc_error(None, -32700, f"Parse error: {exc}")
            continue
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            rpc_error(message.get("id") if isinstance(message, dict) else None, -32600, "Invalid JSON-RPC request")
            continue
        handle_request(message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
