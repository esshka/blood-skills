---
name: blood-m01-ownership
description: "Use for Blood ownership, borrow and view problems. Triggers: use_after_move, moved_read_param, move_from_index, view_escapes, region_escape_return, convention_mismatch, not_copyable, ownership_uncertified, view T, view str, move, .clone(), .to_owned() in .blood code."
user-invocable: false
---

# Ownership and Views

> **Layer 1: Language Mechanics**

## Core Question

**Who owns this value, and who only looks at it?**

Blood has one writer or many readers, like Rust. The difference: **you never write a lifetime**. The checker finds where each view points (its *origins*) from the function body. So an edit to a body can break a caller.

---

## The model

| Parameter | Meaning | Call |
|---|---|---|
| `x: T` | read borrow (the default) | `f(x)` |
| `mut x: T` | exclusive borrow, may write | `f(mut x)` |
| `move x: T` | takes the value | `f(move x)` |

- `T` in a parameter does **not** take ownership. This is the largest difference from Rust.
- A dot call supplies `mut` for the receiver: `v.push(x)`.
- `let w = v[0]` is a **view** of `v[0]`, not a copy. A loan ends at the last use of the view.
- `@derive(Copy)` types copy. `linear` types are **consumed** exactly once; you can borrow them many times. All other types move, or you call `.clone()`.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `use_after_move` | clone it | Which of the two uses is the real owner? |
| `moved_read_param` | clone it | Must this function own the value (`move`), or lend a result (`-> view T`)? |
| `view_escapes` | return a clone | Who lives longer, the source or the view? Should the caller own the source? |
| `move_from_index` | clone the element | Do you want to look, to take, or to swap? |
| `region_escape_return` | copy out of the arena | Does the scan belong inside the `provide { std.mem.Arena }` block? |
| `convention_mismatch` | add words until it compiles | Does the signature say what the function does? |
| `not_copyable` | add a bound | Does this generic code need a second owner? |

---

## Clone ladder

Stop at the first step that works.

1. **Borrow**: `v[i]`, `get_view`, `get_view_str`, `view_of`, `for x in xs`.
2. **Move** into the one consumer: `f(move x)`, `Vec.append_move`, `for x in move xs`.
3. **Swap out**: `std.mem.take(mut x)`, `std.mem.replace(mut x, move v)`, `Vec.take`, `Vec.replace`.
4. **Own what a view shows**: `.to_owned()` for `view T`, `.to_vec()` for a slice.
5. **`.clone()`**: only when there are really two owners.

The short names often clone. `v.get(i)`, `Map.get`, `v.filter`, `v.find`, `Map.keys` all clone. See the table in `official/references/traps.md` (in `blood-router`).

---

## Patterns

A result that borrows from its inputs. No lifetime is necessary:

<!-- src: site/examples.blood -->
```blood
fn longer(x: str, y: str) -> view str {
    if x.len() >= y.len() { x } else { y }
}
```

A live view locks its place, not the places next to it:

<!-- src: docs/features/examples/ownership-spec/r4.blood -->
```blood
pub fn play(mut g: Game) -> u64 {
    let n = g.name
    g.score += 1
    n.len()
}
```

A `mut` call conflicts only with what the callee changes. Rust refuses this one:

<!-- src: docs/features/examples/ownership-spec/r5.blood -->
```blood
pub fn advance(mut g: Game) { g.score += 1 }
/// `advance` changes only `g.score`, so a view of `g.name` survives the call.
/// Refused twin (`live_view` via `rename`): `r5_refused.blood`.
pub fn play(mut g: Game) -> u64 {
    let n = g.name
    advance(mut g)
    n.len()
}
```

---

## Where a view can go

| Keep it in | Allowed | Write |
|---|---|---|
| a local | until its last use | `let w = v[0]` |
| a result | yes, the source stays locked in the caller | `-> view T` |
| a struct field | yes | `place: view Place` |
| a `Vec` | yes | `Vec<view str>` |
| a stored closure | no | pass the closure straight to a call |

`Vec<str>` holds only owned text. `s[a..b]` is a view: write `s[a..b].clone()` to keep it.

---

## Trace Up ↑

| It keeps coming back | Go to | Question |
|---|---|---|
| `use_after_move` | `blood-m09-domain` | Is this one entity, or a value that many can hold? |
| `view_escapes` | `blood-m02-resource` | Should the data be in an arena, with IDs in place of views? |
| `live_view` | `blood-m03-mutability` | Can the read and the write be two steps? |

## Trace Down ↓

```
"only read it"              → x: T
"change it in place"        → mut x: T
"keep it or consume it"     → move x: T
"lend part of an input"     → -> view T
"many owners across tasks"  → Shared<T>, blood-m07-concurrency
```

---

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `move` on a parameter that you only read | drop `move` |
| `.clone()` after `to_str()` | `to_str()` already returns an owned `str` |
| `.clone()` on a map key for `contains` or `remove` | they borrow the key |
| `let tail = s[a..b]` in a hot path | `let tail: view str = s[a..b]` does not allocate |

**Known bug in v0.0.24:** a `?` temporary inside a loop can get a false `view_escapes`. Bind it with `let` first.

More: `blood guide ownership`.
