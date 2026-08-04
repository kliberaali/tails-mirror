import inspect

from tailslib.features import flatpak_is_enabled
from tps.configuration.conflicting_app import ConflictingApp
from tps.configuration.binding import Binding
from tps.configuration.feature import Feature


class PersistentDirectory(Feature):
    Id = "PersistentDirectory"
    translatable_name = "Persistent Folder"
    Bindings = (Binding("Persistent", "/home/amnesia/Persistent"),)
    enabled_by_default = True


class BrowserBookmarks(Feature):
    Id = "BrowserBookmarks"
    translatable_name = "Tor Browser Bookmarks"
    Bindings = (Binding("bookmarks", "/home/amnesia/.mozilla/firefox/bookmarks"),)
    conflicting_apps = (
        ConflictingApp(
            name="Tor Browser",
            desktop_id="org.boum.tails.TorBrowser.desktop",
            process_names=["firefox.real"],
        ),
    )


class WelcomeScreen(Feature):
    Id = "WelcomeScreen"
    translatable_name = "Welcome Screen"
    Bindings = (Binding("greeter-settings", "/var/lib/gdm3/settings/persistent"),)


class NetworkConnections(Feature):
    Id = "NetworkConnections"
    translatable_name = "Network Connections"
    Bindings = (
        Binding("nm-system-connections", "/etc/NetworkManager/system-connections"),
    )


class TorConfiguration(Feature):
    Id = "TorConfiguration"
    translatable_name = "Tor Bridge"
    Bindings = (Binding("tca", "/var/lib/tca"),)


class AdditionalSoftware(Feature):
    Id = "AdditionalSoftware"
    translatable_name = "Additional Software"
    Bindings = (
        Binding("apt/cache", "/var/cache/apt/archives"),
        Binding("apt/lists", "/var/lib/apt/lists"),
    )
    enabled_by_default = True
    conflicting_apps = (
        ConflictingApp(name="apt", process_names=["apt"]),
        ConflictingApp(name="apt-get", process_names=["apt-get"]),
        ConflictingApp(name="dpkg", process_names=["dpkg"]),
        ConflictingApp(
            name="Synaptic", desktop_id="synaptic.desktop", process_names=["synaptic"]
        ),
    )


class Printers(Feature):
    Id = "Printers"
    translatable_name = "Printers"
    Bindings = (Binding("cups-configuration", "/etc/cups"),)


class Thunderbird(Feature):
    Id = "Thunderbird"
    translatable_name = "Thunderbird Email Client"
    Bindings = (Binding("thunderbird", "/home/amnesia/.thunderbird"),)
    conflicting_apps = (
        ConflictingApp(
            name="Thunderbird",
            desktop_id="thunderbird.desktop",
            process_names=["thunderbird"],
        ),
    )


class GnuPG(Feature):
    Id = "GnuPG"
    translatable_name = "GnuPG"
    Bindings = (Binding("gnupg", "/home/amnesia/.gnupg"),)
    conflicting_apps = (ConflictingApp(name="gpg", process_names=["gpg"]),)


class Electrum(Feature):
    Id = "Electrum"
    translatable_name = "Electrum Bitcoin Wallet"
    Bindings = (Binding("electrum", "/home/amnesia/.electrum"),)
    conflicting_apps = (
        ConflictingApp(
            name="Electrum", desktop_id="electrum.desktop", process_names=["electrum"]
        ),
    )


class Flatpak(Feature):
    Id = "Flatpak"
    translatable_name = "Flatpak"
    is_masked = not flatpak_is_enabled()
    Bindings = (
        Binding("flatpak/dot-local-share", "/home/amnesia/.local/share/flatpak"),
        Binding("flatpak/dot-var-app", "/home/amnesia/.var/app"),
        Binding(
            "flatpak/dot-cache-gnome-software", "/home/amnesia/.cache/gnome-software"
        ),
    )
    # On top of the Bindings above, this feature also persists GNOME
    # Software's dconf settings (see FEATURE_FOR_PATH in
    # tails-dconf-handler), which is also what its on-activated/
    # on-deactivated hooks under persistent-storage/ rely on.
    conf_basenames = ("Flatpak.conf",)


