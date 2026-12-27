---
name: blood-m03-mutability
description: "Use for Blood mutation and aliasing problems. Triggers: live_view, call_aliases, aliased_call_arguments, aliased_loop_source, cannot_mutate_immutable_borrow, invalid_inout_argument, invalid_place, mut_place_empty, old_syntax on let mut, 'my change to rows[i] is lost', interior mutability in .blood code."
user-invocable: false
---

# Mutability

> **Layer 1: Language Mechanics**

## Core Question

**Who may change this place, and who looks at it at that moment?**

---

## Rules

1. `let` is mutable. `let mut` is refused (`old_syntax`).
2. A parameter is read-only unless it says `mut`. Say `mut` at the call too: `bump(mut n)`.
3. While a view is live, its place is locked. Fields beside it are not.
4. A loan ends at the **last use** of the view, not at the end of the block.
5. The arguments run before the call takes `mut`. So `v.push(v.len())` works.
6. You may move a field out of a `mut` place, but you must fill it again before each exit.

---

## The silent trap

This compiles and does nothing to `rows`:

<!-- src: docs/features/examples/ownership-spec/r6.blood -->
```blood
pub fn bump_local(mut rows: Vec<Row>, i: u64) {
    let r = rows[i]
    r.n = r.n + 1
}
```

`r.n = ..` changes a local copy. Write through the place:

<!-- src: docs/features/examples/ownership-spec/r6.blood -->
```blood
pub fn bump(mut rows: Vec<Row>, i: u64) { rows[i].n = rows[i].n + 1 }
```

Or use `for x in mut xs { .. }` to edit each element.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `live_view` | clone the view | Can the last read come before the write? |
| `cannot_mutate_immutable_borrow` | add `mut` everywhere | Should this function change its input, or return a new value? |
| `aliased_call_arguments`, `call_aliases` | clone one argument | Compute one argument into a local first. Do both really point to the same place? |
| `aliased_loop_source` | clone the collection | Collect the changes, then apply them after the loop. Or `retain`. |
| `invalid_inout_argument` | wrap it in a block | Bind the value first: `let x = g()?`, then `f(mut x)`. |
| `mut_place_empty` | put a dummy value back | Use `std.mem.take` or `std.mem.replace`. |

---

## Swap a field

Move a field out, then fill it. No `std.mem.replace` is necessary:

<!-- src: docs/features/examples/ownership-spec/r8.blood -->
```blood
pub fn swap_out(mut p: Pair) -> str {
    let old = keep(move p.a)
    p.a = "new"
    old
}
```

You cannot do this with an element: `move v[i]` is `move_from_index`. Use `Vec.replace` or `Vec.take`.

---

## Shared mutation

There is no `RefCell`. `std.cell.Cell<T>` holds a `Copy` value on one thread, for example a counter in a layer. You cannot write `@interior_mut` yourself: it is only for `std` and the compiler.

| Need | Use |
|---|---|
| one owner, callers change it | `mut` parameter |
| many tasks, one number | `std.sync.Atomic<T>` |
| many tasks, a structure | `std.sync.Mutex<T>` with `.with { mut v => .. }` |
| state behind a service | a stateful layer, `blood-m08-effects` |

A `Mutex` traps if the same task locks it again. An ordinary `fail` unlocks it and **keeps** the changes that you made before the failure.

---

## Trace

- ↑ `live_view` three times on one struct: split the struct. The two parts have different jobs. → `blood-m09-domain`
- ↑ a lock that everybody waits for → `blood-m07-concurrency`
- ↓ a new value in place of a change: `Row { n: 6, ..old }`

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `mut` parameter used as a second return value | return a tuple or a struct |
| `Mutex` with one task | `mut` |
| a `bool` flag that is set in one place and reset in another | pass the value down, return facts up |
