"""Parser for GoldSrc sprites (``.spr``, magic ``IDSP``, version 2)."""

from __future__ import annotations

import struct
from dataclasses import dataclass

from .errors import FormatError

SPR_TYPES = {0: "vp_parallel_upright", 1: "facing_upright", 2: "vp_parallel",
             3: "oriented", 4: "vp_parallel_oriented"}
TEX_FORMATS = {0: "normal", 1: "additive", 2: "index_alpha", 3: "alpha_test"}


@dataclass(frozen=True)
class SpriteInfo:
    path: str
    size: int
    sprite_type: str
    tex_format: str
    width: int
    height: int
    frames: int


def parse_spr(data: bytes, path: str = "") -> SpriteInfo:
    if len(data) < 40:
        raise FormatError("file too small for a sprite header")
    if data[:4] != b"IDSP":
        raise FormatError(f"bad magic {data[:4]!r}, expected b'IDSP'")
    version, stype, fmt = struct.unpack_from("<3i", data, 4)
    if version != 2:
        raise FormatError(f"unsupported sprite version {version} (expected 2)")
    _radius, width, height, frames = struct.unpack_from("<fiii", data, 16)
    if not 0 < frames <= 4096 or width <= 0 or height <= 0:
        raise FormatError("implausible sprite dimensions or frame count")
    return SpriteInfo(path, len(data), SPR_TYPES.get(stype, f"unknown({stype})"),
                      TEX_FORMATS.get(fmt, f"unknown({fmt})"), width, height, frames)
