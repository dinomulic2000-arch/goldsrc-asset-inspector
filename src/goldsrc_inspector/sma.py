"""Static scan of AMX Mod X Pawn sources for precached / referenced assets."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_PRECACHE = re.compile(r'precache_(sound|model|generic)\s*\(\s*"([^"]+)"', re.I)
_LITERAL = re.compile(r'"([^"\\]+\.(?:wav|mp3|mdl|spr))"', re.I)


@dataclass
class SmaAssets:
    path: str
    sounds: set = field(default_factory=set)
    models: set = field(default_factory=set)
    generic: set = field(default_factory=set)
    literals: set = field(default_factory=set)


def _strip_comments(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def scan_sma(text: str, path: str = "") -> SmaAssets:
    clean = _strip_comments(text)
    res = SmaAssets(path)
    for kind, name in _PRECACHE.findall(clean):
        name = name.replace("\\", "/")
        {"sound": res.sounds, "model": res.models, "generic": res.generic}[kind.lower()].add(name)
    for lit in _LITERAL.findall(clean):
        res.literals.add(lit.replace("\\", "/"))
    return res
