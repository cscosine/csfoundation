---
name: csfoundation-orchestrator-recipe
description: >-
  Changes and checks the csfoundation recipe (csorchestrator 1.0, its project API):
  the base C++ libraries csCore, csLie, csCamera, their refs, configurations and
  dependencies, the release of third_party_base_libs they are built on, the system
  packages; re-generating the GitHub Actions workflow; running the checks. Use when
  inspecting or updating the csfoundation build.
---

# csfoundation recipe

## Overview

[`csfoundation_project.py`](../../../csfoundation_project.py) is the recipe: csorchestrator 1.0's project API
(`csorchestrator.api.project`). csCMake is a repository as the others, checked out, not built. The packages of
third_party_base_libs come from its GitHub release `v<version>` (`p.provider(...)`). The variants are csorchestrator's
default ones. The version is the one of `pyproject.toml`, the final one (never `-rc`): the tag `v<version>-rc1`
builds and publishes a candidate, `v<version>` on the same commit publishes its files as the final.

csVisOpenGL is not in the recipe: it needs csqt6 on csorchestrator 1.0.

## Commands

```bash
csorchestrator --recipe csfoundation_project.py describe         # what each step does
csorchestrator --recipe csfoundation_project.py run              # this machine's variants; the others: the workflow's
csorchestrator --recipe csfoundation_project.py generate github  # the workflow, after a change
pre-commit run --all-files                                       # also checks the workflow is current
```

## Changing the recipe

1. A dependency: what a library's `cs_find_package` calls find is in its `depends_on`: a library of this recipe, or
   packages of the provider by name (`tpl["eigen3"]`); `use=Use.TEST` for its tests only. What those depend on comes
   with them.
2. The provider: the version in `p.provider("third_party_base_libs", version=...)`, one with a GitHub release. A release
   of this machine instead: `[providers.third_party_base_libs] folder = "..."` in `cs-workspace.local.toml` (ignored by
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
