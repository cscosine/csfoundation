"""The recipe: what it releases, and what the libraries need."""

from csorchestrator.domain.package import Package
from csorchestrator.domain.platform import OsVersion
from csorchestrator.domain.system import needed_by
from csorchestrator.toolbox import cscmake

from csfoundation_project import create_recipe


def test_the_release_has_every_library() -> None:
    published = create_recipe().published
    assert [p.repo for p in published] == ["csCore", "csLie", "csCamera", "csVisOpenGL"]
    assert {p.package for p in published} == {Package.BINARIES}


def test_every_library_is_built_on_cscore_and_only_csvisopengl_on_qt() -> None:
    published = {p.repo: p for p in create_recipe().published}
    for name in ("csLie", "csCamera", "csVisOpenGL"):
        assert "csCore" in published[name].depends
    assert [p.repo for p in published.values() if any("qt6" in str(used) for used in p.uses)] == ["csVisOpenGL"]


def test_the_consumers_of_csvisopengl_have_opengl_on_ubuntu() -> None:
    (vis,) = (p for p in create_recipe().published if p.repo == "csVisOpenGL")
    for variant in cscmake.default_variants():
        assert variant.platform is not None
        names = {p.name for p in needed_by(vis.system, variant.platform, "csVisOpenGL").apt}
        assert ("libgl1-mesa-dev" in names) is (variant.platform.os_version in UBUNTU)


UBUNTU = (OsVersion.UBUNTU_22_04, OsVersion.UBUNTU_24_04, OsVersion.UBUNTU_26_04)
