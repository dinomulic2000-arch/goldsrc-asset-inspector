"""Builders for tiny synthetic GoldSrc files (no real game assets are used)."""

import struct


def build_mdl(
    textures=(("tex.bmp", 64, 32),),
    seqs=(("idle", 30.0, 1, 30, ()),),
    name="test.mdl",
):
    """seqs: (name, fps, flags, frames, [(frame, event, options), ...])."""
    header = bytearray(244)
    header[0:4] = b"IDST"
    struct.pack_into("<i", header, 4, 10)
    header[8 : 8 + len(name)] = name.encode()
    body = bytearray()
    tex_off = 244
    for tname, w, h in textures:
        rec = bytearray(80)
        rec[: len(tname)] = tname.encode()
        struct.pack_into("<iii", rec, 64, 0, w, h)
        body += rec
    seq_off = tex_off + len(body)
    ev_off = seq_off + len(seqs) * 176
    seq_blob, ev_blob = bytearray(), bytearray()
    for sname, fps, flags, frames, events in seqs:
        rec = bytearray(176)
        rec[: len(sname)] = sname.encode()
        struct.pack_into("<f", rec, 32, fps)
        struct.pack_into("<i", rec, 36, flags)
        first = ev_off + len(ev_blob) if events else 0
        struct.pack_into("<iii", rec, 48, len(events), first, frames)
        seq_blob += rec
        for frame, event, opts in events:
            e = bytearray(76)
            struct.pack_into("<3i", e, 0, frame, event, 0)
            e[12 : 12 + len(opts)] = opts.encode()
            ev_blob += e
    struct.pack_into("<ii", header, 164, len(seqs), seq_off)
    struct.pack_into("<ii", header, 180, len(textures), tex_off)
    return bytes(header + body + seq_blob + ev_blob)


def build_spr(w=16, h=16, frames=3):
    return b"IDSP" + struct.pack("<iiifiiii i".replace(" ", ""), 2, 0, 1, 8.0, w, h, frames, 0, 0)


def build_wav(rate=22050, bits=16, ch=1, seconds=1.0, tag=1):
    n = int(rate * ch * (bits // 8) * seconds)
    fmt = struct.pack("<HHIIHH", tag, ch, rate, rate * ch * bits // 8, ch * bits // 8, bits)
    chunks = b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", n) + b"\0" * n
    return b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks


def build_bsp(entities, brush_models=3):
    ent = entities.encode("latin-1") + b"\0"
    tex = struct.pack("<i", 5)
    models = b"\0" * (64 * brush_models)
    header_len = 4 + 15 * 8
    blobs = {0: ent, 2: tex, 14: models}
    out, lumps, pos = bytearray(), [], header_len
    for i in range(15):
        blob = blobs.get(i, b"")
        lumps.append((pos if blob else 0, len(blob)))
        out += blob
        pos += len(blob)
    head = struct.pack("<i", 30) + b"".join(struct.pack("<ii", *lump) for lump in lumps)
    return head + bytes(out)
