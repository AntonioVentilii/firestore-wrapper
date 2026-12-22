# Agent docs

The long form behind [`AGENTS.md`](../../AGENTS.md). Read `AGENTS.md` first, then only the page you
need. The common rules are in the code standard, [`code-standard.md`](./code-standard.md); these
pages add what is specific to this repository.

```
docs/ai/
├── README.md            you are here
├── code-standard.md     the code standard: the numbered rules and the truth hierarchy
├── governance.md        protected paths, what needs asking, the meta-update map
├── structure.md         the modules, the mixin chain, where new code goes
├── patterns.md          parent_ref, docstrings, errors, validators, batches; anti-patterns
├── reusability.md       the catalog of classes, methods and helpers that already exist
├── testing.md           how tests are written and how to verify a change
├── pr-and-ci.md         title, body, CI, what to run before opening a PR
└── workflows/
    ├── add-a-method.md
    └── release.md
```

The [`README.md`](../../README.md) at the root is for people using the library; these pages do not
repeat it.
