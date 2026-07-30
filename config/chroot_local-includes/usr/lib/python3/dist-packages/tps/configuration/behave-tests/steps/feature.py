# behave requires every step function to be called step_impl (F811), and
# these tests deliberately assert on feature internals (SLF001).
# ruff: noqa: F811, SLF001
from behave import given, when, then
from pathlib import Path
from unittest.mock import Mock

from tps.configuration.binding import Binding, IsActiveException, IsInactiveException
from tps.configuration.feature import Feature
from tps.dbus.errors import FailedPreconditionError
from tps.service import ConfigFile, Service, State


class MockBinding(Mock):
    def __init__(
        self, src: str | Path | None = None, dest: str | Path | None = None, **kwargs
    ):
        super().__init__(**kwargs)
        self.src = src
        self.dest = dest
        self._is_active = False

    def __str__(self):
        return f"{self.src}\tsource={self.dest}"

    def activate(self):
        self._is_active = True

    def deactivate(self):
        self._is_active = False

    def is_active(self):
        return self._is_active

    def check_is_active(self):
        if not self._is_active:
            raise IsInactiveException()

    def check_is_inactive(self):
        if self._is_active:
            raise IsActiveException()


# A definition of the context we pass between step implementations.
# This is not actually the class that behave passes to the step_impl
# functions, but pretending that it is provides code completion.
class TestContext:
    tps_feature: Feature
    dconf_conf_path: Path
    dconf_conf_paths: list[Path]
    dconf_tmp_path: Path
    marker_existed_during_hooks: bool | None
    # These are set in environment.py *before* functions
    tmpdir: Path
    mount_point: str
    service: Service


@given("an unlocked Persistent Storage with an empty config file")
def step_impl(context: TestContext):
    context.service.config_file = ConfigFile(context.mount_point)
    context.service.config_file.save([])
    context.service.state = State.UNLOCKED
    context.service.connection = Mock()


@given("a feature with bind mounts")
def step_impl(context: TestContext):
    bind_mount_1 = MockBinding(spec=Binding, src="/src1", dest="dest1")  # type: Binding
    bind_mount_2 = MockBinding(spec=Binding, src="/src2", dest="dest2")  # type: Binding

    class FeatureWithBindMount(Feature):
        Id = "FeatureWithBindMount"
        translatable_name = "FeatureWithBindMount"
        Bindings = [bind_mount_1, bind_mount_2]  # noqa: RUF012

    context.tps_feature = FeatureWithBindMount(context.service)


@given("a feature with a bind mount")
def step_impl(context: TestContext):
    # We need an actual binding here instead of a mock binding because this
    # step is used in the "Deleting a feature" scenario which tests
    # Feature.Delete which checks binding.HasData after deleting the
    # source directory, so binding.HasData needs to be implemented.
    bind_mount = Binding(
        "src", Path(context.tmpdir, "dest"), tps_mount_point=context.mount_point
    )

    class FeatureWithBindMount(Feature):
        Id = "FeatureWithBindMount"
        translatable_name = "FeatureWithBindMount"
        Bindings = [bind_mount]  # noqa: RUF012

    context.tps_feature = FeatureWithBindMount(context.service)
    context.binding = bind_mount


@given("the feature is active")
def step_impl(context: TestContext):
    context.tps_feature._is_active = True


@given("the feature is not active")
def step_impl(context: TestContext):
    context.tps_feature._is_active = False


@given("the feature is enabled in the config file")
def step_impl(context: TestContext):
    context.service.config_file.save([context.tps_feature])


@given("the feature is not enabled in the config file")
def step_impl(context: TestContext):
    context.service.config_file.save([])


@given("the bind mounts are active")
def step_impl(context: TestContext):
    for binding in context.tps_feature.Bindings:
        binding.activate()


@given("the bind mounts are not active")
def step_impl(context: TestContext):
    for binding in context.tps_feature.Bindings:
        binding.deactivate()


@when("the feature is activated")
def step_impl(context: TestContext):
    context.tps_feature.Activate()


@when("the feature is deactivated")
def step_impl(context: TestContext):
    context.tps_feature.Deactivate()


