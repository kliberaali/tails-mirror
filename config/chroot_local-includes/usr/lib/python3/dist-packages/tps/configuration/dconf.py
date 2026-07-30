"""Paths and marker-file semantics shared by every feature that persists
dconf settings via dump/load through tails-dconf-handler: features with no
Bindings at all (e.g. FavoriteApps) as well as features that persist dconf
settings on top of real Bindings.

Kept in their own module rather than tps.configuration.feature or .features:
tails-dconf-handler independently derives the same marker/conf paths (see its
feature_is_enabled() and conf_for_path()) and must keep agreeing with them
about where a feature's settings live, and feature.py needs them without
importing from features.py (which imports Feature from feature.py)."""

from pathlib import Path

from tps import TPS_MOUNT_POINT


def directory(tps_mount_point: str = TPS_MOUNT_POINT) -> Path:
    return Path(tps_mount_point) / "dconf"


def enabled_marker(feature_id: str, tps_mount_point: str = TPS_MOUNT_POINT) -> Path:
    # tails-dconf-handler reads this marker too, to decide whether it
    # should be persisting this feature's settings.
    return directory(tps_mount_point) / f".{feature_id}.enabled"


def write_enabled_marker(feature_id: str, tps_mount_point: str = TPS_MOUNT_POINT):
    marker = enabled_marker(feature_id, tps_mount_point)
    # Same mode as the one tails-dconf-handler creates this with
    marker.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker.touch()


def conf_paths(
    conf_basenames: tuple[str, ...],
    tps_mount_point: str = TPS_MOUNT_POINT,
) -> list[Path]:
    return [directory(tps_mount_point) / basename for basename in conf_basenames]


def interrupted_dump_paths(paths: list[Path]) -> list[Path]:
    """Leftovers of a dump that was interrupted before it could rename its
    temporary file into place."""
    return [conf.with_name(conf.name + ".tmp") for conf in paths]


def defaults_paths(paths: list[Path]) -> list[Path]:
    # tails-dconf-update-defaults records the Tails defaults it saw next to
    # each conf file, with the suffix replaced.
    return [p.with_suffix(".defaults") for p in paths]


def has_data(paths: list[Path]) -> bool:
    """Whether any conf file holds settings.

    An empty conf file means there is nothing worth offering to delete.
    That happens for the features that persist a single key, and for a
    dconf directory Tails ships no defaults of its own for
    (/org/gnome/desktop/peripherals/mouse/) as long as the user has not
    changed anything in it. A directory Tails does ship defaults for is
    never empty once it has been dumped, because "dconf dump" reports the
    effective value of every key in it, including the ones that merely
    come from those defaults."""
    return any(
        p.exists() and p.stat().st_size > 0
        for p in paths + interrupted_dump_paths(paths)
    )


def all_paths(paths: list[Path]) -> list[Path]:
    """Every path that holds a feature's dconf data: its conf files, the
    Tails-defaults snapshots tails-dconf-update-defaults keeps alongside
    them, and any interrupted-dump leftover."""
    return paths + defaults_paths(paths) + interrupted_dump_paths(paths)


def delete_data(paths: list[Path]):
    for path in all_paths(paths):
        path.unlink(missing_ok=True)
