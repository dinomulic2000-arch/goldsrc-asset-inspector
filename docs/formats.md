# Format notes

* **MDL**: `IDST`, version 10, 244-byte header. Textures at header offsets 180/184 (80-byte
  records), sequences at 164/168 (176-byte records), events are 76 bytes; events 1004/5004 play sounds.
* **SPR**: `IDSP`, version 2, 40-byte header.
* **BSP**: version 30, 15 lumps; lump 0 entities, 2 textures, 14 models (64 bytes each).
* **WAV**: RIFF PCM; the engine expects 8/16-bit.

Source: HLSDK headers and public community documentation.
