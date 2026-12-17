"""Minimal RIFF/WAVE reader that reports what the GoldSrc engine cares about."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from .errors import FormatError


@dataclass
class WavInfo:
    path: str
    size: int
    format_tag: int
    channels: int
    sample_rate: int
    bits: int
    duration: float
    warnings: list = field(default_factory=list)


def parse_wav(data: bytes, path: str = "") -> WavInfo:
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise FormatError("not a RIFF/WAVE file")
    fmt = None
    data_len = None
    pos = 12
    while pos + 8 <= len(data):
        cid = data[pos : pos + 4]
        (clen,) = struct.unpack_from("<I", data, pos + 4)
        body = pos + 8
        if cid == b"fmt ":
            if clen < 16 or body + 16 > len(data):
                raise FormatError("truncated fmt chunk")
            fmt = struct.unpack_from("<HHIIHH", data, body)
        elif cid == b"data":
            data_len = min(clen, len(data) - body)
        pos = body + clen + (clen & 1)
    if fmt is None or data_len is None:
        raise FormatError("missing fmt or data chunk")
    tag, ch, rate, byte_rate, _align, bits = fmt
    info = WavInfo(path, len(data), tag, ch, rate, bits,
                   data_len / byte_rate if byte_rate else 0.0)
    if tag != 1:
        info.warnings.append("not PCM - the engine may refuse to play it")
    if bits not in (8, 16):
        info.warnings.append(f"{bits}-bit samples - GoldSrc expects 8 or 16")
    if ch > 2:
        info.warnings.append("more than 2 channels")
    if rate > 44100:
        info.warnings.append(f"sample rate {rate} Hz is above 44100")
    return info
