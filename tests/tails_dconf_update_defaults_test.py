"""
Unit tests for tails-dconf-update-defaults.

Run with:
  pytest tests/

Prerequisites:
  apt install python3-pytest python3-gi
"""

import importlib.machinery
import importlib.util
from pathlib import Path

import pytest

# ── Load the script as a module (it has no .py extension) ────────────────────

_SCRIPT = (
    Path(__file__).parent.parent
    / "config/chroot_local-includes/usr/local/lib/tails-dconf-update-defaults"
)


def _load_module():
    loader = importlib.machinery.SourceFileLoader(
        "tails_dconf_update_defaults", str(_SCRIPT)
    )
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


mod = _load_module()

parse_strlist = mod.parse_strlist
format_strlist = mod.format_strlist
merge_list = mod.merge_list
assign_paths = mod.assign_paths
read_items_from_file = mod.read_items_from_file
read_entries_from_file = mod.read_entries_from_file
write_items = mod.write_items
main = mod.main


# ── parse_strlist ─────────────────────────────────────────────────────────────


class TestParseStrlist:
    def test_empty_string(self):
        assert parse_strlist("") == []

    def test_empty_array(self):
        assert parse_strlist("[]") == []

    def test_at_as_empty(self):
        assert parse_strlist("@as []") == []

    def test_single_item(self):
        assert parse_strlist("['org.gnome.Nautilus.desktop']") == [
            "org.gnome.Nautilus.desktop"
        ]

    def test_multiple_items(self):
        assert parse_strlist("['a.desktop', 'b.desktop', 'c.desktop']") == [
            "a.desktop",
            "b.desktop",
            "c.desktop",
        ]

    def test_whitespace_stripped(self):
        assert parse_strlist("  ['a', 'b']  ") == ["a", "b"]

    def test_roundtrip(self):
        items = ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"]
        assert parse_strlist(format_strlist(items)) == items

    def test_empty_roundtrip(self):
        assert parse_strlist(format_strlist([])) == []


# ── merge_list ────────────────────────────────────────────────────────────────


class TestMergeList:
    def test_no_changes_preserves_user_list(self):
        defaults = ["a", "b", "c"]
        assert merge_list(defaults, defaults, ["a", "b", "c"]) == ["a", "b", "c"]

    def test_tails_adds_item_appended_after_user_items(self):
        assert merge_list(
            old_defaults=["a", "b"],
            new_defaults=["a", "b", "c"],
            user_items=["a", "b"],
        ) == ["a", "b", "c"]

    def test_tails_removes_item_dropped_even_if_user_kept_it(self):
        assert merge_list(
            old_defaults=["a", "b", "c"],
            new_defaults=["a", "c"],
            user_items=["a", "b", "c"],
        ) == ["a", "c"]

    def test_user_addition_preserved(self):
        assert merge_list(
            old_defaults=["a", "b"],
            new_defaults=["a", "b"],
            user_items=["a", "b", "user-app"],
        ) == ["a", "b", "user-app"]

    def test_user_deletion_of_tails_item_that_remains_stays_removed(self):
        # User removed "b" from their list; Tails still ships it.
        assert merge_list(
            old_defaults=["a", "b", "c"],
            new_defaults=["a", "b", "c"],
            user_items=["a", "c"],
        ) == ["a", "c"]

    def test_user_ordering_preserved_new_tails_items_appended_last(self):
        result = merge_list(
            old_defaults=["a", "b"],
            new_defaults=["a", "b", "c", "d"],
            user_items=["b", "a", "user-app"],
        )
        assert result == ["b", "a", "user-app", "c", "d"]

    def test_combined_tails_adds_removes_and_user_adds(self):
        # Tails removed "b", added "d"; user added "user-app", kept "b"
        result = merge_list(
            old_defaults=["a", "b", "c"],
            new_defaults=["a", "c", "d"],
            user_items=["a", "b", "c", "user-app"],
        )
        # "b" removed by Tails → dropped
        # "user-app" is user's own → preserved
        # "d" newly added by Tails → appended
        assert result == ["a", "c", "user-app", "d"]

    def test_all_empty(self):
        assert merge_list([], [], []) == []

    def test_frozenset_items_tails_removes_one(self):
        # Smoke test that sub-directory entries (frozensets) go through the
        # same algorithm correctly.
        fs_a = frozenset([("name", "Terminal"), ("binding", "<Ctrl>t")])
        fs_b = frozenset([("name", "Calculator"), ("binding", "<Ctrl>c")])
        result = merge_list(
            old_defaults=[fs_a, fs_b],
            new_defaults=[fs_a],
            user_items=[fs_a, fs_b],
        )
        assert result == [fs_a]


