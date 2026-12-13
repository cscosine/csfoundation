#!/usr/bin/env python3
"""csfoundation on csorchestrator 1.0 (branch ``feature/csorchestrator-1.0``): the first-party base libraries built for
every platform against the release of third_party_base_libs. csVisOpenGL is not in it yet: it needs csqt6 on 1.0.

    csorchestrator --recipe csfoundation_project.py describe
    csorchestrator --recipe csfoundation_project.py run
    csorchestrator --recipe csfoundation_project.py generate github
"""

import shutil
import subprocess
import tomllib
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path

from csorchestrator.api.extension import Extension
from csorchestrator.api.project import Project, ProjectTag, standard_profiles
from csorchestrator.api.recipe import Recipe
from csorchestrator.backends.github import GitHubContext
from csorchestrator.backends.github_workflow import FromGit
from csorchestrator.backends.local import LocalContext
from csorchestrator.domain.diagnostic import Diagnostic
from csorchestrator.domain.package import Use
from csorchestrator.domain.platform import Compiler, Host
from csorchestrator.domain.result import Result
from csorchestrator.domain.scope import PerVariant, Variant
from csorchestrator.domain.step import Step
from csorchestrator.toolbox import cscmake
from csorchestrator.toolbox.cscmake import DEBUG, PARANOID, REL_WITH_DEB_INFO, RELEASE, BuildFolders, CsCMake

GIT = "https://github.com/cscosine"
VERSION = tomllib.loads((Path(__file__).parent / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
"""The version of the release: the project's (``pyproject.toml``)."""
CSCMAKE_REF = "v1.4.0-rc3"
"""The first csCMake with csCMake in ``<workspace>/src/csCMake`` (its ``src`` layouts)."""
BRANCH = "feature/csorchestrator-1.0"
"""The libraries on csCMake's ``src`` layouts: a branch of each until the move to 1.0 is merged."""
CONFIGURATIONS = (DEBUG, RELEASE, REL_WITH_DEB_INFO, PARANOID)

OPENMP_PACKAGE = "libomp-dev"
"""The OpenMP runtime of clang on Ubuntu (csCore uses OpenMP); gcc ships its own, Apple Clang builds without."""

system = Extension("csfoundation")


class SystemCode(StrEnum):
    MISSING = "csfoundation.openmp"


@dataclass(frozen=True, kw_only=True)
class ClangOpenMP(Step):
    """``libomp-dev`` on the machine: installed on a runner, only looked for on a developer's. Temporary: until
    csorchestrator has the system packages of a project."""


@system.local.handles(ClangOpenMP)
def _openmp_there(step: ClangOpenMP, context: LocalContext) -> Result[None]:
    dpkg = shutil.which("dpkg")
    if dpkg is not None and subprocess.run([dpkg, "-s", OPENMP_PACKAGE], capture_output=True, check=False).returncode:
        message = f"{OPENMP_PACKAGE} is not installed: clang cannot build csCore"
        hint = f"sudo apt-get install {OPENMP_PACKAGE}"
        return Result.failure([Diagnostic.error(SystemCode.MISSING, message, step=step.key, hint=hint)])
    return Result.success(None)


@system.github.handles(ClangOpenMP)
def _openmp_installed(step: ClangOpenMP, context: GitHubContext) -> Result[None]:
    install = f"sudo apt-get update && sudo apt-get install -y {OPENMP_PACKAGE}"
    context.add({"name": f"Install {OPENMP_PACKAGE}", "shell": "bash", "run": install}, matrix={"openmp": "true"})
    return Result.success(None)


def _needs_openmp(variant: Variant) -> bool:
    platform = variant.platform
    return platform is not None and platform.host is Host.LINUX and platform.compiler is Compiler.CLANG


def create_recipe() -> Recipe:
    variants = cscmake.default_variants()
    p = Project("csfoundation", variants=variants, git=GIT, depth=1, version=VERSION)
    p.repo("csCMake", ref=CSCMAKE_REF)
    tpl = p.provider("third_party_base_libs", version="0.2.0-rc1")

    # Catch2 is not only for csCore's tests: its testUtils component, installed, is built on it
    cs_core = (
        p.repo("csCore", ref=BRANCH)
        .build(CsCMake(*CONFIGURATIONS, folders=BuildFolders.SHORT))
        .depends_on(tpl["eigen3", "fmt", "fmt-eigen", "libassert", "Catch2", "NamedType", "tl-expected"])
        .publish()
    )
    for name in ("csLie", "csCamera"):
        library = p.repo(name, ref=BRANCH).build(CsCMake(*CONFIGURATIONS))
        library.depends_on(cs_core, tpl["eigen3"]).depends_on(tpl["Catch2"], use=Use.TEST).publish()
    recipe = p.recipe(profiles=standard_profiles(), extensions=(system,), csorchestrator=FromGit("next"))
    openmp = [
        ClangOpenMP(id="openmp", title=OPENMP_PACKAGE, scope=PerVariant(v), tags=frozenset({ProjectTag.BUILD}))
        for v in variants
        if _needs_openmp(v)
    ]
    return replace(recipe, steps=(*openmp, *recipe.steps))  # before the builds
