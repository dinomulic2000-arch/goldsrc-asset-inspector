"""Parser for GoldSrc studio models (``.mdl``, magic ``IDST``, version 10).

Only what is needed for asset inspection is read: header counts, textures,
sequences and their events.  The layout follows ``studio.h`` from the HLSDK.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Optional

from .errors import FormatError

HEADER_SIZE = 244
SEQ_SIZE = 176
EVENT_SIZE = 76
TEXTURE_SIZE = 80
SOUND_EVENTS = (1004, 5004)
MAX_COUNT = 4096


def _cstr(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("ascii", "replace")


def _i32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise FormatError("header field lies outside the file")
    return struct.unpack_from("<i", data, offset)[0]


def _check_table(data: bytes, label: str, count: int, offset: int, size: int) -> None:
    if count < 0 or count > MAX_COUNT:
        raise FormatError(f"{label}: implausible count {count}")
    if count and (offset < HEADER_SIZE or offset + count * size > len(data)):
        raise FormatError(f"{label}: table lies outside the file")


@dataclass(frozen=True)
class Texture:
    name: str
    flags: int
    width: int
    height: int

    @property
    def side(self) -> int:
        return max(self.width, self.height)


@dataclass(frozen=True)
class Event:
    frame: int
    event: int
    options: str

    @property
    def sound(self) -> Optional[str]:
        """Sound file played by the event (5004 / 1004), if any."""
        if self.event in SOUND_EVENTS and self.options.strip():
            return self.options.split()[0]
        return None


@dataclass(frozen=True)
class Sequence:
    index: int
    name: str
    fps: float
    flags: int
    num_frames: int
    events: tuple = ()

    @property
    def looping(self) -> bool:
        return bool(self.flags & 1)

    @property
    def duration(self) -> float:
        return self.num_frames / self.fps if self.fps > 0 else 0.0


@dataclass
class ModelInfo:
    path: str
    name: str
    size: int
    bones: int
    hitboxes: int
    bodyparts: int
    attachments: int
    sequence_groups: int
    textures: list = field(default_factory=list)
    sequences: list = field(default_factory=list)

    @property
    def needs_t_file(self) -> bool:
        """Models without embedded textures keep them in ``<name>T.mdl``."""
        return not self.textures

    @property
    def max_texture_side(self) -> int:
        return max((t.side for t in self.textures), default=0)

    @property
    def sounds(self) -> list:
        found = {e.sound for s in self.sequences for e in s.events if e.sound}
        return sorted(found, key=str.lower)


def parse_mdl(data: bytes, path: str = "") -> ModelInfo:
    """Parse a studio model.  Raises :class:`FormatError` on invalid input."""
    if len(data) < HEADER_SIZE:
        raise FormatError("file too small for a studio header")

    magic = data[:4]
    if magic == b"IDSQ":
        raise FormatError("sequence group file (IDSQ), not a model")
    if magic != b"IDST":
        raise FormatError(f"bad magic {magic!r}, expected b'IDST'")

    version = _i32(data, 4)
    if version != 10:
        raise FormatError(f"unsupported studio version {version} (expected 10)")

    info = ModelInfo(
        path=path,
        name=_cstr(data[8:72]),
        size=len(data),
        bones=_i32(data, 140),
        hitboxes=_i32(data, 156),
        bodyparts=_i32(data, 204),
        attachments=_i32(data, 212),
        sequence_groups=_i32(data, 172),
    )

    n_tex, tex_off = _i32(data, 180), _i32(data, 184)
    _check_table(data, "textures", n_tex, tex_off, TEXTURE_SIZE)
    for i in range(n_tex):
        o = tex_off + i * TEXTURE_SIZE
        flags, width, height = struct.unpack_from("<iii", data, o + 64)
        info.textures.append(Texture(_cstr(data[o : o + 64]), flags, width, height))

    n_seq, seq_off = _i32(data, 164), _i32(data, 168)
    _check_table(data, "sequences", n_seq, seq_off, SEQ_SIZE)
    for i in range(n_seq):
        o = seq_off + i * SEQ_SIZE
        fps = struct.unpack_from("<f", data, o + 32)[0]
        flags, _act, _weight, n_ev, ev_off, n_frames = struct.unpack_from("<6i", data, o + 36)
        _check_table(data, "events", n_ev, ev_off, EVENT_SIZE)
        events = []
        for e in range(n_ev):
            eo = ev_off + e * EVENT_SIZE
            frame, event, _type = struct.unpack_from("<3i", data, eo)
            events.append(Event(frame, event, _cstr(data[eo + 12 : eo + 76])))
        info.sequences.append(
            Sequence(i, _cstr(data[o : o + 32]), fps, flags, n_frames, tuple(events))
        )

    return info
