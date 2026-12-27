---
name: blood-m11-ecosystem
description: "Use for Blood packages and projects: package.blood, workspace.blood, package.lock, blood pkg, Dep, Grant, caps, allow_ffi, which library to use, publish a library. Triggers: manifest_refused, dbg_in_external, ungranted capability, 'cargo/npm equivalent in Blood', dependency, blood new."
user-invocable: false
---

# Packages and Capabilities

> **Layer 2: Design Choices**

## Core Question

**Does it already exist, and what may it touch?**

---

## Look before you write

1. **In `std` already:** JSON, URL, gzip/deflate/zstd, CLI parser (`cli`), tasks, single-flight, test clocks, in-memory files, `std.Redacted`.
2. **In Blood's own packages:** the list is `official/references/packages.md` (in `blood-router`), or `blood guide packages`.
3. **Then** write it.

| Need | Package |
|---|---|
| HTTP client and server, WebSocket, SSE | `http` |
| SQL | `sql` with `sql.sqlite` or `sql.pg` |
| retry, backoff, cron | `schedule` |
| cache, pool, rate limit | `cache`, `pool`, `ratelimit` |
| settings from `.env` and TOML | `config` |
| logs, metrics, traces | `log`, `metrics`, `otel` |
| regex, diff, fuzzy match | `regex`, `diff`, `fuzzy` |
| money | `decimal` |
| property tests, model checks | `verify` |
| desktop UI, terminal UI | `ui`, `tui` |

`early` in the list means less tested. **Do not use `tls`, `jwt`, `bls`, `kzg`, `merkle` or `secp256k1` in production**: they are not audited.

---

## Commands

```sh
blood new app                    # or: --lib, --workspace
blood pkg add csv                # one of Blood's own packages
blood pkg add github:owner/repo@v1.0.0
blood pkg why NAME
blood pkg lock                   # after you change a Grant
blood map 'csv.*' --docs         # the API, after `add`
```

`blood pkg add` can print the `--caps`, `--allow-ffi` and `Grant` lines that you need, and change nothing. Run it again with those flags. Show the user what access the package wants.

There is no central registry. A library is a Git repository with a tag.

---

## Manifest

<!-- src: bench/everyday/etl/package.blood -->
```blood
Package {
    name: "bench-etl"
    src: "."
    entry: "bench.everyday.etl.main"
    deps: [
        Dep { name: "bsqlite", caps: [.Clock, .Fs, .Stdio] }
        Dep { name: "csv", caps: [] }
        Dep { name: "http", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "schedule", caps: [.Clock] }
    ]
}
```

This one is in Blood's own workspace. In your project, each of Blood's packages also needs `source: .Blood`. Only `name` is required: `Package { name: "app" }`.

---

## Capabilities

A package that you download gets **no** host access until you grant it.

| Who | How |
|---|---|
| direct dependency | `Dep { caps: [.Net] }` |
| dependency of a dependency | `Grant { via: ["http", "tls"], caps: [.Fs] }` in the root manifest |
| C code | `allow_ffi: true`. This is trusted native code, **not** a sandbox. |
| your own workspace package | set `caps`. With no `caps` it has no limit. |

`caps: []` does not stop a function that says `needs { std.sys.Env }`: the caller gives that access.

A parser, a codec or a formatter must work with `caps: []`. If a "pure" library asks for `.Net`, ask why.

---

## Error → Design Question

| Problem | Do not just | Ask |
|---|---|---|
| ungranted capability | grant all | Why does this package need it? Is there one with less access? |
| `manifest_refused` | rewrite the file | Read the item that the message names. |
| `dbg_in_external` | fork the package | Use `std.Log` in libraries, not `dbg`. |
| `unbound_name` after `pkg add` | add an import | There are no imports. Write the full path: `csv.parse_row`. |

## Versions

- `source: .Blood` follows the compiler version. After a compiler change, run `blood pkg update`.
- `toolchain: "X.Y.Z"` pins the compiler for the project.
- → `blood-learner` for upgrades.

## Trace

- ↑ which part needs the network? Split the package there. → `blood-m09-domain`
- ↓ C libraries → `blood-ffi-checker` · ↓ services → `blood-m08-effects`
