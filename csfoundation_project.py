#!/usr/bin/env python3
"""csfoundation on csorchestrator 1.0 (branch ``feature/csorchestrator-1.0``): the first-party base libraries built for
every platform against the releases of third_party_base_libs and csqt6.

    csorchestrator describe
    csorchestrator run
    csorchestrator generate github
"""

import tomllib
from pathlib import Path

from csorchestrator.api import (
    DEBUG,
    PARANOID,
    REL_WITH_DEB_INFO,
    RELEASE,
    BuildFolders,
    Check,
    Compiler,
    CsCMake,
    On,
    Project,
    Recipe,
    Triggers,
    Use,
    cscmake,
    smoke,
)

GIT = "https://github.com/cscosine"
VERSION = tomllib.loads((Path(__file__).parent / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
"""The version of the release, the final one: the project's (``pyproject.toml``)."""
CSCMAKE_REF = "v1.4.0-rc3"
"""The first csCMake with csCMake in ``<workspace>/src/csCMake`` (its ``src`` layouts)."""
BRANCH = "feature/csorchestrator-1.0"
"""The libraries on csCMake's ``src`` layouts: a branch of each until the move to 1.0 is merged."""
CONFIGURATIONS = (DEBUG, RELEASE, REL_WITH_DEB_INFO, PARANOID)
CHECKS = (Check.TIDY, Check.COVERAGE, Check.SANITIZE)
"""On GitHub in one job, Ubuntu 24.04 x64 Clang; here with ``run -p quality``, of what is built."""


def create_recipe() -> Recipe:
    p = Project("csfoundation", variants=cscmake.default_variants(), git=GIT, depth=1, version=VERSION)
    p.repo("csCMake", ref=CSCMAKE_REF)
    tpl = p.provider("third_party_base_libs", version="0.2.0-rc1")

    # Catch2 is not only for csCore's tests: its testUtils component, installed, is built on it
    cs_core = (
        p.repo("csCore", ref=BRANCH)
        .build(CsCMake(*CONFIGURATIONS, folders=BuildFolders.SHORT, checks=CHECKS))
        .depends_on(tpl["eigen3", "fmt", "fmt-eigen", "libassert", "Catch2", "NamedType", "tl-expected"])
        .system(apt=["libomp-dev"], when=On(compiler=Compiler.CLANG))  # OpenMP: gcc ships its own
        .publish()
    )
    for name in ("csLie", "csCamera"):
        library = p.repo(name, ref=BRANCH).build(CsCMake(*CONFIGURATIONS, checks=CHECKS))
        library.depends_on(cs_core, tpl["eigen3"]).depends_on(tpl["Catch2"], use=Use.TEST).publish()

    qt = p.provider("csqt6", version="6.12.0-cs.1")
    vis = p.repo("csVisOpenGL", ref=BRANCH).build(CsCMake(*CONFIGURATIONS, checks=CHECKS))
    vis.depends_on(cs_core, tpl["eigen3"], qt["qt6"]).depends_on(tpl["Catch2"], use=Use.TEST).publish()
    # OpenGL is found by its CMake package too: its consumers need them
    vis.system(apt=["libgl1-mesa-dev", "libopengl-dev", "mesa-common-dev"])
    # the whole chain on a clean machine: Qt, the libraries, the deployment of csCMake
    vis.deployment("sample").smoke(
        "bin/csVisOpenGLSample", "--smoke", requires=smoke.qt_gui(), assessor=smoke.opengl(4, 1)
    )
    # Monday 04:35 CET: after csopencvcpu, before csoptimization
    return p.recipe(triggers=Triggers(branches=("main",), schedule="35 3 * * 1"))
