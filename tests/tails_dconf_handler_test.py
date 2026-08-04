"""
Unit tests for tails-dconf-handler.

Run with:
  pytest tests/

Prerequisites:
  apt install python3-pytest
"""

import importlib.machinery
import importlib.util
import tomllib
from pathlib import Path

import pytest

# ── Load the script as a module (it has no .py extension) ────────────────────

_SCRIPT = (
    Path(__file__).parent.parent
    / "config/chroot_local-includes/usr/local/lib/tails-dconf-handler"
)


def _load_module():
    loader = importlib.machinery.SourceFileLoader("tails_dconf_handler", str(_SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


mod = _load_module()

conf_for_path = mod.conf_for_path
FEATURE_FOR_PATH = mod.FEATURE_FOR_PATH
CUSTOM_KB_LIST = mod.CUSTOM_KB_LIST
CUSTOM_KB_DIR = mod.CUSTOM_KB_DIR


# ── conf_for_path ──────────────────────────────────────────────────────────────


class TestConfForPath:
    def test_favorite_apps(self):
        assert conf_for_path("/org/gnome/shell/favorite-apps") == "FavoriteApps.conf"

    def test_flatpak(self):
        # Flatpak has only one monitored path, so it needs no
        # CONF_OVERRIDES entry and falls back to "{feature}.conf".
        assert conf_for_path("/org/gnome/software/") == "Flatpak.conf"

    def test_appearance_background(self):
        assert (
            conf_for_path("/org/gnome/desktop/background/")
            == "Appearance-background.conf"
        )

    def test_appearance_paths_have_their_own_conf_file_each(self):
        # They share a feature but must not share a conf file, or
        # changing one would clobber another's settings.
        background = conf_for_path("/org/gnome/desktop/background/")
        interface = conf_for_path("/org/gnome/desktop/interface/")
        assert background == "Appearance-background.conf"
        assert interface == "Appearance-interface.conf"
        assert background != interface

    def test_mouse_and_touchpad_have_their_own_conf_file_each(self):
        # They share a feature but must not share a conf file, or enabling
        # one would clobber the other's settings.
        mouse = conf_for_path("/org/gnome/desktop/peripherals/mouse/")
        touchpad = conf_for_path("/org/gnome/desktop/peripherals/touchpad/")
        assert mouse == "MouseAndTouchpad-mouse.conf"
        assert touchpad == "MouseAndTouchpad-touchpad.conf"
        assert mouse != touchpad

    def test_custom_keyboard_shortcuts_list_and_dir_share_a_conf_file(self):
        # Both are needed to reconstruct the shortcuts, so a change to
        # either must dump to the same place.
        assert conf_for_path(CUSTOM_KB_LIST) == conf_for_path(CUSTOM_KB_DIR)

    def test_keyboard_shortcuts_paths_have_their_own_conf_file_each(self):
        # They share a feature but must not share a conf file, or
        # changing one would clobber another's settings.
        confs = {
            conf_for_path(path)
            for path in (
                "/org/gnome/desktop/wm/keybindings/",
                "/org/gnome/shell/keybindings/",
                "/org/gnome/settings-daemon/plugins/media-keys/",
                CUSTOM_KB_LIST,
            )
        }
        assert confs == {
            "KeyboardShortcuts-wm.conf",
            "KeyboardShortcuts-shell.conf",
            "KeyboardShortcuts-media-keys.conf",
            "KeyboardShortcuts-custom-keybindings.conf",
        }

    def test_screen_lock_paths_have_their_own_conf_file_each(self):
        # They share a feature but must not share a conf file, or
        # changing one would clobber another's settings.
        confs = {
            conf_for_path(path)
            for path in (
                "/org/gnome/desktop/session/idle-delay",
                "/org/gnome/desktop/screensaver/",
                "/org/gnome/desktop/notifications/show-in-lock-screen",
                "/org/gnome/desktop/privacy/usb-protection",
            )
        }
        assert confs == {
            "ScreenLock-idle-delay.conf",
            "ScreenLock-screensaver.conf",
            "ScreenLock-notifications.conf",
            "ScreenLock-privacy.conf",
        }


# ── FEATURE_FOR_PATH ─────────────────────────────────────────────────────────


class TestFeatureForPath:
    def test_every_monitored_path_maps_to_a_feature(self):
        for path in FEATURE_FOR_PATH:
            assert conf_for_path(path)  # doesn't raise

    def test_custom_keybindings_list_and_dir_share_a_feature(self):
        assert (
            FEATURE_FOR_PATH[CUSTOM_KB_LIST]
            == FEATURE_FOR_PATH[CUSTOM_KB_DIR]
            == "KeyboardShortcuts"
        )

    def test_all_keyboard_shortcuts_paths_share_a_feature(self):
        assert FEATURE_FOR_PATH["/org/gnome/desktop/wm/keybindings/"] == (
            "KeyboardShortcuts"
        )
        assert FEATURE_FOR_PATH["/org/gnome/shell/keybindings/"] == "KeyboardShortcuts"
        assert (
            FEATURE_FOR_PATH["/org/gnome/settings-daemon/plugins/media-keys/"]
            == "KeyboardShortcuts"
        )

    def test_all_screen_lock_paths_share_a_feature(self):
        assert FEATURE_FOR_PATH["/org/gnome/desktop/session/idle-delay"] == (
            "ScreenLock"
        )
        assert FEATURE_FOR_PATH["/org/gnome/desktop/screensaver/"] == "ScreenLock"
        assert (
            FEATURE_FOR_PATH["/org/gnome/desktop/notifications/show-in-lock-screen"]
            == "ScreenLock"
        )
        assert (
            FEATURE_FOR_PATH["/org/gnome/desktop/privacy/usb-protection"]
            == "ScreenLock"
        )

    def test_gnome_software_belongs_to_the_flatpak_feature(self):
        # Flatpak isn't a dconf-only feature: it has real bind mounts too
        # (see the Flatpak class in tps/configuration/features.py), and
        # persisting GNOME Software's dconf settings is extra state
        # layered on top of those, gated by the same enabled marker.
        assert FEATURE_FOR_PATH["/org/gnome/software/"] == "Flatpak"


# ── dump_missing_confs ────────────────────────────────────────────────────────


class TestDumpMissingConfs:
    def test_dumps_each_missing_appearance_conf_file_once(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_missing_confs("Appearance")

        assert sorted(dumped) == [
            "Appearance-background.conf",
            "Appearance-interface.conf",
        ]

    def test_dumps_each_missing_conf_file_once(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_missing_confs("MouseAndTouchpad")

        assert sorted(dumped) == [
            "MouseAndTouchpad-mouse.conf",
            "MouseAndTouchpad-touchpad.conf",
        ]

    def test_dumps_each_missing_screen_lock_conf_file_once(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_missing_confs("ScreenLock")

        assert sorted(dumped) == [
            "ScreenLock-idle-delay.conf",
            "ScreenLock-notifications.conf",
            "ScreenLock-privacy.conf",
            "ScreenLock-screensaver.conf",
        ]

    def test_dumps_each_missing_keyboard_shortcuts_conf_file_once(
        self, tmp_path, monkeypatch
    ):
        # CUSTOM_KB_LIST and CUSTOM_KB_DIR map to the same conf file;
        # dumping it twice would be wasted work.
        monkeypatch.setattr(mod, "TPS", tmp_path)
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_missing_confs("KeyboardShortcuts")

        assert sorted(dumped) == [
            "KeyboardShortcuts-custom-keybindings.conf",
            "KeyboardShortcuts-media-keys.conf",
            "KeyboardShortcuts-shell.conf",
            "KeyboardShortcuts-wm.conf",
        ]

    def test_dumps_the_missing_flatpak_conf_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_missing_confs("Flatpak")

        assert dumped == ["Flatpak.conf"]

    def test_existing_conf_files_are_left_alone(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        (tmp_path / "dconf").mkdir()
        (tmp_path / "dconf" / "FavoriteApps.conf").write_text("existing")
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: pytest.fail("should not run")
        )

        mod.dump_missing_confs("FavoriteApps")

        assert (tmp_path / "dconf" / "FavoriteApps.conf").read_text() == "existing"

    def test_creates_the_dconf_directory_privately(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        monkeypatch.setattr(mod, "dump_conf", lambda path, feature, dest: None)

        mod.dump_missing_confs("FavoriteApps")

        dconf_dir = tmp_path / "dconf"
        assert dconf_dir.is_dir()
        assert (dconf_dir.stat().st_mode & 0o777) == 0o700

    def test_does_nothing_if_persistent_storage_is_absent(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path / "absent")
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: pytest.fail("should not run")
        )

        mod.dump_missing_confs("FavoriteApps")


# ── dump_changed ──────────────────────────────────────────────────────────────


class TestDumpChanged:
    @staticmethod
    def _dconf_dir(tmp_path):
        dconf_dir = tmp_path / "dconf"
        dconf_dir.mkdir()
        return dconf_dir

    def test_dumps_when_the_feature_is_enabled(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        (self._dconf_dir(tmp_path) / ".FavoriteApps.enabled").touch()
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_changed("/org/gnome/shell/favorite-apps")

        assert dumped == ["FavoriteApps.conf"]

    def test_dumps_gnome_software_settings_when_flatpak_is_enabled(
        self, tmp_path, monkeypatch
    ):
        # Gated by the same marker as Flatpak's bind mounts (see the
        # Flatpak class in tps/configuration/features.py), not a marker
        # of its own.
        monkeypatch.setattr(mod, "TPS", tmp_path)
        (self._dconf_dir(tmp_path) / ".Flatpak.enabled").touch()
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_changed("/org/gnome/software/")

        assert dumped == ["Flatpak.conf"]

    def test_does_nothing_when_the_feature_is_disabled(self, tmp_path, monkeypatch):
        # tails-dconf-monitor is unprivileged and cannot tell whether a
        # feature is enabled, so it queues a dump for every change to a
        # monitored path and we are the ones who decide. Dumping here
        # anyway would write the settings the on-deactivated hooks just
        # reset over the ones the user asked us to keep.
        monkeypatch.setattr(mod, "TPS", tmp_path)
        self._dconf_dir(tmp_path)
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: pytest.fail("should not run")
        )

        mod.dump_changed("/org/gnome/shell/favorite-apps")

    def test_does_nothing_when_the_persistent_storage_is_absent(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(mod, "TPS", tmp_path / "absent")
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: pytest.fail("should not run")
        )

        mod.dump_changed("/org/gnome/shell/favorite-apps")

    def test_each_feature_is_gated_by_its_own_marker(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "TPS", tmp_path)
        (self._dconf_dir(tmp_path) / ".Appearance.enabled").touch()
        dumped = []
        monkeypatch.setattr(
            mod, "dump_conf", lambda path, feature, dest: dumped.append(dest.name)
        )

        mod.dump_changed("/org/gnome/shell/favorite-apps")
        mod.dump_changed("/org/gnome/desktop/background/")

        assert dumped == ["Appearance-background.conf"]


# ── list_paths ────────────────────────────────────────────────────────────────


class TestListPaths:
    def test_lists_every_monitored_path_with_its_conf(self):
        listed = {
            line.split("\t")[0]: line.split("\t")[1:]
            for line in mod.list_paths().splitlines()
        }

        assert listed == {path: [conf_for_path(path)] for path in FEATURE_FOR_PATH}

    def test_output_is_parseable_by_the_monitor(self):
        # tails-dconf-monitor reads this with `IFS=$'\t' read -r path
        # conf`, which needs exactly two tab-separated fields per line and
        # would mangle any field containing whitespace or a backslash.
        # Keep the two in sync.
        for line in mod.list_paths().splitlines():
            fields = line.split("\t")
            assert len(fields) == 2, line
            for field in fields:
                assert field
                assert field == field.strip()
                assert not set(field) & set(" \t\\")


# ── write_keyfile / drop_keyfile ──────────────────────────────────────────────


class TestWriteKeyfile:
    def test_writes_the_text_and_leaves_no_leftover_behind(self, tmp_path):
        dest = tmp_path / "FavoriteApps.conf"

        mod.write_keyfile(dest, "[org/gnome/shell]\nfavorite-apps=['a.desktop']\n")

        assert dest.read_text() == "[org/gnome/shell]\nfavorite-apps=['a.desktop']\n"
        assert list(tmp_path.iterdir()) == [dest]

    def test_the_keyfile_is_not_readable_by_anyone_else(self, tmp_path):
        dest = tmp_path / "FavoriteApps.conf"

        mod.write_keyfile(dest, "[org/gnome/shell]\nfavorite-apps=['a.desktop']\n")

        assert (dest.stat().st_mode & 0o777) == 0o600

    def test_an_interrupted_dump_left_a_leftover_that_is_not_readable_either(
        self, tmp_path
    ):
        # A dump that fails after opening its temporary file leaves that
        # file behind holding the user's settings, so it must be no more
        # readable than the conf file it was going to become.
        dest = tmp_path / "FavoriteApps.conf"

        with pytest.raises(TypeError):
            mod.write_keyfile(dest, None)

        leftover = tmp_path / "FavoriteApps.conf.tmp"
        assert (leftover.stat().st_mode & 0o777) == 0o600

    def test_a_failed_write_does_not_truncate_the_previous_settings(self, tmp_path):
        dest = tmp_path / "FavoriteApps.conf"
        dest.write_text("previous\n")

        with pytest.raises(TypeError):
            mod.write_keyfile(dest, None)

        assert dest.read_text() == "previous\n"


class TestDropKeyfile:
    def test_removes_the_conf_file_and_any_interrupted_dump(self, tmp_path):
        dest = tmp_path / "FavoriteApps.conf"
        dest.write_text("settings\n")
        leftover = tmp_path / "FavoriteApps.conf.tmp"
        leftover.write_text("settings\n")

        mod.drop_keyfile(dest)

        assert not dest.exists()
        assert not leftover.exists()

    def test_is_a_noop_when_there_is_nothing_to_drop(self, tmp_path):
        mod.drop_keyfile(tmp_path / "FavoriteApps.conf")


# ── sudoers rules ─────────────────────────────────────────────────────────────


class TestSudoersRules:
    """tails-dconf-monitor runs as amnesia and escalates each dump with
    sudo, which allows one exact command line per monitored path. Adding
    a path to FEATURE_FOR_PATH without adding a rule would leave it
    silently unpersisted, so the two have to be checked against each
    other."""

    @staticmethod
    def _rules():
        toml_path = (
            Path(__file__).parent.parent
            / "config/chroot_local-includes/etc/generate-sudoers.d"
            / "tails-dconf-handler.toml"
        )
        with toml_path.open("rb") as f:
            return tomllib.load(f)["commands"]

    def test_there_is_one_rule_per_monitored_path(self):
        allowed = [command["args"][1] for command in self._rules()]

        assert sorted(allowed) == sorted(FEATURE_FOR_PATH)

    def test_every_rule_is_a_dump_of_one_path_by_amnesia(self):
        for command in self._rules():
            assert command["executable"] == "/usr/local/lib/tails-dconf-handler"
            assert command["allowed_user"] == "amnesia"
            assert command["args"][0] == "--dump-changed"
            assert len(command["args"]) == 2
