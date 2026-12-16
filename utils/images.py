import base64
import mimetypes
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


def slugify(text: str) -> str:
    return "_".join(text.lower().replace("&", "and").split())


@st.cache_data(show_spinner=False)
def _encode(path: str, mtime: float) -> str:
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    data = base64.b64encode(Path(path).read_bytes()).decode()
    return f"data:{mime};base64,{data}"


def img_data_uri(folder: str, stem: str):
    """Return a data: URI for assets/images/<folder>/<stem>.(jpg|png|webp), or None if missing."""
    for ext in EXTENSIONS:
        path = ROOT / "assets" / "images" / folder / f"{stem}{ext}"
        if path.exists():
            return _encode(str(path), path.stat().st_mtime)
    return None