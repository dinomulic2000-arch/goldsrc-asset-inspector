# The 512 precache limit

GoldSrc keeps separate tables for precached **sounds**, **models** and **generic** resources,
each capped at 512 entries. Plugins fill them in `plugin_precache()`; the map adds its own
brush models (`*1`, `*2`, ...) and any entity-referenced files.

## Symptoms seen in practice

* Server crashes while changing map, sometimes followed by an engine assertion pop-up on the
  *next* start (a consequence of the crash, not its cause).
* Only some maps fail, because maps consume different numbers of model slots.

## Diagnosis

1. `goldsrc-inspector sma <scripting dir>` - how many slots do plugins request?
2. `goldsrc-inspector budget --sma <dir> --map <map.bsp>` - add the map.
3. Remove duplicates (several plugins precaching the same file only cost one slot).

## Caveats

Counts are estimates (see README). Treat results within ~10 slots of the limit as "too close".