@when("the feature is deleted")
def step_impl(context: TestContext):
    context.tps_feature.Delete()


@then("the feature is active")
def step_impl(context: TestContext):
    assert context.tps_feature.IsActive


@then("the feature is not active")
def step_impl(context: TestContext):
    assert not context.tps_feature.IsActive


@then("the bind mounts are active")
def step_impl(context: TestContext):
    for bind_mount in context.tps_feature.Bindings:
        assert bind_mount.is_active()


@then("the bind mounts are not active")
def step_impl(context: TestContext):
    for bind_mount in context.tps_feature.Bindings:
        assert not bind_mount.is_active()


@given("a dconf feature")
def step_impl(context: TestContext):
    class TestDconfFeature(Feature):
        Id = "TestDconf"
        translatable_name = "Test Dconf Feature"
        Bindings = ()
        conf_basenames = ("TestDconf.conf",)

    context.tps_feature = TestDconfFeature(
        context.service, tps_mount_point=context.mount_point
    )
    context.dconf_conf_paths = context.tps_feature._dconf_conf_paths()
    context.dconf_conf_path = context.dconf_conf_paths[0]


@given("a dconf feature with several conf files")
def step_impl(context: TestContext):
    class TestMultiConfDconfFeature(Feature):
        Id = "TestMultiConfDconf"
        translatable_name = "Test Multi-Conf Dconf Feature"
        Bindings = ()
        conf_basenames = ("TestMultiConfDconf-a.conf", "TestMultiConfDconf-b.conf")

    context.tps_feature = TestMultiConfDconfFeature(
        context.service, tps_mount_point=context.mount_point
    )
    context.dconf_conf_paths = context.tps_feature._dconf_conf_paths()
    context.dconf_conf_path = context.dconf_conf_paths[0]


