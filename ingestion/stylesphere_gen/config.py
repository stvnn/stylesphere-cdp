"""Load the three versioned config files."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

DEFAULT_CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


@dataclass
class Config:
    profile: str
    seed: int
    customers: int
    gen: dict
    noise: dict
    hashes: dict = field(default_factory=dict)

    @property
    def end_date(self) -> date:
        return date.fromisoformat(self.gen["period"]["end_date"])

    @property
    def days(self) -> int:
        return int(self.gen["period"]["days"])


def _read(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    return yaml.safe_load(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def load_config(
    profile: str = "ci",
    seed: int | None = None,
    customers: int | None = None,
    config_dir: Path | None = None,
) -> Config:
    cdir = Path(config_dir) if config_dir else DEFAULT_CONFIG_DIR
    profiles, h1 = _read(cdir / "profiles.yml")
    noise, h2 = _read(cdir / "noise.yml")
    gen, h3 = _read(cdir / "generation.yml")
    if profile not in profiles["profiles"]:
        raise SystemExit(f"Unknown profile '{profile}'. Known: {', '.join(profiles['profiles'])}")
    n = customers if customers is not None else int(profiles["profiles"][profile]["customers"])
    s = seed if seed is not None else int(profiles["default_seed"])
    if abs(sum(gen["source_patterns"].values()) - 1.0) > 1e-9:
        raise SystemExit("source_patterns must sum to 1")
    return Config(
        profile=profile,
        seed=s,
        customers=n,
        gen=gen,
        noise=noise,
        hashes={"profiles.yml": h1, "noise.yml": h2, "generation.yml": h3},
    )
