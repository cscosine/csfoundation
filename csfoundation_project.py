#!/usr/bin/env python3
"""The recipe of csfoundation: the first-party base libraries built for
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
CSCMAKE_REF = "v1.0.0"
BRANCH = "main"
"""Of every library: a release's manifest has the commits it was built from."""
CONFIGURATIONS = (DEBUG, RELEASE, REL_WITH_DEB_INFO, PARANOID)
CHECKS = (Check.TIDY, Check.COVERAGE, Check.SANITIZE)
"""On GitHub in one job, Ubuntu 24.04 x64 Clang; here with ``run -p quality``, of what is built."""


def create_recipe() -> Recipe:
    p = Project("csfoundation", variants=cscmake.default_variants(), git=GIT, depth=1, version=VERSION)
    cs_cmake = p.repo("csCMake", ref=CSCMAKE_REF)
    tpl = p.provider("third_party_base_libs", version="0.1.0")

    # Catch2 is not only for csCore's tests: its testUtils component, installed, is built on it
    cs_core = (
        p.repo("csCore", ref=BRANCH)
        .build(CsCMake(*CONFIGURATIONS, folders=BuildFolders.SHORT, checks=CHECKS))
        .depends_on(tpl["eigen3", "fmt", "fmt-eigen", "libassert", "Catch2", "NamedType", "tl-expected"])
        .system(apt=["libomp-dev"], when=On(compiler=Compiler.CLANG))  # OpenMP: gcc ships its own
        .publish()
    )
    computing = [cs_core]
    for name in ("csLie", "csCamera"):
        library = p.repo(name, ref=BRANCH).build(CsCMake(*CONFIGURATIONS, checks=CHECKS))
        library.depends_on(cs_core, tpl["eigen3"]).depends_on(tpl["Catch2"], use=Use.TEST).publish()
        computing.append(library)

    qt = p.provider("csqt6", version="6.12.0-cs.1")
    vis = p.repo("csVisOpenGL", ref=BRANCH).build(CsCMake(*CONFIGURATIONS, checks=CHECKS))
    vis.depends_on(cs_core, tpl["eigen3"], qt["qt6"]).depends_on(tpl["Catch2"], use=Use.TEST).publish()
    # OpenGL is found by its CMake package too: its consumers need them
    vis.system(apt=["libgl1-mesa-dev", "libopengl-dev", "mesa-common-dev"])

    # the sample of each library, sample/ in its repository: built alone on a clean machine against the packages just
    # made, and started on another one
    for library in computing:
        sample = p.consumer(f"{library.name}Sample", folder=library.folder("sample"), checkouts=[cs_cmake])
        sample.build(CsCMake(RELEASE)).depends_on(library)
        passed = smoke.output_has(f"{library.name}: passed")
        sample.deployment("sample").smoke(f"bin/{library.name}Sample", assessor=passed)
    vis_sample = p.consumer("csVisOpenGLSample", folder=vis.folder("sample"), checkouts=[cs_cmake])
    vis_sample.build(CsCMake(RELEASE)).depends_on(vis)
    # csVisOpenGL's is also released, as the library built it: who downloads it sees what the library does
    for deployment in (vis.deployment("sample"), vis_sample.deployment("sample")):
        deployment.smoke("bin/csVisOpenGLSample", "--smoke", requires=smoke.qt_gui(), assessor=smoke.opengl(4, 1))

    # Monday 04:35 CET: after csopencvcpu, before csoptimization
    return p.recipe(triggers=Triggers(branches=("main",), schedule="35 3 * * 1"))