# ── read_items_from_file / write_items roundtrip ──────────────────────────────

_FA_KEY = "favorite-apps"
_FA_LOAD = "/org/gnome/shell/"
_KB_KEY = "custom-keybindings"
_KB_LOAD = "/org/gnome/settings-daemon/plugins/media-keys/"


def _kb_path(slot):
    """The dconf path a custom shortcut is stored at, e.g. ".../custom0/"."""
    return f"{_KB_LOAD}{_KB_KEY}/{slot}/"


# ── assign_paths ──────────────────────────────────────────────────────────────


class TestAssignPaths:
    A = frozenset([("name", "a")])
    B = frozenset([("name", "b")])

    def test_known_paths_are_kept(self):
        paths = {self.A: _kb_path("custom0"), self.B: _kb_path("custom1")}
        assert assign_paths([self.A, self.B], paths, _KB_KEY, _KB_LOAD) == [
            _kb_path("custom0"),
            _kb_path("custom1"),
        ]

    def test_unknown_item_gets_a_fresh_slot(self):
        paths = {self.A: _kb_path("custom0")}
        assert assign_paths([self.A, self.B], paths, _KB_KEY, _KB_LOAD) == [
            _kb_path("custom0"),
            _kb_path("0"),
        ]

    def test_second_item_claiming_a_taken_path_gets_a_fresh_slot(self):
        # Happens when the user edits a shortcut that Tails ships: their
        # version and the Tails one both point at the same slot.
        paths = {self.A: _kb_path("custom0"), self.B: _kb_path("custom0")}
        assert assign_paths([self.A, self.B], paths, _KB_KEY, _KB_LOAD) == [
            _kb_path("custom0"),
            _kb_path("0"),
        ]

    def test_fresh_slot_skips_one_that_is_already_used(self):
        paths = {self.A: _kb_path("0")}
        assert assign_paths([self.A, self.B], paths, _KB_KEY, _KB_LOAD) == [
            _kb_path("0"),
            _kb_path("1"),
        ]

    def test_without_any_known_path_slots_are_numbered_from_zero(self):
        items = [frozenset([("name", n)]) for n in ("a", "b", "c")]
        assert assign_paths(items, {}, _KB_KEY, _KB_LOAD) == [
            _kb_path("0"),
            _kb_path("1"),
            _kb_path("2"),
        ]


class TestReadWriteRoundtrip:
    def test_plain_string_list(self, tmp_path):
        conf = tmp_path / "FavoriteApps.conf"
        items = ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"]
        write_items(conf, _FA_KEY, _FA_LOAD, items)
        assert read_items_from_file(conf, _FA_KEY, _FA_LOAD) == items

    def test_empty_list(self, tmp_path):
        conf = tmp_path / "FavoriteApps.conf"
        write_items(conf, _FA_KEY, _FA_LOAD, [])
        assert read_items_from_file(conf, _FA_KEY, _FA_LOAD) == []

    def test_subdir_items(self, tmp_path):
        conf = tmp_path / "KeyboardShortcuts-custom-keybindings.conf"
        items = [
            frozenset(
                [("name", "Terminal"), ("command", "xterm"), ("binding", "<Ctrl>F1")]
            ),
            frozenset(
                [
                    ("name", "Calculator"),
                    ("command", "gnome-calculator"),
                    ("binding", "<Ctrl>F2"),
                ]
            ),
        ]
        write_items(conf, _KB_KEY, _KB_LOAD, items)
        result = read_items_from_file(conf, _KB_KEY, _KB_LOAD)
        assert set(result) == set(items)

    def test_subdir_items_keep_the_paths_they_were_read_from(self, tmp_path):
        conf = tmp_path / "KeyboardShortcuts-custom-keybindings.conf"
        a = frozenset([("name", "Lock"), ("binding", "<Super>l")])
        b = frozenset([("name", "Mine"), ("binding", "<Super>m")])
        paths = {a: _kb_path("custom0"), b: _kb_path("custom7")}
        write_items(conf, _KB_KEY, _KB_LOAD, [a, b], paths)
        assert read_entries_from_file(conf, _KB_KEY, _KB_LOAD) == [
            (_kb_path("custom0"), a),
            (_kb_path("custom7"), b),
        ]

    def test_write_uses_no_spaces_around_equals(self, tmp_path):
        conf = tmp_path / "test.conf"
        write_items(conf, _FA_KEY, _FA_LOAD, ["app-a.desktop"])
        assert " = " not in conf.read_text()