@given("the second dconf conf file exists and is non-empty")
def step_impl(context: TestContext):
    path = context.dconf_conf_paths[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[org/gnome/desktop/peripherals/touchpad]\nspeed=0.5\n")


@then("no dconf conf file exists")
def step_impl(context: TestContext):
    for path in context.dconf_conf_paths:
        assert not path.exists(), f"{path} still exists"


@given("the dconf conf file exists and is non-empty")
def step_impl(context: TestContext):
    context.dconf_conf_path.parent.mkdir(parents=True, exist_ok=True)
    context.dconf_conf_path.write_text(
        "[org/gnome/shell]\nfavorite-apps=['org.gnome.Nautilus.desktop']\n"
    )


@given("an interrupted dump left a temporary file behind")
def step_impl(context: TestContext):
    # tails-dconf-handler dumps to "<conf>.tmp" and renames; a file left
    # behind by an interrupted dump holds the user's settings just like
    # the conf file does.
    path = context.dconf_conf_path
    path.parent.mkdir(parents=True, exist_ok=True)
    context.dconf_tmp_path = path.with_name(path.name + ".tmp")
    context.dconf_tmp_path.write_text(
        "[org/gnome/shell]\nfavorite-apps=['org.gnome.Nautilus.desktop']\n"
    )


@then("no leftover of an interrupted dump exists")
def step_impl(context: TestContext):
    assert not context.dconf_tmp_path.exists(), (
        f"{context.dconf_tmp_path} still exists, so 'Delete Data' left the "
        f"user's settings on the Persistent Storage"
    )


@given("the dconf conf file exists but is empty")
def step_impl(context: TestContext):
    context.dconf_conf_path.parent.mkdir(parents=True, exist_ok=True)
    context.dconf_conf_path.touch()


@given("the dconf feature is enabled")
def step_impl(context: TestContext):
    marker = context.tps_feature._dconf_enabled_marker()
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    context.tps_feature.refresh_state(["IsEnabled"])


@given("the dconf feature is disabled")
def step_impl(context: TestContext):
    context.tps_feature._dconf_enabled_marker().unlink(missing_ok=True)
    context.tps_feature.refresh_state(["IsEnabled"])


@given("the cached feature state is stale")
def step_impl(context: TestContext):
    # Simulate the cached properties having gone out of sync with the
    # marker file on disk. refresh_state(["IsActive"]) has to re-read the
    # marker instead of trusting them, else do_delete() would happily
    # delete the data of an enabled feature.
    context.tps_feature._is_enabled = False
    context.tps_feature._is_active = False


@when("the feature state is refreshed")
def step_impl(context: TestContext):
    context.tps_feature.refresh_state()


@when("the dconf feature active state is refreshed")
def step_impl(context: TestContext):
    context.tps_feature.refresh_state(["IsActive"])


@then("the feature has data")
def step_impl(context: TestContext):
    assert context.tps_feature.HasData


@then("the feature has no data")
def step_impl(context: TestContext):
    assert not context.tps_feature.HasData


@then("deleting the feature fails with a FailedPreconditionError")
def step_impl(context: TestContext):
    try:
        context.tps_feature.Delete()
    except FailedPreconditionError:
        return
    raise AssertionError("Expected FailedPreconditionError was not raised")


@when("the dconf feature is deactivated, recording when the hooks ran")
def step_impl(context: TestContext):
    def record_marker():
        context.marker_existed_during_hooks = (
            context.tps_feature._dconf_enabled_marker().exists()
        )

    context.marker_existed_during_hooks = None
    context.tps_feature.run_on_deactivated_hooks = record_marker
    # do_deactivate() waits for conflicting processes, which needs a job
    # to report them on, even for a feature that declares none.
    context.tps_feature.do_deactivate(Mock())


@then("the enabled marker was already gone when the hooks ran")
def step_impl(context: TestContext):
    assert context.marker_existed_during_hooks is False, (
        "the on-deactivated hooks ran while the feature still looked enabled "
        "to tails-dconf-handler, which would dump the settings they reset "
        "over the persisted ones"
    )


@when("the dconf feature is activated, recording when the hooks ran")
def step_impl(context: TestContext):
    def record_marker():
        context.marker_existed_during_hooks = (
            context.tps_feature._dconf_enabled_marker().exists()
        )

    context.marker_existed_during_hooks = None
    context.tps_feature.run_on_activated_hooks = record_marker
    context.tps_feature.do_activate(Mock())


@then("the enabled marker was not there yet when the hooks ran")
def step_impl(context: TestContext):
    assert context.marker_existed_during_hooks is False, (
        "the on-activated hooks ran while the feature already looked enabled "
        "to tails-dconf-handler, so a hook failing halfway would leave it "
        "persisting settings that were never restored"
    )


@when("activating the dconf feature fails in its hooks")
def step_impl(context: TestContext):
    def fail():
        raise RuntimeError("on-activated hook failed")

    context.tps_feature.run_on_activated_hooks = fail
    try:
        context.tps_feature.do_activate(Mock())
    except RuntimeError:
        return
    raise AssertionError("Expected the activation to fail")


@then("the dconf feature is enabled")
def step_impl(context: TestContext):
    context.tps_feature.refresh_state(["IsEnabled"])
    assert context.tps_feature.IsEnabled


@then("the dconf feature is not enabled")
def step_impl(context: TestContext):
    context.tps_feature.refresh_state(["IsEnabled"])
    assert not context.tps_feature.IsEnabled


@when("the dconf feature is activated and deactivated")
def step_impl(context: TestContext):
    context.tps_feature.run_on_activated_hooks = lambda: None
    context.tps_feature.run_on_deactivated_hooks = lambda: None
    context.tps_feature.do_activate(Mock())
    context.tps_feature.do_deactivate(Mock())


@then("the config file was left alone")
def step_impl(context: TestContext):
    # ConfigFile.contains() can't answer this: it asks whether every one
    # of the feature's Bindings is listed in the file, which is vacuously
    # true for a feature that has none. Check that the service was never
    # asked to record the feature instead.
    assert not context.service.enable_feature.called, (
        "a feature with no Bindings was recorded in persistence.conf, where "
        "it would add an entry that means nothing to live-boot"
    )
    assert not context.service.disable_feature.called, (
        "a feature with no Bindings was removed from persistence.conf, which "
        "it was never in"
    )
