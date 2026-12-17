# goldsrc-asset-inspector

A small, dependency-free Python CLI that reads **GoldSrc (Half-Life / Counter-Strike 1.6)**
binary formats and answers a practical question for server admins:

> *"Will my server run out of precache slots?"*

The engine allows only **512** precached sounds, **512** models and **512** generic files.
Going over it crashes the server at map start, often with an unhelpful message. This tool
parses the files and scans plugin sources so you can see the budget *before* you restart.

## Features

| Command | What it does |
|---|---|
| `mdl` | Studio model (`IDST` v10): bones, hitboxes, textures, sequences (fps, frames, duration, loop), sound events |
| `spr` | Sprite (`IDSP` v2): size, frames, type, texture format |
| `wav` | RIFF/WAVE: channels, rate, bit depth, duration, warnings for formats the engine dislikes |
| `bsp` | Map (BSP v30): entity count, brush models, texture count, referenced `.mdl/.spr/.wav` |
| `sma` | Scan AMX Mod X `.sma` sources for `precache_sound/model/generic` (comments ignored) |
| `budget` | Combine plugins + a map into one estimate against the 512 limits |

Every command supports `--json`. Exit codes: `0` ok, `1` budget exceeded / `--strict` warnings,
`2` unreadable or invalid file. Malformed input raises a clean error, never a traceback.

## Install

```bash
pip install -e .            # Python 3.9+
```

## Example

```text
$ goldsrc-inspector mdl v_claw.mdl
v_claw.mdl: 752 bytes, 0 bones, 0 hitboxes
  textures: 1 (largest side 64px)
  sequences: 2
    idle                       60 frames   2.00s loop
    skill1                     48 frames   2.00s
  sound: zombie/zo_attack1.wav

$ goldsrc-inspector budget --sma ./scripting
Precache estimate for 1 plugin source(s):
  sounds      1 / 512  (511 free)
  models      2 / 512  (510 free)
  generic     0 / 512  (512 free)
Note: static scan; runtime-built names and ini-driven lists are not counted.
```
(Output shown is real, produced from small synthetic test files.)

## Limitations (honest list)

* The budget is a **static estimate**. Filenames built at runtime or read from `.ini` files
  are not counted, and the number of slots the engine reserves for itself is approximate.
* Only the structures needed for inspection are parsed; this is not a model viewer or editor.
* Tested on **synthetic fixtures generated in the test suite**, not on copyrighted game files
  (none are included in this repository).

## Development

```bash
pip install -e ".[dev]"
ruff check . && pytest -q
```

See [`docs/precache-limits.md`](docs/precache-limits.md) and
[`docs/formats.md`](docs/formats.md).

## Why this exists

I run a Zombie Plague 5.0.8 server for friends and hit the precache limit repeatedly while
adding custom models and sounds. Finding the culprit by hand took hours, so I wrote the tool.

## AI assistance

This project was developed with help from an AI assistant (Claude). I reviewed, tested and
can explain the code. Commits and history are unmodified.

## License

MIT. Formats were implemented from public documentation (HLSDK `studio.h`, community format
notes); no third-party code is included.