# ── main (integration) ────────────────────────────────────────────────────────

_TAILS_KEY = "/org/gnome/shell/favorite-apps"

_TAILS_DEFAULTS_NAUTILUS_TERMINAL = """\
[org/gnome/shell]
favorite-apps=['org.gnome.Nautilus.desktop', 'org.gnome.Terminal.desktop']
"""

_TAILS_DEFAULTS_NAUTILUS_ONLY = """\
[org/gnome/shell]
favorite-apps=['org.gnome.Nautilus.desktop']
"""


@pytest.fixture()
def tails_defaults(tmp_path, monkeypatch):
    """Return a helper that writes a fake Tails defaults file and patches the module."""
    td = tmp_path / "00_Tails_defaults"

    def _write(content):
        td.write_text(content)
        monkeypatch.setattr(mod, "TAILS_DEFAULTS", td)

    return _write


class TestMain:
    def test_no_conf_file_is_noop(self, tmp_path, tails_defaults):
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_TERMINAL)
        conf = tmp_path / "FavoriteApps.conf"
        main(conf, _TAILS_KEY)
        assert not conf.exists()
        assert not conf.with_suffix(".defaults").exists()

    def test_first_run_writes_defaults_and_leaves_conf_unchanged(
        self, tmp_path, tails_defaults
    ):
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_TERMINAL)
        conf = tmp_path / "FavoriteApps.conf"
        original = "[org/gnome/shell]\nfavorite-apps=['org.gnome.Nautilus.desktop']\n"
        conf.write_text(original)

        main(conf, _TAILS_KEY)

        assert conf.read_text() == original
        defaults = conf.with_suffix(".defaults")
        assert defaults.exists()
        stored = read_items_from_file(defaults, _FA_KEY, _FA_LOAD)
        assert stored == ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"]

    def test_no_change_in_tails_defaults_leaves_conf_unchanged(
        self, tmp_path, tails_defaults
    ):
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_TERMINAL)
        conf = tmp_path / "FavoriteApps.conf"
        write_items(conf, _FA_KEY, _FA_LOAD, ["org.gnome.Nautilus.desktop"])
        defaults = conf.with_suffix(".defaults")
        # Pre-populate .defaults with the same items as the current Tails defaults
        write_items(
            defaults,
            _FA_KEY,
            _FA_LOAD,
            ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"],
        )

        content_before = conf.read_text()
        main(conf, _TAILS_KEY)
        assert conf.read_text() == content_before

    def test_tails_adds_item_appended_to_user_conf(self, tmp_path, tails_defaults):
        # Terminal was just added to Tails defaults; user only had Nautilus
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_TERMINAL)
        conf = tmp_path / "FavoriteApps.conf"
        write_items(conf, _FA_KEY, _FA_LOAD, ["org.gnome.Nautilus.desktop"])
        defaults = conf.with_suffix(".defaults")
        write_items(defaults, _FA_KEY, _FA_LOAD, ["org.gnome.Nautilus.desktop"])

        main(conf, _TAILS_KEY)

        result = read_items_from_file(conf, _FA_KEY, _FA_LOAD)
        assert result == ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"]

    def test_tails_removes_item_dropped_from_user_conf(self, tmp_path, tails_defaults):
        # Terminal was removed from Tails defaults
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_ONLY)
        conf = tmp_path / "FavoriteApps.conf"
        write_items(
            conf,
            _FA_KEY,
            _FA_LOAD,
            ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"],
        )
        defaults = conf.with_suffix(".defaults")
        write_items(
            defaults,
            _FA_KEY,
            _FA_LOAD,
            ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"],
        )

        main(conf, _TAILS_KEY)

        result = read_items_from_file(conf, _FA_KEY, _FA_LOAD)
        assert result == ["org.gnome.Nautilus.desktop"]

    def test_user_additions_preserved_during_merge(self, tmp_path, tails_defaults):
        # Tails adds Terminal; user also has their own app
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_TERMINAL)
        conf = tmp_path / "FavoriteApps.conf"
        write_items(
            conf,
            _FA_KEY,
            _FA_LOAD,
            ["org.gnome.Nautilus.desktop", "org.gnome.MyApp.desktop"],
        )
        defaults = conf.with_suffix(".defaults")
        write_items(defaults, _FA_KEY, _FA_LOAD, ["org.gnome.Nautilus.desktop"])

        main(conf, _TAILS_KEY)

        result = read_items_from_file(conf, _FA_KEY, _FA_LOAD)
        assert "org.gnome.MyApp.desktop" in result
        assert "org.gnome.Terminal.desktop" in result
        # User's app comes before the newly-added Tails item
        assert result.index("org.gnome.MyApp.desktop") < result.index(
            "org.gnome.Terminal.desktop"
        )

    def test_defaults_file_updated_after_merge(self, tmp_path, tails_defaults):
        tails_defaults(_TAILS_DEFAULTS_NAUTILUS_TERMINAL)
        conf = tmp_path / "FavoriteApps.conf"
        write_items(conf, _FA_KEY, _FA_LOAD, ["org.gnome.Nautilus.desktop"])
        defaults = conf.with_suffix(".defaults")
        write_items(defaults, _FA_KEY, _FA_LOAD, ["org.gnome.Nautilus.desktop"])

        main(conf, _TAILS_KEY)

        stored = read_items_from_file(defaults, _FA_KEY, _FA_LOAD)
        assert stored == ["org.gnome.Nautilus.desktop", "org.gnome.Terminal.desktop"]


