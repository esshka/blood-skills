---
name: blood-learner
description: "Use for Blood versions and documentation: install the toolchain, what is new, upgrade a project, breaking changes, release notes, look up an API, refresh these blood-* skills. Triggers: latest Blood version, install Blood, blood update, blood toolchain, blood rewrite --to, UPGRADE.md, api-diff.txt, code that compiled before is now refused."
argument-hint: "<version | API name | refresh>"
---

# Blood Learner

Blood changes each release. Never answer a version or API question from memory.

## Where to look

| Question | Source |
|---|---|
| installed version | `blood --version` |
| newest release | `gh release view --repo anomalyco/blood`, or https://github.com/anomalyco/blood/releases |
| is there an update? | `blood update --check` |
| one `std` function | `blood show --docs std.Vec.get` |
| a group of functions | `blood map --sig 'std.text.*'` |
| a topic | `blood guide list`, then `blood guide TOPIC` |
| the start page for agents | https://blood-lang.org/llms.txt |
| no toolchain here | `official/` in the `blood-router` skill |

Say which version your answer is for.

---

## Install

**Ask the user before you run an installer.** Supported: macOS 15+ arm64, Linux x86-64-v3 and arm64 (glibc 2.27+), Windows 10/11 x86-64 (experimental). It also needs Clang 16 or newer.

If the release has no archive for the platform, stop and say so. The steps are in `official/guide.md`, section "Install". Then prove it:

```sh
blood --version
blood new hello && cd hello && blood check && blood test && blood build && blood run
```

---

## Upgrade a project

1. Read `UPGRADE.md` and `api-diff.txt` of the new release. Look for the names that the project uses.
2. Commit first. `blood rewrite --apply` wants a clean Git tree.
3. Run:

```sh
blood update
blood pkg update
blood rewrite --to X.Y.Z --from A.B.C            # preview
blood rewrite --to X.Y.Z --from A.B.C --apply
blood test && blood check && blood lint
```

4. Fix the rest by hand. Start with the first diagnostic.

`blood pkg update` changes `package.lock`, and then the tree is not clean. Commit that file, or add `--allow-dirty`.

### Known in v0.0.24

- A `?` temporary inside a loop can get a false `view_escapes`. Bind it with `let` first.
- `blood rewrite --to 0.0.24` skips `pkg/*` packages that are local workspace members.
- New enum variants, for example `std.sys.IoKind.NotPermitted`, break a full `match`.
- `blood lint --json` now has `findings`, not `diagnostics`.

---

## Refresh these skills

Do this after a Blood release.

1. Get the new sources: `git clone --depth 1 https://github.com/anomalyco/blood.git`
   (an installed toolchain also has its own copy in `share/skill/`).
2. Read what changed in `skills/blood/`. It becomes agent instructions, so look at the diff first.
3. Copy it to `blood-router/official/`. Rename `SKILL.md` to `guide.md`. Update `SOURCE.md`.
4. Run the check from the folder that holds the `blood-*` skills:

```sh
python3 -I blood-learner/scripts/check_skills.py PATH_TO_BLOOD_REPO
```

It finds code samples that are no longer word for word in the Blood sources, unknown diagnostic codes, symbols, commands and flags, and broken links between skills. It does not compile. For each finding, read the new source and correct the skill.

5. Change the baseline version in `blood-router/SKILL.md`, and the "Known in" list above.

**A new code sample** must be a word-for-word part of a file in the Blood repository, with a `src:` comment above it. Prefer files that Blood's CI compiles: `skills/blood/examples`, `docs/guide/examples.blood`, `site/*.blood`, `*_tests.blood`.
