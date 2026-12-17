"""Command line interface: ``goldsrc-inspector <command> ...``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .bsp import parse_bsp
from .budget import Budget
from .errors import FormatError
from .mdl import parse_mdl
from .sma import scan_sma
from .spr import parse_spr
from .wav import parse_wav


def _read(path: str) -> bytes:
    return Path(path).read_bytes()


def _emit(args, payload: dict, lines: list) -> None:
    print(json.dumps(payload, indent=2) if args.json else "\n".join(lines))


def cmd_mdl(args) -> int:
    m = parse_mdl(_read(args.file), args.file)
    seqs = [{"name": s.name, "frames": s.num_frames, "fps": s.fps,
             "looping": s.looping, "seconds": round(s.duration, 3)} for s in m.sequences]
    payload = {"file": args.file, "name": m.name, "bones": m.bones, "hitboxes": m.hitboxes,
               "textures": [{"name": t.name, "size": f"{t.width}x{t.height}"} for t in m.textures],
               "needs_t_file": m.needs_t_file, "sequences": seqs, "sounds": m.sounds}
    lines = [f"{args.file}: {m.size} bytes, {m.bones} bones, {m.hitboxes} hitboxes",
             f"  textures: {len(m.textures)} (largest side {m.max_texture_side}px)"
             + ("  -> keeps textures in a T file" if m.needs_t_file else ""),
             f"  sequences: {len(seqs)}"]
    lines += [f"    {s['name']:<24} {s['frames']:>4} frames {s['seconds']:>6.2f}s"
              + (" loop" if s["looping"] else "") for s in seqs]
    lines += [f"  sound: {s}" for s in m.sounds]
    _emit(args, payload, lines)
    return 0


def cmd_spr(args) -> int:
    s = parse_spr(_read(args.file), args.file)
    _emit(args, s.__dict__, [f"{args.file}: {s.width}x{s.height}, {s.frames} frame(s), "
                             f"{s.sprite_type}, {s.tex_format}"])
    return 0


def cmd_wav(args) -> int:
    w = parse_wav(_read(args.file), args.file)
    lines = [f"{args.file}: {w.channels}ch {w.sample_rate} Hz {w.bits}-bit, {w.duration:.2f}s"]
    lines += [f"  warning: {x}" for x in w.warnings]
    _emit(args, w.__dict__, lines)
    return 1 if w.warnings and args.strict else 0


def cmd_bsp(args) -> int:
    b = parse_bsp(_read(args.file), args.file)
    payload = {"file": args.file, "brush_models": b.brush_models, "textures": b.textures,
               "entities": b.entity_count, "mdl": b.assets(".mdl"),
               "spr": b.assets(".spr"), "wav": b.assets(".wav")}
    lines = [f"{args.file}: {b.size} bytes, {b.entity_count} entities, "
             f"{b.brush_models} brush models, {b.textures} textures"]
    for ext in ("mdl", "spr", "wav"):
        lines += [f"  {ext}: {a}" for a in payload[ext]]
    _emit(args, payload, lines)
    return 0


def cmd_sma(args) -> int:
    paths = [p for a in args.paths for p in (sorted(Path(a).rglob("*.sma")) if Path(a).is_dir()
                                              else [Path(a)])]
    budget = Budget()
    for p in paths:
        budget.add_sma(scan_sma(p.read_text(encoding="utf-8", errors="replace"), str(p)))
    return _print_budget(args, budget, f"{len(paths)} plugin source(s)")


def cmd_budget(args) -> int:
    budget = Budget()
    n = 0
    for a in args.sma or []:
        for p in (sorted(Path(a).rglob("*.sma")) if Path(a).is_dir() else [Path(a)]):
            budget.add_sma(scan_sma(p.read_text(encoding="utf-8", errors="replace")))
            n += 1
    if args.map:
        budget.add_bsp(parse_bsp(_read(args.map), args.map))
    what = f"{n} plugin source(s)" + (f" + map {args.map}" if args.map else "")
    return _print_budget(args, budget, what)


def _print_budget(args, budget: Budget, what: str) -> int:
    usage = budget.usage()
    payload = {k: {"used": u, "limit": lim, "free": f} for k, (u, lim, f) in usage.items()}
    lines = [f"Precache estimate for {what}:"]
    for k, (u, lim, f) in usage.items():
        state = f"OVER by {-f}" if f < 0 else f"{f} free"
        lines.append(f"  {k:<8} {u:>4} / {lim}  ({state})")
    lines.append("Note: static scan; runtime-built names and ini-driven lists are not counted.")
    _emit(args, payload, lines)
    return 1 if budget.over() else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="goldsrc-inspector",
                                description="Inspect GoldSrc assets and estimate precache usage.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, fn, help_):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("--json", action="store_true", help="machine readable output")
        sp.set_defaults(func=fn)
        return sp

    for name, fn in (("mdl", cmd_mdl), ("spr", cmd_spr), ("bsp", cmd_bsp)):
        add(name, fn, f"inspect a .{name} file").add_argument("file")
    w = add("wav", cmd_wav, "inspect a .wav file")
    w.add_argument("file")
    w.add_argument("--strict", action="store_true", help="exit 1 on warnings")
    add("sma", cmd_sma, "scan .sma sources for precache calls").add_argument("paths", nargs="+")
    b = add("budget", cmd_budget, "combine plugins and a map into a precache estimate")
    b.add_argument("--sma", action="append", help="file or directory of .sma sources")
    b.add_argument("--map", help="a .bsp file")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except FormatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
