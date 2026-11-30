# csfoundation

The base C++ libraries: core, Lie groups, cameras, OpenGL visualisation

Automated cross-platform build system and CI pipeline recipe for the **base C++ libraries** (csCore, csLie, csCamera, csVisOpenGL) of the cscosine ecosystem, powered by [**csorchestrator**](https://github.com/cscosine/csorchestrator).

---

<!-- cs-template:begin (this block is owned by cs-project-template: do not edit; the rest of the file is the project's) -->
## Getting started

Requires Python 3.11 or newer and Git.

```bash
./setup.sh                    # Windows: .\setup.ps1
source .venv/bin/activate     # Windows: .\.venv\Scripts\Activate.ps1
```

`setup.sh` creates `.venv`, installs the project with its development tools and csorchestrator, and installs the
pre-commit hooks.

csorchestrator: `setup.sh` installs the pinned version (feature/tidy-coverage). Another one:
`./setup.sh --csorchestrator=<tag or branch>`; a local clone, editable: `./setup.sh --csorchestrator=../csorchestrator`
(Windows: `.\setup.ps1 -CsOrchestrator <...>`).

Run the recipe locally, regenerate the GitHub workflow after changing it:

```bash
python csfoundation_project.py
python csfoundation_project.py generate-github-workflow
```

Generated files, never edited by hand:

| Path | Made by | |
|---|---|---|
| `.github/workflows/csfoundation.yml` | `csfoundation_project.py generate-github-workflow` | Edit the recipe, then regenerate |
| `csorchestratorsdk/` | csorchestrator, at the same command | The release-manifest helpers the CI runs, without installing csorchestrator |
| `dependencies/` | csorchestrator, at the same command | The manifests and recipes of the releases this project builds on |
| `_csw/` *(git-ignored)* | a local run of `csfoundation_project.py` | Sources, builds, installs, deploy archives; delete it to start clean |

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
builds, made by a local run of the recipe (`python csfoundation_project.py`); before the first build it opens a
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

Building the cscosine base C/C++ libraries from source across multiple platforms (Linux, Windows and macOS) and architectures (`x64` and `arm64`) can be complex and error-prone. **csfoundation** defines a declarative build and packaging recipe in Python using the `csorchestrator` framework.

With this setup:
- The build pipeline, dependencies, and repository list are defined in Python code.
- Cross-platform CI workflows (e.g. [`.github/workflows/csfoundation.yml`](.github/workflows/csfoundation.yml)) are automatically generated.
- Build artifacts, manifests, and release archives (`.tar.gz` bundles) are assembled consistently across environments.

---

## Architecture & Build Pipeline

The core build recipe is defined in [`csfoundation_project.py`](csfoundation_project.py) and executes across the matrix generated by `csorchestrator`.

### Version Alignment

The project version is `create_default_orchestrator(version=...)` in
[`csfoundation_project.py`](csfoundation_project.py) and `version` in [`pyproject.toml`](pyproject.toml): keep the two
aligned when releasing.

### Execution Phases

1. **Repos Self Checkout & Update**:
   - Performs a shallow (`depth=1`) self-checkout of this repository so release assembly runs on the runner.
2. **Checkout Repositories**: for every repository configured in [`csfoundation_project.py`](csfoundation_project.py):
   - Downloads the csCMake release package pinned in [`csfoundation_project.py`](csfoundation_project.py) (`cscmake_version`, e.g. `1.0.0`) and unpacks it into `_csw/csCMake`, where the presets of the libraries find it (sibling layout).
   - Clones or pulls the repositories (`csCore`, `csLie`, `csCamera`, `csVisOpenGL`) into `_csw/<repo>` at the configured ref (usually `main`).
3. **Install Requirements (Linux-Ubuntu)**:
   - Installs the OpenGL system packages required by the GUI libraries (`libgl1-mesa-dev`, `libopengl-dev`, `mesa-common-dev`) — only when `csVisOpenGL` is among the libraries being built.
4. **Get Precompiled Libraries**:
   - Resolves, transitively and cross-repo, the managed libraries required by the libraries being built (the providers and the per-library `external_dependencies` / `external_dependencies_dev` in `install_csfoundation_build_dependencies` of [`csfoundation_config.py`](csfoundation_config.py), composed over the first-party edges in `LIBRARY_DEPENDENCIES` / `LIBRARY_DEPENDENCIES_DEV`) and downloads only those: the **precompiled third-party libraries** (Catch2, cpptrace, eigen3, fmt, fmt-eigen, libassert, NamedType, tl-expected, tl-optional) from the [`third_party_base_libs`](https://github.com/cscosine/third_party_base_libs) release and the **Qt6 GUI toolkit** (only when `csVisOpenGL` is built) from the [`csqt6`](https://github.com/cscosine/csqt6) release into `_csw/libs/<variant>`.
   - The full list of precompiled packages and their versions is in the [Dependencies](#dependencies) section.
   - Qt6 archives are mapped onto the build variants (Linux → GCC / Ninja, Windows → MSVC 2022 / Ninja).
5. **Build each library**:
   - Configures, builds, and installs each repository into `_csw/install/<variant>/<repo>` using the per-repository `BuildConfig` (e.g. `DEBUG_RELEASE_RELWITHDEBINFO_PARANOID`).
6. **Get Versions**:
   - Reads each installed library's package version (CMakeConfig package) and writes a per-variant `.csOrchestratorManifest`.
7. **Create Archives**:
   - Packages the installed outputs into per-variant `.tar.gz` archives together with the matching manifest.
8. **Artifacts & Release Bundling**:
   - Uploads per-variant artifacts, then `release-from-artifacts` merges them into a single `csfoundation-<version>.csOrchestratorManifest` and `csfoundation-<version>-bundle.tar.gz` for the GitHub Release.

### Included Libraries

| Repository | BuildConfig |
|---|---|
| csCore | `DEBUG_RELEASE_RELWITHDEBINFO_PARANOID` |
| csLie | `DEBUG_RELEASE_RELWITHDEBINFO_PARANOID` |
| csCamera | `DEBUG_RELEASE_RELWITHDEBINFO_PARANOID` |
| csVisOpenGL | `DEBUG_RELEASE_RELWITHDEBINFO_PARANOID` |

### Dependencies

`csfoundation` builds all **first-party** libraries (csCore, csLie, csCamera, csVisOpenGL) **from source** and consumes the following precompiled external dependencies (only the ones required by the libraries being built are downloaded; the per-library wiring is in `install_csfoundation_build_dependencies` of [`csfoundation_config.py`](csfoundation_config.py)):

- **third_party_base_libs** — precompiled third-party libraries from its [GitHub release](https://github.com/cscosine/third_party_base_libs):
  - Catch2 (tests of csCore / csLie / csCamera)
  - cpptrace
  - eigen3
  - fmt
  - fmt-eigen
  - libassert
  - NamedType
  - tl-expected
  - tl-optional
- **Qt6** — precompiled GUI toolkit from [csqt6](https://github.com/cscosine/csqt6); required only by `csVisOpenGL`.
- **OpenGL** — Linux system packages (`libgl1-mesa-dev`, `libopengl-dev`, `mesa-common-dev`); required by the GUI libraries and therefore only for `csfoundation`.

### Library Dependency Graph

The graph below captures the **actual compile / link-time dependencies** between the first-party
libraries built here and their precompiled dependencies, derived from each repository's
`CMakeLists.txt` and the installed CMake package configs (`*Config.cmake` / `*Targets.cmake`)
produced by the build.

```mermaid
%%{init: {"flowchart": {"curve": "basis"}} }%%
graph TD
    %% Edge convention: A --> B  ⇒  "A depends on B"
    %% Solid arrow   = compile / link-time dependency
    %% Dotted arrow  = test-only dependency

    classDef consumer fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    classDef leaf    fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;

    subgraph first_party["First-party libraries (built from source)"]
        csCore["csCore"]
        csLie["csLie"]
        csCamera["csCamera"]
        csVisOpenGL["csVisOpenGL"]
    end

    subgraph precompiled["Precompiled dependencies (third_party_base_libs release v0.1.0)"]
        eigen3["eigen3"]
        fmt["fmt"]
        fmt_eigen["fmt-eigen"]
        libassert["libassert"]
        cpptrace["cpptrace"]
        tl_optional["tl-optional"]
        tl_expected["tl-expected"]
        namedtype["NamedType"]
        catch2["Catch2"]
    end

    subgraph gui_system["Qt6 GUI toolkit & system packages"]
        qt6["Qt6 v6.12.0 (csqt6 release v6.12.0)"]
        opengl["OpenGL (Linux system packages)"]
    end

    csLie --> csCore
    csCamera --> csCore
    csVisOpenGL --> csCore

    csLie --> eigen3
    csCamera --> eigen3
    csVisOpenGL --> eigen3

    csVisOpenGL --> qt6
    csVisOpenGL --> opengl

    csCore --> fmt
    csCore --> fmt_eigen
    csCore --> eigen3
    csCore --> libassert
    csCore --> tl_optional
    csCore --> tl_expected
    csCore --> namedtype

    csCore   -. "tests only" .-> catch2
    csLie    -. "tests only" .-> catch2
    csCamera -. "tests only" .-> catch2

    %% dependencies internal to the precompiled third_party_base_libs package
    %% (kept for completeness; see the third_party_base_libs README for details)
    fmt_eigen --> eigen3
    fmt_eigen --> fmt
    libassert --> cpptrace

    %% invisible links force each group onto its own row (strict vertical layout)
    first_party ~~~ precompiled ~~~ gui_system

    class csCore,csLie,csCamera,csVisOpenGL consumer;
    class eigen3,fmt,fmt_eigen,libassert,cpptrace,catch2,namedtype,tl_optional,tl_expected leaf;
```

**Notes:**

- **`csCMake` is intentionally not in the graph**: it is build *tooling* used by every `csCMake`-based repo at **configure time** via `include(csCMake)` (e.g. [`_csw/csCore/CMakeLists.txt`](_csw/csCore/CMakeLists.txt#L5)) — it is the release package unpacked in `_csw/csCMake`, not built, and it is not a runtime / install-time dependency of any installed library.
- **csCore is a *solution* repo**: the first-party libraries consume its components rather than the umbrella target — `csLie`, `csCamera`, and `csVisOpenGL` all link `csCore::core` + `csCore::eigenUtils` (csLie tests additionally use `csCore::math` + `csCore::testUtils`).
- **Qt6 is consumed only by `csVisOpenGL`** (`Core`, `Gui`, `OpenGL`, `Widgets`, `OpenGLWidgets`); the raw `OpenGL` dependency is satisfied by Linux system packages on the Ubuntu runners.
- **`magic_enum` and `tclap` are published in the `third_party_base_libs` release but not referenced by any `cs*` `CMakeLists.txt`** — they are standalone leaf libraries in the third_party_base_libs recipe and ship in its precompiled bundle, but they are **not downloaded** by this recipe since no first-party library requires them.
- `cpptrace` is not linked directly by the `cs*` libraries — it is pulled in statically by `libassert` (see the third_party_base_libs README for the internal 3rd-party dependency graph).
- Compiled vs header-only in this recipe: `csCore` and `csLie` are header-only (`INTERFACE` targets); `csCamera` and `csVisOpenGL` compile static libraries (`STATIC` targets).
- The authoritative list of precompiled packages (third_party_base_libs + csqt6) and their versions is in the **[Dependencies](#dependencies)** section; how they are wired into the first-party builds is shown in the **[Library Dependency Graph](#library-dependency-graph)** below and mirrored in `external_dependencies` of [`csfoundation_config.py`](csfoundation_config.py) (`external_dependencies_dev` holds the test-only Catch2 entries used by CI), which the install helpers use to download only the managed libraries actually required by the libraries being built.

---

## Configuration

### Included Repositories

The repositories built by this project are declared in the `repos` dictionary of
[`csfoundation_project.py`](csfoundation_project.py) (the full list and the first-party edges: `LIBRARY_LIST` /
`LIBRARY_DEPENDENCIES` in [`csfoundation_config.py`](csfoundation_config.py)):

* `csCore`, `csLie`, `csCamera`, `csVisOpenGL` — built with
  `BuildConfig.DEBUG_RELEASE_RELWITHDEBINFO_PARANOID`

### Python Version

The required Python version (`>= 3.11`) is declared in
[`pyproject.toml`](pyproject.toml) and mirrored in the generated CI matrix.

### Orchestrator SDK — csorchestratorsdk

The portable release-manifest helpers are vendored (autogenerated) under
[`csorchestratorsdk/portable/`](csorchestratorsdk/portable/README.md),
synced from **csorchestrator** by running `./csfoundation_project.py generate-github-workflow`.
Do not edit them manually; they let CI runners build the release manifest
without installing the full `csorchestrator` package.

---

## Repository Structure

```text
csfoundation/
├── csfoundation_project.py                 # Main orchestrator recipe (entry point)
├── csfoundation_config.py                  # Library list, first-party edges, system packages, precompiled providers
├── dependencies/                           # [Autogenerated] manifests and recipes of the releases built on
│   ├── third_party_base_libs-0.1.0.csOrchestratorManifest
│   ├── third_party_base_libs_config.py
│   ├── csqt6-6.12.0.csOrchestratorManifest
│   └── csqt6_config.py                     # incl. qt6_mapping (Qt6 archives -> build variants)
├── csorchestratorsdk/portable/             # [Autogenerated] vendored portable SDK from csorchestrator
├── agent-plugin/                           # Claude plugin of the cscosine marketplace (skill csfoundation-libs)
├── .claude/skills/
│   └── csfoundation-orchestrator-recipe/SKILL.md   # Agent skill for this repo's recipe
├── tests/
│   └── csfoundation/test_placeholder.py
├── .github/workflows/csfoundation.yml      # [Autogenerated] CI workflow
├── setup.sh / setup.ps1                    # venv bootstrap scripts
├── open-code.sh / open-code.ps1            # VS Code launcher scripts
├── pyproject.toml                          # Project metadata, ruff/mypy/pytest config
└── .pre-commit-config.yaml                 # Pre-commit hooks
```

The **per-variant `.tar.gz` archives and release bundle** (`csfoundation-<version>-bundle.tar.gz`) are
**build-time outputs**, not part of the checked-in tree — they are produced by the CI workflow and
published to the GitHub Release.

---

## CI/CD

The GitHub Actions workflow [`.github/workflows/csfoundation.yml`](.github/workflows/csfoundation.yml)
is **auto-generated** — do not edit it by hand.
Any change to the recipe in [`csfoundation_project.py`](csfoundation_project.py) must be followed by
re-running `./csfoundation_project.py generate-github-workflow` (or `python csfoundation_project.py generate-github-workflow`)
and committing the regenerated file.