class Pidgin(Feature):
    Id = "Pidgin"
    translatable_name = "Pidgin Internet Messenger"
    Bindings = (Binding("pidgin", "/home/amnesia/.purple"),)
    conflicting_apps = (
        ConflictingApp(
            name="Pidgin", desktop_id="pidgin.desktop", process_names=["pidgin"]
        ),
    )


class SSHClient(Feature):
    Id = "SSHClient"
    translatable_name = "SSH Client"
    Bindings = (Binding("openssh-client", "/home/amnesia/.ssh"),)
    conflicting_apps = (ConflictingApp(name="SSH", process_names=["ssh"]),)


class Dotfiles(Feature):
    Id = "Dotfiles"
    translatable_name = "Dotfiles"
    Bindings = (Binding("dotfiles", "/home/amnesia", uses_symlinks=True),)


# Features below persist nothing but dconf settings, dumped/loaded through
# tails-dconf-handler (see FEATURE_FOR_PATH and conf_for_path() there): they
# have no Bindings, so persistence.conf plays no part in their enabled
# state, which Feature instead tracks via a marker file under $TPS/dconf/
# (see conf_basenames on the base Feature class).


class FavoriteApps(Feature):
    Id = "FavoriteApps"
    translatable_name = "Favorite Applications"
    Bindings = ()
    conf_basenames = ("FavoriteApps.conf",)


class Appearance(Feature):
    Id = "Appearance"
    translatable_name = "Appearance"
    Bindings = ()
    # tails-dconf-handler dumps the background and interface directories
    # to their own conf file each (see FEATURE_FOR_PATH and
    # conf_for_path() there).
    conf_basenames = (
        "Appearance-background.conf",
        "Appearance-interface.conf",
    )


class MouseAndTouchpad(Feature):
    Id = "MouseAndTouchpad"
    translatable_name = "Mouse & Touchpad"
    Bindings = ()
    # tails-dconf-handler dumps the mouse and touchpad dconf directories
    # to separate conf files.
    conf_basenames = (
        "MouseAndTouchpad-mouse.conf",
        "MouseAndTouchpad-touchpad.conf",
    )


class KeyboardShortcuts(Feature):
    Id = "KeyboardShortcuts"
    translatable_name = "Keyboard Shortcuts"
    Bindings = ()
    # tails-dconf-handler dumps the window manager, shell, and media-keys
    # keybindings to their own conf file each (see FEATURE_FOR_PATH and
    # conf_for_path() there); custom-keybindings gets its own on top of
    # that, since it alone goes through tails-dconf-update-defaults.
    conf_basenames = (
        "KeyboardShortcuts-wm.conf",
        "KeyboardShortcuts-shell.conf",
        "KeyboardShortcuts-media-keys.conf",
        "KeyboardShortcuts-custom-keybindings.conf",
    )


class ScreenLock(Feature):
    Id = "ScreenLock"
    translatable_name = "Screen Lock"
    Bindings = ()
    # tails-dconf-handler dumps each of these unrelated paths to its own
    # conf file (see FEATURE_FOR_PATH and conf_for_path() there).
    conf_basenames = (
        "ScreenLock-idle-delay.conf",
        "ScreenLock-screensaver.conf",
        "ScreenLock-notifications.conf",
        "ScreenLock-privacy.conf",
    )


# A class that only exists to be subclassed, and which therefore is not a
# feature itself.
ABSTRACT_CLASSES = (Feature,)


def get_classes():
    return [
        g
        for g in globals().values()
        if inspect.isclass(g) and issubclass(g, Feature) and g not in ABSTRACT_CLASSES
    ]
