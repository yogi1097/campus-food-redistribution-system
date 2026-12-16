"""Inline SVG icons (Lucide-style strokes) shared by the screens."""


def _svg(paths: str, size: int = 18, color: str = "currentColor", stroke: float = 2, fill: str = "none") -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" '
        f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>'
    )


def icon(name: str, size: int = 18, color: str = "currentColor", stroke: float = 2) -> str:
    return _svg(_PATHS[name], size, color, stroke)


def solid(name: str, size: int = 18, color: str = "currentColor") -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{color}" aria-hidden="true">'
            f"{_SOLID[name]}</svg>")


_PATHS = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "history": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "alert": '<path d="m21.7 18-8-14a2 2 0 0 0-3.4 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3Z"/>'
             '<path d="M12 9v4M12 17h.01"/>',
    "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/>'
               '<path d="M16 8H8M16 12H8M13 16H8"/>',
    "bag": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/>'
           '<path d="M16 10a4 4 0 0 1-8 0"/>',
    "check_double": '<path d="M18 6 7 17l-5-5"/><path d="m22 10-7.5 7.5L13 16"/>',
    "card": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20"/>',
    "expand": '<path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/>',
    "arrow_left": '<path d="m12 19-7-7 7-7M19 12H5"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
    "walk": '<circle cx="13" cy="4" r="2"/><path d="m7 21 3-7 3 2v5M10 14l1-5 4 3h3M7 11l3-2"/>'
            '<path d="M19 8l2 2-2 2"/>',
    "loader": '<path d="M12 2v4M12 18v4M4.9 4.9l2.9 2.9M16.2 16.2l2.9 2.9M2 12h4M18 12h4M4.9 19.1l2.9-2.9'
              'M16.2 7.8l2.9-2.9"/>',
    "filter": '<path d="M22 3H2l8 9.5V19l4 2v-8.5Z"/>',
    "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5Z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "minus": '<path d="M5 12h14"/>',
}

_SOLID = {
    "pin": '<path d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 '
           '2.5 2.5 0 0 1 0 5z"/>',
    "clock": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 10.6 3.2 1.9-.8 1.3L11 13.2V6h2z"/>',
    "hourglass": '<path d="M6 2h12v5.2L13.4 12l4.6 4.8V22H6v-5.2l4.6-4.8L6 7.2zm2 2v2.4l4 4.2 4-4.2V4z"/>',
    "check_circle": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-1.2 14.2-4-4 1.4-1.4 2.6 2.6 5.6-5.6 '
                    '1.4 1.4z"/>',
    "info_circle": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 15h-2v-6h2zm0-8h-2V7h2z"/>',
    "alert_circle": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 15h-2v-2h2zm0-4h-2V7h2z"/>',
    "warning": '<path d="M1 21h22L12 2zm12-3h-2v-2h2zm0-4h-2v-4h2z"/>',
    "bell": '<path d="M12 22a2.5 2.5 0 0 0 2.5-2.5h-5A2.5 2.5 0 0 0 12 22zm7-6V11a7 7 0 0 0-5.5-6.8V3.5a1.5 1.5 '
            '0 0 0-3 0v.7A7 7 0 0 0 5 11v5l-2 2v1h18v-1z"/>',
    "phone": '<path d="M17 1H7a2 2 0 0 0-2 2v18a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V3a2 2 0 0 0-2-2zm0 18H7V5h10z"/>',
    "card": '<path d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 14H4v-6h16zm0-10H4'
            'V6h16z"/>',
    "list": '<path d="M3 5h2v2H3zm4 0h14v2H7zM3 11h2v2H3zm4 0h14v2H7zm-4 6h2v2H3zm4 0h14v2H7z"/>',
    "box": '<path d="M20 7.5 12 3 4 7.5V9h16zM4 10v9a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-9zm11 4H9v-2h6z"/>',
    "hand": '<path d="M9 2a1.5 1.5 0 0 1 1.5 1.5V10h.5V8a1.5 1.5 0 0 1 3 0v2h.5V9a1.5 1.5 0 0 1 3 0v1.5h.2a1.5 '
            '1.5 0 0 1 1.3 1.6V15a7 7 0 0 1-7 7h-.5a6 6 0 0 1-5-2.7L3.6 15.6a1.5 1.5 0 0 1 2.3-1.9L7.5 15V3.5A1.5 '
            '1.5 0 0 1 9 2z"/>',
    "user_off": '<path d="M2.1 3.5 3.5 2.1l18.4 18.4-1.4 1.4-3.3-3.3H4v-1c0-2.4 3.3-4.3 7.4-4.5zM12 4a4 4 0 0 1 '
                '3.9 4.9l-4.8-4.8c.3-.1.6-.1.9-.1zm8 14v.2l-4.7-4.7C18 14 20 15.7 20 18z"/>',
    "flame": '<path d="M12 2s5 5 5 10a5 5 0 0 1-10 0c0-2 1-3.5 1-3.5S9 11 11 11c0-4 1-9 1-9zm0 20a7 7 0 0 0 '
             '7-7c0-.6-.1-1.2-.2-1.8A7 7 0 0 1 12 22z"/>',
    "leaf": '<path d="M21 3c-9 0-15 4-15 11 0 1.7.5 3.3 1.3 4.6L4 22l1.4 1.4 3.4-3.4A8 8 0 0 0 13 21c6 0 8-7 '
            '8-18zM9 17c2-4 5-6 8-7-3 2-5 4-7 8z"/>',
    "bolt": '<path d="M13 2 4 14h6l-1 8 9-12h-6z"/>',
    "utensils": '<path d="M7 2v7a2 2 0 0 0 1 1.7V22h2V10.7A2 2 0 0 0 11 9V2H9.5v6h-.8V2H7.3v6h-.8V2zm10 0c-2 0'
                '-3.5 2.5-3.5 6v5H16v9h2V2z"/>',
    "building": '<path d="M4 2h12v20h-4v-4H8v4H4zm3 3v2h2V5zm4 0v2h2V5zM7 9v2h2V9zm4 0v2h2V9zm-4 4v2h2v-2zm4 0v2h2'
                'v-2zm6-4h3v13h-3z"/>',
    "calendar": '<path d="M7 2h2v2h6V2h2v2h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2zm-2 8v10'
                'h14V10z"/>',
}
