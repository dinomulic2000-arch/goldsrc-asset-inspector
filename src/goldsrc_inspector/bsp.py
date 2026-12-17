"""Reader for GoldSrc BSP v30 maps: entity lump, brush models, texture count."""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass, field

from .errors import FormatError

LUMP_ENTITIES, LUMP_TEXTURES, LUMP_MODELS = 0, 2, 14
NUM_LUMPS = 15
MODEL_SIZE = 64
_KV = re.compile(r'"([^"]*)"\s+"([^"]*)"')
_ASSET = re.compile(r"\.(mdl|spr|wav)$", re.I)


@dataclass
class BspInfo:
    path: str
    size: int
    brush_models: int
    textures: int
    entities: list = field(default_factory=list)

    def assets(self, ext: str) -> list:
        ext = ext.lower()
        found = {v.replace("\\", "/") for e in self.entities for v in e.values()
                 if _ASSET.search(v) and v.lower().endswith(ext)}
        return sorted(found, key=str.lower)

    @property
    def entity_count(self) -> int:
        return len(self.entities)


def parse_entities(text: str) -> list:
    out = []
    for block in re.findall(r"\{(.*?)\}", text, re.S):
        out.append({k.lower(): v for k, v in _KV.findall(block)})
    return out


def parse_bsp(data: bytes, path: str = "") -> BspInfo:
    if len(data) < 4 + NUM_LUMPS * 8:
        raise FormatError("file too small for a BSP header")
    (version,) = struct.unpack_from("<i", data, 0)
    if version != 30:
        raise FormatError(f"unsupported BSP version {version} (expected 30)")
    lumps = [struct.unpack_from("<ii", data, 4 + i * 8) for i in range(NUM_LUMPS)]
    for i, (off, length) in enumerate(lumps):
        if off < 0 or length < 0 or off + length > len(data):
            raise FormatError(f"lump {i} lies outside the file")
    eo, el = lumps[LUMP_ENTITIES]
    text = data[eo : eo + el].split(b"\0", 1)[0].decode("latin-1")
    to, tl = lumps[LUMP_TEXTURES]
    n_tex = struct.unpack_from("<i", data, to)[0] if tl >= 4 else 0
    mo, ml = lumps[LUMP_MODELS]
    return BspInfo(path, len(data), ml // MODEL_SIZE, n_tex, parse_entities(text))
