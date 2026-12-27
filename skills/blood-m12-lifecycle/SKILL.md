---
name: blood-m12-lifecycle
description: "Use for resource lifetime in Blood: linear types, defer, errdefer, file descriptors, connection pools, stateful layers, transactions, graceful shutdown. Triggers: linear_not_consumed, linear_copy, jump_out_of_defer, resource leak, 'Drop/RAII in Blood', 'destructor in Blood', close, release, std.os.Fd."
user-invocable: false
---

# Resource Lifecycle

> **Layer 2: Design Choices**

## Core Question

**Who closes this, and what if a step before the close fails?**

Blood has **no `Drop` trait and no destructor of your own**. Memory frees itself. Everything else that must end is `linear`, and the compiler refuses code that forgets it.

---

## Select the tool

| Lifetime | Tool |
|---|---|
| memory only | nothing; the owner frees it after the last use |
| one function | open, then `defer` close on the next line |
| only undo on failure | `errdefer` |
| the whole program, or one `provide` block | a stateful layer |
| many short uses of a costly thing | the `pool` package |
| many tasks | `Shared<T>`; the last `release` ends it |

---

## defer

<!-- src: skills/blood/examples/defer.blood -->
```blood
priv fn write_line(path: str, line: str) needs { std.sys.Fs } fails { std.sys.IoError } {
    let fd = std.sys.Fs.open(path, std.sys.OpenHow.Truncate)?
    defer std.sys.Fs.close_quiet(move fd)
    std.sys.Fs.write_all(fd, line)?
}
```

`fd` is usable after the `defer`, although the `defer` says `move`. The move happens at the exit.

Order: last in, first out. `errdefer` runs only on failure:

<!-- src: skills/blood/examples/defer.blood -->
```blood
priv fn deferred_log(mut log: Vec<u64>, should_fail: bool) fails { std.NotFound } {
    defer log.push(1)
    defer log.push(2)
    errdefer log.push(3)
    if should_fail { fail std.NotFound {} }
}
```

Success gives `2, 1`. Failure gives `3, 2, 1`.

| Exit | `defer` runs | `errdefer` runs |
|---|---|---|
| end of block, `return`, `break`, `continue` | yes | no |
| `fail`, `?` | yes | yes |
| **a trap** | **no** | **no** |

---

## Quiet close or checked close

`close_quiet` ignores an error. For data that must be safe, a failed close is a failed write.

| Need | Use |
|---|---|
| survive a power loss | `std.sys.Fs.write` (flush + atomic rename), or `std.sys.Fs.write_durable` |
| never a half-written file, but fast | `std.sys.Fs.write_atomic`; it does **not** flush to the disk |
| you hold an open `Fd` | `defer close(move fd)?`, so that the failure goes up |

---

## linear types

- Consume it exactly once: pass it on, or end it. You can borrow it many times.
- Standard ones: `std.os.Fd`, `std.sync.Shared<T>`, `std.sync.Mutex<T>`, `std.sync.Channel<T>`, `Task<T, E>`.
- `if x is .Some(v)` on an `Option` with a linear value only borrows. Write `if move x is .Some(v)`.
- Generic code must say `<T: ?Discard>` to accept one.
- Write your own `linear struct` for a transaction, a lease or a protocol step. Then give two ends: `commit(move t)` and `rollback(move t)`.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `linear_not_consumed` | add a close at the end | Which exit misses it? Usually a `?` between open and `defer`. |
| `linear_copy` | clone it | Do two parts need it? Then one owns it, and the other borrows it. |
| `jump_out_of_defer` | remove the `?` | Handle the cleanup error inside the action. |

If you return a linear value, a `defer ..?` that can fail is refused: a failed cleanup would lose the value.

---

## Layers as owners

A layer can open in a `let` step and close in a `defer` step. All code in the `provide` block then shares it, and nobody else closes it. → `blood-m08-effects`

## Shutdown

`main` waits for signals with `std.sys.Signals`, stops the intake, lets the open work finish, then leaves the `provide` block. A task scope that you cancel ends its tasks before the block ends. → `blood-domain-web` for servers

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `defer` ten lines after `open` | the next line |
| a `closed: bool` field | `linear struct` |
| cleanup that must run after a trap | it cannot. Write files with `write_atomic`, and recover at the next start. |
| a pool for a cheap value | create it for each use |

## Trace

- ↑ what is one unit of work? → `blood-m09-domain` · ↓ `Shared` rules → `blood-m02-resource`
