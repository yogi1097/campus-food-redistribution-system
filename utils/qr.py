"""Pickup QR codes, drawn as inline SVG so they match the design's flat square style."""
import qrcode
from qrcode.constants import ERROR_CORRECT_M


def qr_svg(text: str, size: int = 156, color: str = "#111827") -> str:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_M, border=0, box_size=1)
    qr.add_data(text)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    cells = "".join(
        f'<rect x="{x}" y="{y}" width="1" height="1"/>'
        for y, row in enumerate(matrix) for x, on in enumerate(row) if on
    )
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 {n} {n}" shape-rendering="crispEdges" '
        f'role="img" aria-label="QR code for {text}"><g fill="{color}">{cells}</g></svg>'
    )
