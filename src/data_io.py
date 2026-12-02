"""Reading and writing the project's data files.

All timestamps are handled as timezone-aware instants in Europe/Zurich and
written as ISO 8601 strings with an explicit winter (+01:00) or summer (+02:00)
offset, so the two hours of the autumn clock change stay distinguishable.
"""

import json
from datetime import timedelta, timezone
from pathlib import Path

import pandas as pd

from src import config


def relative(path: Path) -> str:
    """Path relative to the repository root, for readable notebook output."""
    try:
        return str(Path(path).resolve().relative_to(config.ROOT))
    except ValueError:
        return str(path)


def read_raw_energy(path: Path = config.RAW_ENERGY_CSV) -> pd.DataFrame:
    """Energy-Charts download: Unix seconds plus load and solar in MW.

    Unix seconds identify absolute instants, so they are parsed in UTC and then
    converted to Swiss local time.
    """
    energy = pd.read_csv(path, encoding="utf-8-sig", usecols=["unix_seconds", "load", "solar"])
    energy["timestamp"] = (pd.to_datetime(energy["unix_seconds"], unit="s", utc=True)
                           .dt.tz_convert(config.ZONE))
    return energy


def read_weather_json(path: Path = config.RAW_WEATHER_JSON) -> pd.DataFrame:
    """Open-Meteo download (one JSON record per site) as one row per site and hour.

    Open-Meteo returns local time strings with one fixed UTC offset per site
    (``utc_offset_seconds``). Localising with that offset gives absolute instants,
    which are then converted to Europe/Zurich.
    """
    with Path(path).open(encoding="utf-8") as file:
        sites = json.load(file)

    coordinates = {(site["latitude"], site["longitude"]) for site in sites}
    if len(sites) != len(config.SITES) or coordinates != set(config.SITES):
        raise ValueError("Expected one JSON record for each of the seven project sites.")

    frames = []
    for site in sites:
        hourly = pd.DataFrame(site["hourly"])
        source_zone = timezone(timedelta(seconds=site["utc_offset_seconds"]))
        frame = hourly[config.WEATHER_COLUMNS].copy()
        frame.insert(0, "timestamp", pd.to_datetime(hourly["time"])
                     .dt.tz_localize(source_zone)
                     .dt.tz_convert(config.ZONE))
        frame["Location"] = config.SITES[(site["latitude"], site["longitude"])]
        frames.append(frame)

    return (pd.concat(frames, ignore_index=True)
            .sort_values(["timestamp", "Location"], kind="stable")
            .reset_index(drop=True))


def read_timestamped_csv(path: Path, **kwargs) -> pd.DataFrame:
    """Read a project CSV and parse its ISO 8601 ``timestamp`` column."""
    frame = pd.read_csv(path, **kwargs)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_convert(config.ZONE)
    return frame


def write_timestamped_csv(frame: pd.DataFrame, path: Path) -> Path:
    """Write a CSV with ISO 8601 timestamps (seconds and explicit offset)."""
    export = frame.copy()
    export["timestamp"] = export["timestamp"].map(lambda t: t.isoformat(timespec="seconds"))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    export.to_csv(path, index=False)
    return Path(path)
