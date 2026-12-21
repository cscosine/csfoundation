---
name: csfoundation-orchestrator-recipe
description: >-
  Changes and checks the csfoundation recipe (csorchestrator's project API):
  the base C++ libraries csCore, csLie, csCamera, csVisOpenGL, their refs, configurations
  and dependencies, the releases of third_party_base_libs and csqt6 they are built on, the
  system packages, the samples and their smoke tests; re-generating the GitHub Actions workflow; running the checks. Use when
  inspecting or updating the csfoundation build.
---

# csfoundation recipe

## Overview

[`csfoundation_project.py`](../../../csfoundation_project.py) is the recipe: csorchestrator's project API
(`csorchestrator.api.project`). csCMake is a repository as the others, checked out, not built. The packages of
third_party_base_libs and csqt6 come from their GitHub releases `v<version>` (`p.provider(...)`). The variants are csorchestrator's
default ones. The version is the one of `pyproject.toml`, the final one (never `-rc`): the tag `v<version>-rc1`
builds and publishes a candidate, `v<version>` on the same commit publishes its files as the final.

csVisOpenGL's sample is a deployment (`cs_deployment(sample ...)` in its CMake): released, and run from its archive by the
workflow (`.deployment("sample").smoke(...)`), the check of the whole chain with Qt.

Each library's `sample/`, in its repository, is a consumer (`p.consumer(...)`): built alone on a clean machine against the
packages just made, and started on another one. A new library has one, on the form of csCMake's documentation ("The sample
of a library"). When one fails on something missing, the library's recipe or its provider's does not declare it: it is
declared there, not in the consumer.

## Commands

```bash
csorchestrator --recipe csfoundation_project.py describe         # what each step does
csorchestrator --recipe csfoundation_project.py run              # this machine's variants; the others: the workflow's
csorchestrator --recipe csfoundation_project.py generate github  # the workflow, after a change
csorchestrator --recipe csfoundation_project.py run -p smoke     # the samples, on clean machines, of what is installed
pre-commit run --all-files                                       # also checks the workflow is current
```

## Changing the recipe

1. A dependency: what a library's `cs_find_package` calls find is in its `depends_on`: a library of this recipe, or
   packages of the provider by name (`tpl["eigen3"]`); `use=Use.TEST` for its tests only. What those depend on comes
   with them.
2. A provider: the version in `p.provider("<name>", version=...)`, one with a GitHub release. A release of this machine
   instead, e.g. `[providers.third_party_base_libs] folder = "..."` in `cs-workspace.local.toml` (ignored by
   git, never in the workflow).
3. A package of Ubuntu a library needs: `.system(apt=[...])` where the library is declared (`when=On(...)`: for some
   builds only); its consumers get it from the release. `use=Use.BUILD_ONLY` or `Use.TEST`: they do not.
4. Regenerate the workflow; review its diff.
5. Update [`README.md`](../../../README.md) (libraries, graph) and the `csfoundation-libs` skill
   ([`agent-plugin/skills/csfoundation-libs/SKILL.md`](../../../agent-plugin/skills/csfoundation-libs/SKILL.md)).
6. `pre-commit run --all-files`.

## Common mistakes

1. Changing the recipe or the version without regenerating the workflow (the pre-commit hook fails).
2. A package a library finds without `depends_on`: it is not downloaded, the configure fails.
