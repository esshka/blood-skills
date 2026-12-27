# blood-skills

Agent skills for the [Blood programming language](https://blood-lang.org). They help Claude Code, Codex and other agents write, review and debug `.blood` code.

The structure follows [rust-skills](https://github.com/actionbook/rust-skills): one router, and three layers behind it.

> Baseline: Blood v0.0.24. Blood is pre-alpha and changes in each release. The compiler is always right; the skills can be old.

## Install

```sh
git clone https://github.com/esshka/blood-skills.git
mkdir -p ~/.claude/skills
cp -R blood-skills/skills/blood-* ~/.claude/skills/     # Claude Code
```

For Codex, copy to `~/.codex/skills/`. For one project only, copy to `.claude/skills/` in that project.

You need the Blood toolchain to compile code. See the [Blood README](https://github.com/anomalyco/blood#readme).

## Skills

`blood-router` is the start. It reads the question or the diagnostic code, and selects the other skills.

| Layer | Skills |
|---|---|
| 1: language mechanics | `blood-m01-ownership`, `blood-m02-resource`, `blood-m03-mutability`, `blood-m04-zero-cost`, `blood-m05-type-driven`, `blood-m06-error-handling`, `blood-m07-concurrency`, `blood-m08-effects`, `blood-m16-verification` |
| 2: design choices | `blood-m09-domain`, `blood-m10-performance`, `blood-m11-ecosystem`, `blood-m12-lifecycle`, `blood-m13-domain-error`, `blood-m14-mental-model`, `blood-m15-anti-pattern` |
| 3: domains | `blood-domain-cli`, `blood-domain-web`, `blood-domain-ui` |
| tools | `blood-coding-guidelines`, `blood-testing`, `blood-ffi-checker`, `blood-navigator`, `blood-learner` |

## Check the skills

Each Blood code sample is a word-for-word part of a file in the Blood repository. The script proves this. It also checks diagnostic codes, symbols, commands, flags and links:

```sh
git clone --depth 1 https://github.com/anomalyco/blood.git
python3 -I blood-skills/skills/blood-learner/scripts/check_skills.py blood
```

The script does not compile the samples.

After a new Blood release, use the `blood-learner` skill, section "Refresh these skills".

## Credits

- `skills/blood-router/official/` is an unmodified copy of Blood's own skill, MIT, Copyright (c) 2026 Anomaly. See its `LICENSE` and `SOURCE.md`. The code samples in the other skills come from the same repository.
- The layer model comes from `rust-skills`.

This is not an official Blood project.

## License

MIT, see `LICENSE`. The files in `skills/blood-router/official/` and the code samples are MIT, Copyright (c) 2026 Anomaly.
