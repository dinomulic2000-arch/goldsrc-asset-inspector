"""Estimate how close a server setup is to the engine's precache limits."""

from __future__ import annotations

from dataclasses import dataclass, field

LIMITS = {"sounds": 512, "models": 512, "generic": 512}
# Slots the engine itself reserves; the exact number depends on the build,
# so this is an estimate, not a promise.
RESERVED = {"sounds": 0, "models": 1, "generic": 0}


@dataclass
class Budget:
    sounds: set = field(default_factory=set)
    models: set = field(default_factory=set)
    generic: set = field(default_factory=set)
    brush_models: int = 0

    def add_bsp(self, info) -> None:
        self.brush_models = max(self.brush_models, max(info.brush_models - 1, 0))
        self.models.update(info.assets(".mdl") + info.assets(".spr"))
        self.sounds.update(info.assets(".wav"))

    def add_sma(self, assets) -> None:
        self.sounds |= assets.sounds
        self.models |= assets.models
        self.generic |= assets.generic

    def usage(self) -> dict:
        used = {
            "sounds": len(self.sounds) + RESERVED["sounds"],
            "models": len(self.models) + self.brush_models + RESERVED["models"],
            "generic": len(self.generic) + RESERVED["generic"],
        }
        return {k: (v, LIMITS[k], LIMITS[k] - v) for k, v in used.items()}

    def over(self) -> list:
        return [k for k, (used, lim, _) in self.usage().items() if used > lim]
