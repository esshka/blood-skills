---
name: blood-m14-mental-model
description: "Use to explain or learn Blood, or to port code to it from Rust, Go, TypeScript, Python or C. Triggers: 'how does Blood work', 'why does Blood refuse this', learn Blood, compare Blood and Rust, port Rust to Blood, Go developer, mental model of views, needs, linear."
user-invocable: false
---

# Mental Models

> **Layer 2: Design Choices**

## Core Question

**Which wrong picture from another language causes the confusion?**

---

## Six pictures

| Concept | Picture |
|---|---|
| parameter `x: T` | you **show** a book; you keep it |
| `move x: T` | you **give** the book away |
| view | a bookmark; nobody may change that page while you still read it |
| `needs { S }` | a door that the function must ask to open; the root holds the keys |
| `fails { E }` | the list of things that can go wrong, printed on the box |
| `linear` | a rented car; you must return it once |

---

## From Rust

| Rust | Blood |
|---|---|
| `fn f(x: T)` **takes** x | `fn f(x: T)` **borrows** x; `move x: T` takes it |
| `&mut x` | `mut x`, in the signature and at the call |
| `let mut` | `let` |
| lifetimes `'a` | nothing to write; sometimes `from { a, b }` |
| `impl T { fn m(&self) }` | `fn T.m(t: T)` |
| `use a::b;` | no imports; write `a.b.name` |
| `Result<T, E>` + `?` | `-> T fails { E }` + `?` |
| `x?` changes the error type with `From` | no conversion; list both types, or catch and `fail` |
| `unwrap()` | `let .Some(v) = o else { .. }`, `?`, `??` |
| `panic!`, `catch_unwind` | a trap ends the process |
| `Drop` | `linear` + `defer` |
| `Rc`, `RefCell`, `Weak` | none; IDs into a `Vec` |
| `dyn Trait` | `enum`, or `service` + `layer` |
| `async fn`, tokio | plain `fn` + `needs { std.tasks.Tasks }` |
| `as` | `.to_u64()` |
| `usize` | `u64` |
| `Some(x)` in an expression | `.Some(x)` |
| `#[derive(Clone)]` | built in; never derive it |
| closures `\|x\| ..` | `{ x => .. }` |
| `loop` with `let mut i` | `loop (i: u64 = 0) { .. continue(i + 1) }` |
| overflow wraps in release | overflow traps in release too |

## From Go

| Go | Blood |
|---|---|
| garbage collector | one owner; the compiler frees |
| `if err != nil` | `?`; the failures are in the signature |
| interface | `service` for the outside world, trait for types |
| `go f()` | `fork` inside `scope`; no task outlives the scope |
| `context.Context` for cancel | the scope cancels; `std.tasks.scope_token()` |
| `defer` at function end | `defer` at **block** end |
| zero values | never automatic: declared field defaults, or `@derive(Default)` |

## From TypeScript or Python

| There | Blood |
|---|---|
| assignment shares the object | it moves, copies plain bits, or makes a view |
| `throw` anything | `fail` a type that the signature lists |
| `null`, `undefined`, `None` | `Option<T>` |
| `await` | nothing; the call waits |
| read a file anywhere | only with `needs { std.sys.Fs }` |
| mock a module | provide another layer |
| `number`, `int` | sized integers that trap on overflow |

---

## What each refusal protects

| Refusal | Without it |
|---|---|
| `live_view` | you read memory that moved |
| `use_after_move` | two owners free one buffer |
| `linear_not_consumed` | a file stays open |
| `service_wiring` | a library reads your files, and you do not know |
| `unhandled_failure` | the error disappears |

---

## Explain it well

1. Start with the picture, then show one small example from `official/examples/`.
2. Say which picture from the old language is wrong.
3. Say what the rule protects.

## Learning order

`blood guide` → `official/examples/tour.blood` → `blood-m01-ownership` → `blood-m06-error-handling` → `blood-m08-effects` → `blood-m07-concurrency`

## Trace

- ↓ port code: write the types and signatures first, run `blood check`, then the bodies.
- ↓ Rust habits in the result → `blood-m15-anti-pattern`
