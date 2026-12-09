from kondor.app.restart import launchcommand

PYTHON = "/usr/bin/python3"


def words(environment: dict[str, str], on_path: str | None = None) -> list[str]:
    return launchcommand.start_words(environment, lambda name: on_path, PYTHON)


def test_uses_kondor_on_the_path_when_it_belongs_to_this_installation() -> None:
    assert words({}, "/usr/bin/kondor") == ["kondor"]


def test_runs_the_module_for_a_source_checkout() -> None:
    assert words({}, None) == [PYTHON, "-m", "kondor"]


def test_ignores_a_kondor_on_the_path_from_another_installation() -> None:
    assert words({}, "/opt/other/bin/kondor") == [PYTHON, "-m", "kondor"]


def test_adds_the_profile_option() -> None:
    assert launchcommand.profile_words("Work") == ["--profile", "Work"]
    assert launchcommand.profile_words(None) == []


def test_starts_the_in_sandbox_program_for_a_flatpak() -> None:
    assert words({"FLATPAK_ID": "io.github.lukasborges.Kondor"}) == ["kondor"]


def test_starts_the_appimage_itself() -> None:
    assert words({"APPIMAGE": "/a/K.AppImage"}) == ["/a/K.AppImage"]


def test_names_the_installation_type() -> None:
    assert launchcommand.install_type({"FLATPAK_ID": "x"}) == "Flatpak"
    assert launchcommand.install_type({"APPIMAGE": "/a"}) == "AppImage"
    assert launchcommand.install_type({}) == "source"
