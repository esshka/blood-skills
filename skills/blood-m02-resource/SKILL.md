---
name: blood-m02-resource
description: "Use to select storage in Blood: Vec, buf, Box, str, Bytes, Shared, Arena, Map, SecureMap, OrderedMap, recursive types, graphs, shared ownership. Triggers: unsupported_type on a recursive struct, 'where is Rc/Arc/Weak/RefCell in Blood', Shared<T>, std.mem.Arena, HashDoS, which map."
user-invocable: false
---

# Storage and Handles

> **Layer 1: Language Mechanics**

## Core Question

**How many owners does this data have, and how long does it live?**

Blood has no garbage collector and no hidden reference counts. Each heap buffer has one owner. Sharing is explicit, and only some types do it.

---

## Decision

```
One owner?
├─ fits in the struct            → plain field
├─ many of the same              → Vec<T>
├─ recursive struct              → Vec<T> or Box<T>   (Option alone is not enough)
├─ recursive enum                → write it directly
└─ graph, cycles, parent links   → one Vec per node kind + typed IDs

Many owners across tasks?
├─ read only                     → Shared<T>
├─ one counter or flag           → Shared<Atomic<T>>
└─ mutable                       → Shared<Mutex<T>>

Only for one computation?        → provide { std.mem.Arena } { .. }
```

---

## Quick Reference

| Type | Owners | Notes |
|---|---|---|
| `Vec<T>` | one | wraps a 24-byte `buf<T>` |
| `str` | one | UTF-8, up to 23 bytes inline with no allocation |
| `std.bytes.Bytes` | one | growable bytes; use it to build output |
| `Box<T>` | one | one heap value: `.view()`, `.set(x)`, `.take()`; `.get()` clones |
| `std.sync.Shared<T>` | many | atomic count, **linear**: end each handle with `release` (`release_mutex` for a `Shared<Mutex<T>>`, `release_atomic` for a `Shared<Atomic<T>>`). `x.share()` inside `fork` makes one more handle. |
| `std.sync.Channel<T>` | many | see `blood-m07-concurrency` |
| `[T; N]` | one | fixed size, borrows as `[T]` |

### Maps

| Need | Use |
|---|---|
| default | `Map<K, V>`, `Set<T>` |
| stable order after `.remove` | `std.OrderedMap<K, V>` |
| **keys from outside** (network, files, users) | `std.SecureMap<K, V>`; it needs `std.sys.Random` |
| keys from outside, in a package with `caps: []` | `std.BTreeMap` |
| byte keys | `Map<Vec<u8>, V>` with `index_of_slice` |

`Map`, `Set` and `std.OrderedMap` use a hash with no seed. A hostile caller can choose keys that collide.

---

## From Rust

| Rust | Blood |
|---|---|
| `Rc<T>` | no equivalent: use one owner, or IDs into a `Vec` |
| `Arc<T>` | `Shared<T>`, but you must release it |
| `Weak<T>` | no equivalent: use IDs |
| `RefCell` | no equivalent: pass `mut`, or use `Mutex` |
| `Cell` | `std.cell.Cell<T>` for a `Copy` value on one thread; first try `mut` or `Atomic` |
| `Cow<str>` | return `view str`, or an owned `str` |
| `Box<dyn Trait>` | an `enum`, or a service (`blood-m04-zero-cost`) |

---

## Pattern: arena scope

The slice lives only inside the block. The number goes out:

<!-- src: skills/blood/examples/idioms.blood -->
```blood
pub fn sum(n: u64) -> u64 {
    provide { Arena } {
        let xs: [u64] = std.slice.new(n, 2)
        let t = 0
        for i in 0..xs.len() {
            t += xs[i]
        }
        t
    }
}
```

## Pattern: graph with IDs

Put each node kind in one `Vec`. Give each arena its own ID type that wraps `priv raw: u32`. An edge is an ID, not a view and not a `Box`. This removes cycles, clones and most `live_view` errors.

---

## Error → Design Question

| Problem | Do not just | Ask |
|---|---|---|
| `unsupported_type` on a struct that contains itself | wrap it in `Option` | Is this a tree (`Vec`, `Box`) or a graph (IDs)? |
| `linear_not_consumed` on a `Shared` | release it in a random place | Who holds the last handle? → `blood-m12-lifecycle` |
| `heap_budget_exceeded` | raise the budget | Can you reuse a buffer with `.clear()`? |

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `Shared<T>` with one task | plain ownership |
| `Map` for a few fixed keys | an `enum`, or a `const` table |
| parallel `Vec`s | one `Vec` of rows, or `@derive(std.SoA)` |
| `v.remove(0)` in a loop | `std.VecDeque`, or `for x in move v` |

## Related

`blood-m01-ownership` · `blood-m03-mutability` · `blood-m10-performance` · `blood guide bytes`
