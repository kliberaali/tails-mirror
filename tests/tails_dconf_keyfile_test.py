"""
Unit tests for tails-dconf-keyfile.

Run with:
  pytest tests/

Prerequisites:
  apt install python3-pytest
"""

import configparser
import importlib.machinery
import importlib.util
from pathlib import Path

import pytest

# ── Load the script as a module (it has no .py extension) ────────────────────

_SCRIPT = (
    Path(__file__).parent.parent
    / "config/chroot_local-includes/usr/local/lib/tails-dconf-keyfile"
)


def _load_module():
    loader = importlib.machinery.SourceFileLoader("tails_dconf_keyfile", str(_SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


mod = _load_module()

section_name = mod.section_name
key_stanza = mod.key_stanza
rewrite_dump = mod.rewrite_dump
build_keyfile = mod.build_keyfile
parse_args = mod.parse_args


def parse_keyfile(text):
    """Parse generated output the way dconf load would see it."""
    cp = configparser.RawConfigParser()
    cp.optionxform = str  # preserve key case
    cp.read_string(text)
    return cp


# ── section_name ──────────────────────────────────────────────────────────────


class TestSectionName:
    def test_directory_path(self):
        assert section_name("/org/gnome/desktop/background/") == (
            "org/gnome/desktop/background"
        )

    def test_key_path(self):
        assert section_name("/org/gnome/shell") == "org/gnome/shell"

    def test_root(self):
        assert section_name("/") == ""


# ── key_stanza ────────────────────────────────────────────────────────────────


class TestKeyStanza:
    def test_favorite_apps(self):
        assert (
            key_stanza("/org/gnome/shell/favorite-apps", "['a.desktop', 'b.desktop']")
            == "[org/gnome/shell]\nfavorite-apps=['a.desktop', 'b.desktop']\n"
        )

    def test_deeply_nested_key(self):
        assert key_stanza(
            "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings",
            "['/foo/custom0/']",
        ) == (
            "[org/gnome/settings-daemon/plugins/media-keys]\n"
            "custom-keybindings=['/foo/custom0/']\n"
        )

    def test_value_is_passed_through_verbatim(self):
        # GVariant text is what dconf load expects; we must not requote it.
        value = "'file:///usr/share/backgrounds/it\\'s.png'"
        assert value in key_stanza("/org/gnome/desktop/background/picture-uri", value)

    def test_empty_value_is_refused(self):
        # "key=" is not a keyfile dconf load accepts; the caller is meant to
        # remove the conf file instead.
        with pytest.raises(ValueError, match="refusing to write an empty value"):
            key_stanza("/org/gnome/shell/favorite-apps", "")

    def test_none_value_is_refused(self):
        with pytest.raises(ValueError, match="refusing to write an empty value"):
            key_stanza("/org/gnome/shell/favorite-apps", None)

    def test_output_is_a_valid_keyfile(self):
        cp = parse_keyfile(
            key_stanza("/org/gnome/shell/favorite-apps", "['a.desktop']")
        )
        assert cp.get("org/gnome/shell", "favorite-apps") == "['a.desktop']"


# ── rewrite_dump ──────────────────────────────────────────────────────────────

_BACKGROUND = "/org/gnome/desktop/background/"

_BACKGROUND_DUMP = """\
[/]
picture-uri='file:///usr/share/backgrounds/tails.png'
picture-options='zoom'
"""

_KB_DIR = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"

_KB_DUMP = """\
[custom0]
binding='<Primary>t'
command='gnome-terminal'
name='Terminal'

[custom1]
binding='<Primary>c'
command='gnome-calculator'
name='Calculator'
"""


class TestRewriteDump:
    def test_root_header_becomes_the_dumped_directory(self):
        assert (
            rewrite_dump(_BACKGROUND_DUMP, _BACKGROUND)
            == """\
[org/gnome/desktop/background]
picture-uri='file:///usr/share/backgrounds/tails.png'
picture-options='zoom'
"""
        )

    def test_subdirectory_headers_are_prefixed(self):
        result = rewrite_dump(_KB_DUMP, _KB_DIR)
        assert (
            "[org/gnome/settings-daemon/plugins/media-keys/"
            "custom-keybindings/custom0]" in result
        )
        assert (
            "[org/gnome/settings-daemon/plugins/media-keys/"
            "custom-keybindings/custom1]" in result
        )

    def test_root_header_is_not_doubled(self):
        # The header for the dumped directory itself must not end up
        # prefixed twice, i.e. never "[background/background]".
        result = rewrite_dump(_BACKGROUND_DUMP, _BACKGROUND)
        assert "[org/gnome/desktop/background]" in result
        assert "background/background" not in result

    def test_root_header_mixed_with_subdirectories(self):
        dump = "[/]\nspeed=0.5\n\n[sub]\nfoo='bar'\n"
        assert (
            rewrite_dump(dump, "/org/gnome/desktop/peripherals/mouse/")
            == """\
[org/gnome/desktop/peripherals/mouse]
speed=0.5

[org/gnome/desktop/peripherals/mouse/sub]
foo='bar'
"""
        )

    def test_root_header_in_a_subdirectory_dump_yields_no_double_slash(self):
        # A dump that has both keys of its own and sub-directories: the "[/]"
        # header must give the directory itself, not "custom-keybindings//".
        dump = "[/]\nfoo='bar'\n\n[custom0]\nname='Terminal'\n"
        result = rewrite_dump(dump, _KB_DIR)
        assert "//" not in result
        assert (
            "[org/gnome/settings-daemon/plugins/media-keys/custom-keybindings]"
            in result
        )

    def test_nested_subdirectory_headers(self):
        dump = "[a/b]\nfoo='bar'\n"
        assert rewrite_dump(dump, "/org/example/") == "[org/example/a/b]\nfoo='bar'\n"

    def test_blank_lines_are_preserved(self):
        assert rewrite_dump(_KB_DUMP, _KB_DIR).count("\n\n") == 1

    def test_value_lines_are_untouched(self):
        dump = "[/]\nbinding='<Primary>bracketleft'\nname='[weird]'\n"
        result = rewrite_dump(dump, _BACKGROUND)
        assert "binding='<Primary>bracketleft'" in result
        assert "name='[weird]'" in result

    def test_empty_dump(self):
        assert rewrite_dump("", _BACKGROUND) == ""

    def test_dump_without_trailing_newline(self):
        assert rewrite_dump("[/]\nspeed=0.5", _BACKGROUND) == (
            "[org/gnome/desktop/background]\nspeed=0.5\n"
        )

    def test_output_is_a_valid_keyfile(self):
        cp = parse_keyfile(rewrite_dump(_KB_DUMP, _KB_DIR))
        section = (
            "org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0"
        )
        assert cp.get(section, "name") == "'Terminal'"


# ── build_keyfile ─────────────────────────────────────────────────────────────

_KB_LIST = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings"
_KB_LIST_VALUE = (
    "['/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/']"
)


class TestBuildKeyfile:
    def test_key_only(self):
        assert (
            build_keyfile(
                key_path="/org/gnome/shell/favorite-apps", value="['a.desktop']"
            )
            == "[org/gnome/shell]\nfavorite-apps=['a.desktop']\n"
        )

    def test_prefix_only(self):
        assert build_keyfile(prefix=_BACKGROUND, dump=_BACKGROUND_DUMP) == (
            "[org/gnome/desktop/background]\n"
            "picture-uri='file:///usr/share/backgrounds/tails.png'\n"
            "picture-options='zoom'\n"
        )

    def test_key_and_prefix_are_separated_by_a_blank_line(self):
        result = build_keyfile(
            key_path=_KB_LIST,
            value=_KB_LIST_VALUE,
            prefix=_KB_DIR,
            dump=_KB_DUMP,
        )
        head, _, tail = result.partition("\n\n")
        assert head == (
            "[org/gnome/settings-daemon/plugins/media-keys]\n"
            f"custom-keybindings={_KB_LIST_VALUE}"
        )
        assert tail.startswith(
            "[org/gnome/settings-daemon/plugins/media-keys/"
            "custom-keybindings/custom0]"
        )

    def test_custom_keybindings_output_is_a_valid_keyfile(self):
        cp = parse_keyfile(
            build_keyfile(
                key_path=_KB_LIST,
                value=_KB_LIST_VALUE,
                prefix=_KB_DIR,
                dump=_KB_DUMP,
            )
        )
        assert (
            cp.get("org/gnome/settings-daemon/plugins/media-keys", "custom-keybindings")
            == _KB_LIST_VALUE
        )
        assert (
            cp.get(
                "org/gnome/settings-daemon/plugins/media-keys/"
                "custom-keybindings/custom1",
                "command",
            )
            == "'gnome-calculator'"
        )

    def test_key_with_empty_dump_still_emits_the_stanza(self):
        # The list key is set but no shortcut is defined below it yet.
        assert build_keyfile(
            key_path=_KB_LIST, value="@as []", prefix=_KB_DIR, dump=""
        ) == (
            "[org/gnome/settings-daemon/plugins/media-keys]\n"
            "custom-keybindings=@as []\n"
        )

    def test_no_trailing_blank_line(self):
        result = build_keyfile(prefix=_BACKGROUND, dump=_BACKGROUND_DUMP)
        assert not result.endswith("\n\n")


# ── argument validation ───────────────────────────────────────────────────────


class TestParseArgs:
    def test_key_and_value(self):
        args = parse_args(["--key", "/org/gnome/shell/favorite-apps", "--value", "[]"])
        assert args.key == "/org/gnome/shell/favorite-apps"
        assert args.value == "[]"
        assert args.prefix is None

    def test_prefix(self):
        assert parse_args(["--prefix", _BACKGROUND]).prefix == _BACKGROUND

    def test_key_without_value_is_refused(self):
        with pytest.raises(SystemExit):
            parse_args(["--key", "/org/gnome/shell/favorite-apps"])

    def test_value_without_key_is_refused(self):
        with pytest.raises(SystemExit):
            parse_args(["--value", "[]"])

    def test_no_arguments_are_refused(self):
        with pytest.raises(SystemExit):
            parse_args([])

    def test_relative_key_is_refused(self):
        with pytest.raises(SystemExit):
            parse_args(["--key", "org/gnome/shell/favorite-apps", "--value", "[]"])

    def test_prefix_without_trailing_slash_is_refused(self):
        # Without the slash the section names would come out wrong.
        with pytest.raises(SystemExit):
            parse_args(["--prefix", "/org/gnome/desktop/background"])
