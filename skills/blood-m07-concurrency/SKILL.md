---
name: blood-m07-concurrency
description: "Use for Blood tasks and parallelism: scope, fork, all, race, race_ok, with_timeout, par_map, Channel, Mutex, Atomic, Shared, CancelToken, PoolTasks. Triggers: worker_violation, loop_move_capture, missing std.tasks.Tasks, deadlock, 'async/await in Blood', 'goroutine in Blood', cancel, thread."
user-invocable: false
---

# Concurrency

> **Layer 1: Language Mechanics**

## Core Question

**Who waits for this task, and what do the tasks share?**

Blood has **no `async` and no `await`**. A function that starts tasks says `needs { std.tasks.Tasks }`. Tasks live inside a block, and the block joins them. A task cannot outlive its scope.

`main` and tests supply the tasks: `provide { std.tasks.PoolTasks } { .. }`.

---

## Decision

```
CPU work on many items          → std.tasks.par_map, par_for, par_for_chunks_mut
Uneven items                    → std.tasks.par_map_dynamic
A fixed set, need all results   → all { a(), b() }          first failure cancels the others
Need the first answer           → race { .. }               first result or failure wins
Need the first success          → race_ok { .. }            failures do not cancel
A limit on tasks                → scope(max_concurrency = N) { fork { .. } }
A time limit                    → with_timeout(d) { .. }    fails std.tasks.Timeout
```

---

## Patterns

Two results at once:

<!-- src: skills/blood/examples/concurrency.blood -->
```blood
priv fn conc_add(x: u64, y: u64) -> u64 needs { std.tasks.Tasks } {
    let (a, b) = all { x * 2, y + 3 }
    a + b
}
```

A limit, with one result for each task:

<!-- src: site/Concurrency.blood -->
```blood
    scope(max_concurrency = 2) {
        let a = fork { fetch(.East)? }
        let b = fork { fetch(.Eu)? }
        let c = fork { fetch(.West)? }
        let d = fork { fetch(.Asia)? }
        (a.join(), b.join(), c.join(), d.join())
    }
```

`N` in `scope(max_concurrency = N)` must be a literal. For a run-time limit use `std.tasks.for_n_bounded`.

Data parallel work, in order:

<!-- src: skills/blood/examples/par_bytes_tests.blood -->
```blood
pub fn total_set_bits(bytes: [u8]) -> u64 needs { std.tasks.Tasks } {
    let counts = std.tasks.par_map(bytes, popcount)
    let sum = 0
    for c in counts { sum += c }
    sum
}
```

---

## What can cross a task

| Marker | Near Rust | Meaning |
|---|---|---|
| `std.Portable` | `Send` | the value can move to another task |
| `std.Shareable` | `Sync` | many tasks can look at it |

The compiler finds both from the parts of the type. You never write an `impl`.

| Share | Use |
|---|---|
| nothing, pass messages | `std.sync.Channel<T>` with `ch.sink()` |
| read-only data in one scope | borrow it into `fork` |
| read-only data that outlives the scope | `Shared<T>`: call `x.share()` **inside** `fork { .. }` |
| a number | `std.sync.Atomic<T>` |
| a structure | `std.sync.Mutex<T>`; borrow it in the scope, or use `Shared.new_mutex` |

A service that a `par_map` or `par_for` callback reaches must be a `shareable service`. In a `fork`, a plain service is enough if its layer holds only `Shareable` and `Portable` state. A C service must be a `shareable extern service`.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `worker_violation` | wrap it in `Shared` | Must the task own this? A move of an outer local into `fork` is refused: borrow it, send it through a channel, or `share()` it. |
| `loop_move_capture` | clone in the loop | Is it one value for all rounds, or one for each? |
| `linear_not_consumed` on a `Task` | add `cancel` | Who needs the result? `join`, `join_ok` or `cancel` each handle once. |
| `service_wiring` for `Tasks` | `provide` it in a helper | Only the root supplies `PoolTasks`. Helpers say `needs`. |

---

## Hangs

- Close the inputs before you join. A receiver waits until the channel is closed and empty.
- A blocked sender and a join on it is a deadlock. Drain bounded outputs first.
- Cancel wakes `sleep`, `Channel.recv`, `Channel.send` and most socket waits. It does **not** wake `Semaphore.acquire` or `Latch.wait`. Use the `_timeout` forms.
- A `Mutex` that you lock twice in one task traps.
- On WebAssembly all tasks run in turn on one thread.

## Test it

`provide { std.tasks.Tasks.Deterministic }` gives the same order each time. Use `blood test --engine vm` for virtual time. To try many orders, give the test a `(seed: u64)` parameter and run `blood test --engine vm --seeds 100`. → `blood-testing`

Seeds find some bad orders. A model visits all of them, and finds deadlocks. For your own lock, queue or cancel protocol, write the model first → `blood-m16-verification`

## Trace

- ↑ HTTP handler → `blood-domain-web` · ↑ slow → `blood-m10-performance`
- ↓ locks and `mut` → `blood-m03-mutability` · ↓ cleanup on cancel → `blood-m12-lifecycle`
- More: `blood guide concurrency`
