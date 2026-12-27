---
name: blood-m08-effects
description: "Use for Blood effects and dependency injection: needs, provide, service, layer, bundle, std.sys.Host, default layers. Triggers: service_wiring, missing_provider, ambiguous_provider, provider_cycle, layer_service_mismatch, layer_captures_borrow, effect_kind_mismatch, 'how do I mock', 'global state in Blood', file or clock access in .blood code."
user-invocable: false
---

# Services and Layers

> **Layer 1: Language Mechanics**. No Rust equivalent: this replaces globals, mocks and DI containers.

## Core Question

**What does this function need from outside, and who decides what it gets?**

A pure function cannot read a file, the clock or the environment. A function that can says so: `needs { std.sys.Fs }`. (Two exceptions, for measurement and debugging: `std.perf.now_ns()` and `dbg`.)

---

## The three parts

| Part | Says | Written by |
|---|---|---|
| `service S { fn op(..) -> R }` | what is possible | the domain |
| `layer S.Impl: S { .. }` | how it happens | the edge |
| `provide { S.Impl } { .. }` | which one, here | for host layers **a root (`main` or a test)**, or a helper that already lists the service in `needs`. `std.sys.Host` is for roots only. A pure layer, such as `std.mem.Arena`, can go anywhere. |

The same code runs against the real world and against memory:

<!-- src: site/examples.blood -->
```blood
fn save_note(path: str, body: [u8]) -> u64
    needs { std.sys.Fs, std.sys.Clock } fails { std.sys.IoError } {
    let ts = std.sys.Clock.now()
    std.sys.Fs.write_atomic(path, body)?
    ts
}

test "save a note" {
    provide { std.sys.MemFs, std.sys.Clock.Fixed } {
        assert save_note("/a.txt", b"hi")? == 0
    }
}

pub fn main() needs { std.sys.Fs, std.sys.Clock } fails { std.sys.IoError } {
    let _ = save_note("a.txt", b"hi")?
}
```

`main` writes `needs { .. }` and gets the default host layers. No `provide` is necessary there.

A layer can need another service. One `provide` sorts the order:

<!-- src: std/memdb_layer_tests.blood -->
```blood
priv service KvClock {
    fn tick() -> u64
}

priv layer FixedKvClock: KvClock {
    fn tick() -> u64 { 100u64 }
}

priv service KvPrefix {
    fn tag() -> u64
}

priv layer TaggedKvPrefix: KvPrefix needs { KvClock } {
    fn tag() -> u64 { KvClock.tick() + 7u64 }
}
```

Then `provide { TaggedKvPrefix, FixedKvClock } { .. }`.

---

## Host services

| Service | Real | For tests |
|---|---|---|
| `std.sys.Fs` | host | `std.sys.MemFs` |
| `std.sys.Clock` | host | `std.sys.Clock.Fixed`, `std.sys.Clock.Test` |
| `std.sys.Env` | host | `std.sys.Env.Test` |
| `std.sys.Stdio` | host | `std.sys.Stdio.Capture`, `std.sys.Stdio.Null` |
| `std.sys.Random` | host | `std.sys.Random.Fixed` |
| `std.tasks.Tasks` | `std.tasks.PoolTasks` | `std.tasks.Tasks.Deterministic` |

`provide { std.sys.Host }` covers the usual `std.sys` services: files, clock, process, network, environment, stdio, random, signals. It does **not** cover `std.sys.Caps`, `std.os.Libc` or `std.tasks`. In a helper, name the smallest service, not `Host`.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `service_wiring` | add `provide` in the helper | Should the helper say `needs`, and the root decide? |
| `missing_provider` | provide a real layer | Which layer does this layer need? Add it to the same `provide`. |
| `ambiguous_provider` | delete one | Is one of them a wrapper (`layer S.Wrap: S needs { S }`)? |
| `layer_captures_borrow` | clone it | Give the layer an owned value (`move`) or a `view`. |
| `effect_kind_mismatch` | rename it | `needs` takes services and bundles. It never takes a layer. |

---

## Layer features

- **State:** `let` steps in the layer body, built on `provide`, dropped in reverse.
- **Parameters:** `layer S.Impl(move cfg: Config): S`. `mut` is refused.
- **Cleanup:** `defer` and `errdefer`, one direct call each.
- **Wrap one operation:** `layer S.Wrap: S needs { S } { fn op(..) { .. } .. }`. The final `..` passes the other operations on. Wrappers stack from left to right: `provide { S.Live, S.Auth, S.Log }` puts `S.Log` nearest to your code.
- **Default:** `service Greeter default Greeter.Plain { .. }` lets `main` ask with `needs { Greeter }`.
- **Group:** `bundle Quiet = { std.sys.Clock.Fixed, Greeter.Plain }`.

---

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| a trait with a fake for tests | a service with two layers |
| a `Context` struct that you pass everywhere | `needs { .. }` |
| `needs` on a function that only computes | read the input at the edge, pass the value in |
| `service FsService` | `service Fs`; layers are `Fs.Live`, `Fs.Memory` |

## Trace

- ↑ where is the edge of the domain? → `blood-m09-domain`
- ↑ which package may touch the host? → `blood-m11-ecosystem`
- ↓ shared state in a layer → `blood-m07-concurrency`
- More: `blood guide effects`