# ── main: slot stability for sub-directory items ──────────────────────────────

_KB_DCONF_KEY = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings"
_KB_SECTION = "org/gnome/settings-daemon/plugins/media-keys"


def _kb_file(shortcuts):
    """Build a keyfile holding the given {slot: command} custom shortcuts."""
    listed = ", ".join(f"'{_kb_path(slot)}'" for slot in shortcuts)
    out = f"[{_KB_SECTION}]\ncustom-keybindings=[{listed}]\n"
    for slot, command in shortcuts.items():
        out += (
            f"\n[{_KB_SECTION}/{_KB_KEY}/{slot}]\n"
            f"binding='<Super>{command[0]}'\n"
            f"command='{command}'\n"
            f"name='{command}'\n"
        )
    return out


def _commands_by_slot(conf):
    # Values are stored as dconf formats them, i.e. "'lock'" -- strip the
    # quotes, the point of these tests is which slot holds what.
    return {
        path: dict(item)["command"].strip("'")
        for path, item in read_entries_from_file(conf, _KB_KEY, _KB_LOAD)
    }


class TestMainKeepsSlots:
    def test_existing_shortcuts_are_not_renumbered(self, tmp_path, tails_defaults):
        # Tails ships a third default shortcut since the last boot.
        tails_defaults(
            _kb_file({"custom0": "lock", "custom1": "term", "custom2": "new"})
        )
        conf = tmp_path / "KeyboardShortcuts-custom-keybindings.conf"
        conf.write_text(_kb_file({"custom0": "lock", "custom1": "term"}))
        conf.with_suffix(".defaults").write_text(
            _kb_file({"custom0": "lock", "custom1": "term"})
        )

        main(conf, _KB_DCONF_KEY)

        assert _commands_by_slot(conf) == {
            _kb_path("custom0"): "lock",
            _kb_path("custom1"): "term",
            _kb_path("custom2"): "new",
        }

    def test_user_keeps_their_slot_when_a_new_default_wants_it(
        self, tmp_path, tails_defaults
    ):
        # Tails adds a default at custom2, where the user already put a
        # shortcut of their own. Neither may be dropped.
        tails_defaults(_kb_file({"custom0": "lock", "custom2": "new"}))
        conf = tmp_path / "KeyboardShortcuts-custom-keybindings.conf"
        conf.write_text(_kb_file({"custom0": "lock", "custom2": "mine"}))
        conf.with_suffix(".defaults").write_text(_kb_file({"custom0": "lock"}))

        main(conf, _KB_DCONF_KEY)

        by_slot = _commands_by_slot(conf)
        assert by_slot[_kb_path("custom2")] == "mine"
        assert sorted(by_slot.values()) == ["lock", "mine", "new"]
