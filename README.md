# csfoundation

The base C++ libraries: core, Lie groups, cameras, OpenGL visualisation

Automated cross-platform build system and CI pipeline recipe for the **base C++ libraries** (csCore, csLie, csCamera) of the cscosine ecosystem, powered by [**csorchestrator**](https://github.com/cscosine/csorchestrator).

---

<!-- cs-template:begin (this block is owned by cs-project-template: do not edit; the rest of the file is the project's) -->
## Getting started

Requires Python 3.11 or newer, Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
./setup.sh                    # Windows: .\setup.ps1
source .venv/bin/activate     # Windows: .\.venv\Scripts\Activate.ps1
```

`setup.sh` creates `.venv`, installs the project with its development tools and csorchestrator, and installs the
pre-commit hooks. It installs with uv, which is faster than pip and keeps each package once on the disk for all the
projects. Without uv: `./setup.sh --pip` (Windows: `.\setup.ps1 -Pip`).

csorchestrator, with its GUI and TUI: `setup.sh` installs the pinned version (v1.0.0-rc1). Another one:
`./setup.sh --csorchestrator=<tag or branch>`; a local clone, editable: `./setup.sh --csorchestrator=../csorchestrator`
(Windows: `.\setup.ps1 -CsOrchestrator <...>`).

The recipe, `csfoundation_project.py`, says what is built and released. It runs here, and the GitHub workflow is
generated from it (a pre-commit hook does it at every commit):

```bash
csorchestrator --recipe csfoundation_project.py describe         # its steps and profiles
csorchestrator --recipe csfoundation_project.py run              # the variants of this machine (--variant gcc: one compiler)
csorchestrator --recipe csfoundation_project.py gui              # the same from a window (tui: in the terminal)
csorchestrator --recipe csfoundation_project.py generate github  # the workflow, after a change of the recipe
```

In VS Code, "Tasks: Run Task": check out everything, check out and build, build, open the GUI.

Generated files, never edited by hand:

| Path | Made by | |
|---|---|---|
| `.github/workflows/csfoundation.yml` | `generate github` | Edit the recipe, then regenerate |
| `.github/workflows/csfoundation-retry.yml` | the same command | Runs again the jobs GitHub had no runner for |
| `_csw/` *(git-ignored)* | a local run | Sources, builds, installs, releases; `csorchestrator --recipe csfoundation_project.py clean all` deletes it |

Checks and tests:

```bash
pre-commit run --all-files
pytest                        # --run-all: every test, as CI; --run=<marker>: an opt-in group (tests/conftest.py)
```

The shared files (setup, checks, CI, agent rules) come from
[cs-project-template](https://github.com/cscosine/cs-project-template); to bring them to its latest version, on a
branch: `copier update --defaults`.

## Working in VS Code

`./open-code.sh [filter]` (Windows: `.\open-code.ps1 [filter]`) opens VS Code with the venv active. When the project has
C++ sources of its own (a `CMakeLists.txt` and a `csCMakeProjectSetup.json`), it attaches the window to one of their
builds, made by a local run of the recipe (`csorchestrator --recipe csfoundation_project.py run`); before the first build it opens a
Python-only window. Without C++ sources it opens the folder.
The filter is a part of the build folder name or of the compiler (`gcc`, `clang`, `msvc`, `clang-cl`),
needed when there are several builds.

The script writes a **workspace file** for the chosen build, `<build>/csfoundation.code-workspace`, and opens it
(not the folder): it holds the build's settings (build folder, configurations, IntelliSense, debugger). The window title
shows `csfoundation - <build>`. To come back: run the script again, or File > Open Recent and pick that
workspace. Opening the folder itself (`code .`) gives a window without the build: CMake Tools would ask for a kit and
configure a new build of its own. Each build has its own workspace file and window, so gcc and clang can be open side
by side. The builds are found from the csCMake layout of `csCMakeProjectSetup.json`; CMake is the one that made the
build (its path is in the build's `CMakeCache.txt`).

Needs VS Code with its `code` command on the PATH (the Linux packages and the Windows installer add it; otherwise the
script says which file to open by hand) and, on Linux, gdb to debug.

The first time in a window (VS Code remembers it):

1. CMake Tools asks "Select a kit": pick **`[Unspecified]`**, the build keeps its own compiler. CMake Tools then
   configures (Output, CMake).
2. Linux: clangd asks to install itself, or to disable the other IntelliSense: yes. Windows (Visual Studio builds):
   nothing to do, IntelliSense comes from CMake Tools.

Every day:

- The configuration (those of the build) and Build (F7): the status bar.
- Tests: the Testing view (Catch2: one entry per test case), run or debug one.
- The launch target (status bar): Run and Debug, "Debug the launch target" (F5, it builds first); with Catch2 also
  "Debug the launch target (Catch2 test spec)" (a test name or a `[tag]`).
- Install (for the next libraries, the deployments): command palette, "CMake: Install".
<!-- cs-template:end -->

## Overview

**csfoundation** builds the cscosine base C++ libraries from source on Linux, macOS and Windows (`x64` and `arm64`) and
releases them as binary packages. The recipe, [`csfoundation_project.py`](csfoundation_project.py), is written with
csorchestrator 1.0's project API; the GitHub workflow
([`.github/workflows/csfoundation.yml`](.github/workflows/csfoundation.yml)) is generated from it.

```bash
csorchestrator --recipe csfoundation_project.py describe         # what each step does
csorchestrator --recipe csfoundation_project.py run              # the variants of this machine
csorchestrator --recipe csfoundation_project.py generate github  # the workflow, after a change of the recipe
```

---

## Architecture & Build Pipeline

### Version

The project version is the one of [`pyproject.toml`](pyproject.toml). The tag `v0.5.0-rc1` builds
every variant and publishes a pre-release; `v0.5.0`, on the same commit, publishes the files of the last candidate as the
final release, nothing built again.

### What a run does

1. **System packages** (Ubuntu): csCore uses OpenMP and clang needs `libomp-dev`; csVisOpenGL finds OpenGL
   (`libgl1-mesa-dev`, `libopengl-dev`, `mesa-common-dev`), and Qt has packages of its own. A local run stops here with the command
   to install what is missing; a runner installs it, before the builds.
2. **Checkouts**: csCMake (the tag of the recipe) into `<workspace>/src/csCMake`, where the libraries' presets find it,
   and every library into `<workspace>/src/<name>`.
3. **Packages of third_party_base_libs and csqt6**: the ones the recipe names and those they depend on, for the variant,
   from their GitHub releases into `<workspace>/downloads`, then unpacked into `<workspace>/libs/<variant>/<package>`.
4. **Builds**, in every variant, each library after the ones it depends on: configure, then build, install and test each
   configuration, into `<workspace>/build/<variant>/<name>` (csCore: the variant's short name, for the path length limit
   of Windows) and `<workspace>/install/<variant>/<name>`.
5. **Deployment**: csVisOpenGL's sample with the Qt it needs, a folder that runs on another machine, archived. The
   workflow then runs it from its archive (`--smoke`; on Linux on a virtual screen): it passes when its view has an
   OpenGL 4.1 context. Here: `run -p smoke`.
6. **Release**: in every variant, a package of each library and the variant's record, into
   `<workspace>/release/<variant>`; then all merged into `<workspace>/release/<project>-<version>`, the manifest and the
   archives.

The workspace is `_csw/`, locally and on GitHub. The workflow has a job per variant, then `Assemble release`, which
merges their packages (an artifact of the run), then `Publish GitHub release`, only in a run of the version's tag.

### Included Libraries

Built from `cscosine/<repo>`, at the ref of [`csfoundation_project.py`](csfoundation_project.py) (on this branch
`feature/csorchestrator-1.0` of each), in the configurations debug, release, relWithDebInfo and paranoid.

| Repository | Kind | csCMake layout |
|---|---|---|
| csCore | header-only, a component per concern (`core`, `math`, `language`, ...) | `src-short` |
| csLie | header-only | `src` |
| csCamera | compiled (static) | `src` |
| csVisOpenGL | compiled (static), components `csVisOpenGL`, `renderers`, `painters`; Qt 6 | `src` |

### Library Dependency Graph

From the `cs_find_package` calls of each library.

```mermaid
%%{init: {"flowchart": {"curve": "basis"}} }%%
graph TD
    %% A --> B: A depends on B; dotted: tests only
    classDef consumer fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef leaf    fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;

    subgraph first_party["Built here"]
        csLie["csLie"]
        csCamera["csCamera"]
        csVisOpenGL["csVisOpenGL"]
        csCore["csCore"]
    end

    subgraph qt["Package of csqt6"]
        qt6["qt6"]
    end

    subgraph precompiled["Packages of third_party_base_libs"]
        eigen3["eigen3"]
        fmt["fmt"]
        fmt_eigen["fmt-eigen"]
        libassert["libassert"]
        cpptrace["cpptrace"]
        zstd["zstd"]
        tl_expected["tl-expected"]
        namedtype["NamedType"]
        catch2["Catch2"]
    end

    csLie --> csCore
    csCamera --> csCore
    csVisOpenGL --> csCore
    csVisOpenGL --> qt6
    csLie --> eigen3
    csCamera --> eigen3
    csVisOpenGL --> eigen3
    csLie -. "tests only" .-> catch2
    csCamera -. "tests only" .-> catch2
    csVisOpenGL -. "tests only" .-> catch2

    csCore --> eigen3
    csCore --> fmt
    csCore --> fmt_eigen
    csCore --> libassert
    csCore --> tl_expected
    csCore --> namedtype
    csCore --> catch2

    fmt_eigen --> eigen3
    fmt_eigen --> fmt
    libassert --> cpptrace
    cpptrace --> zstd

    class csCore,csLie,csCamera,csVisOpenGL consumer;
    class eigen3,fmt,fmt_eigen,libassert,cpptrace,zstd,catch2,namedtype,tl_expected,qt6 leaf;
```

- `csCore` depends on Catch2 not only for its tests: its installed `testUtils` component is built on it.
- `cpptrace` and `zstd` are not named by the recipe: they come with `libassert`.
- `csCMake` is the build tooling, found at configure time: checked out, not built, not in the release.

---

## Supported Build Matrix

csorchestrator's default variants (`cscmake.default_variants()`), each a GitHub-hosted runner:

| OS | Version | Architecture | Compiler | Generator |
|---|---|---|---|---|
| **Linux** | Ubuntu 22.04 | `x64` | GCC (default) | Ninja Multi-Config |
| **Linux** | Ubuntu 22.04 | `x64` | Clang (default) | Ninja Multi-Config |
| **Linux** | Ubuntu 22.04 | `arm64` | GCC (default) | Ninja |
| **Linux** | Ubuntu 22.04 | `arm64` | Clang (default) | Ninja |
| **Linux** | Ubuntu 24.04 | `x64` | GCC (default) | Ninja Multi-Config |
| **Linux** | Ubuntu 24.04 | `x64` | Clang (default) | Ninja Multi-Config |
| **Linux** | Ubuntu 24.04 | `arm64` | GCC (default) | Ninja |
| **Linux** | Ubuntu 24.04 | `arm64` | Clang (default) | Ninja |
| **Linux** | Ubuntu 26.04 | `x64` | GCC (default) | Ninja Multi-Config |
| **Linux** | Ubuntu 26.04 | `x64` | Clang (default) | Ninja Multi-Config |
| **Linux** | Ubuntu 26.04 | `arm64` | GCC (default) | Ninja |
| **Linux** | Ubuntu 26.04 | `arm64` | Clang (default) | Ninja |
| **macOS** | macOS 15 | `arm64` | Apple Clang | Ninja Multi-Config |
| **macOS** | macOS 15 | `arm64` | Apple Clang | Xcode |
| **macOS** | macOS 26 | `arm64` | Apple Clang | Ninja Multi-Config |
| **macOS** | macOS 26 | `arm64` | Apple Clang | Xcode |
| **Windows** | Windows 10 | `x64` | MSVC 2022 (v17) | Visual Studio 17 2022 |
| **Windows** | Windows 10 | `x64` | MSVC 2026 (v18) | Visual Studio 18 2026 |
| **Windows** | Windows 10 | `x64` | MSVC-Clang (v17) | Visual Studio 17 2022 |
| **Windows** | Windows 10 | `x64` | MSVC-Clang (v18) | Visual Studio 18 2026 |

macOS: the binaries run on macOS 13.3 and newer (`CMAKE_OSX_DEPLOYMENT_TARGET` of the csCMake presets), csVisOpenGL's on
14.4 and newer (Qt 6.12's minimum). The runners
of Ubuntu 26.04 (`ubuntu-26.04`, `ubuntu-26.04-arm`) are newer than the actionlint release of pre-commit:
[`.github/actionlint.yaml`](.github/actionlint.yaml).

---

## Repository Structure

```text
csfoundation/
├── csfoundation_project.py            # The recipe (csorchestrator 1.0 project API): libraries, builds, variants
├── .github/workflows/
│   └── csfoundation.yml               # [Generated] its GitHub workflow (a pre-commit hook keeps it current)
├── agent-plugin/                      # Claude plugin of the cscosine marketplace (skill csfoundation-libs)
├── .claude/skills/
│   └── csfoundation-orchestrator-recipe/ # Agent skill: changing the recipe, regenerating the workflow
├── pyproject.toml                     # Version, Ruff, MyPy and Pytest configuration
├── setup.sh / setup.ps1               # Environment bootstrap: the venv with csorchestrator
├── open-code.sh / open-code.ps1       # VS Code inside the virtualenv
├── .pre-commit-config.yaml            # Pre-commit checks (Ruff, MyPy, Actionlint, the workflow regenerated)
└── tests/
```
