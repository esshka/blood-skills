---
name: blood-m04-zero-cost
description: "Use for Blood generics, traits, derives, closures and dispatch. Triggers: trait_impl, type_argument, dot_call, type_mismatch, blanket_impl, orphan_impl, overlapping_impl, derive_attr, second_class_closure, unsupported closure, ?Discard, @derive, 'no dyn in Blood', trait vs enum vs service."
user-invocable: false
---

# Abstraction

> **Layer 1: Language Mechanics**

## Core Question

**What changes here: the type, the case, or the outside world?**

| What changes | Use |
|---|---|
| a closed set of cases | `enum` + `match` |
| the type, known at compile time | `<T: Trait>` |
| the implementation, chosen at the program root or in a test | `service` + `layer` → `blood-m08-effects` |
| one step of an algorithm | a closure parameter `T -> R` |

There is **no `dyn`**. There are no associated types and no generic trait methods. Do not try to copy a `Box<dyn Trait>` design.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `trait_impl` | write the `impl` by hand | Is there a `@derive` for it? |
| `type_argument` | add `<T>` at the call | Can the slot have a type? Is the argument `linear` (`?Discard`)? |
| `dot_call` | rename until it works | Find the owner with `blood map --sig`. |
| `blanket_impl` | narrow it a little | `impl<T> Trait for T` is never legal. Write `fn Trait.helper<T: Bound>(x: T)`. |
| `orphan_impl` | move the file | Do you own the trait or the type? If not, wrap the type in a local struct. |
| `derive_attr` | remove the derive | Read the message. `Clone` is built in: never derive it. |
| `second_class_closure` | box the closure | Must you store it? A stored closure cannot capture. |

---

## Generics

<!-- src: skills/blood/examples/tour.blood -->
```blood
pub fn biggest<T: std.Ord + std.Copy>(move a: T, move b: T) -> T { match a.cmp(b) { .Less => b, _ => a } }
```

- Let the arguments fix the type arguments. Write `<T>` only when nothing else does.
- A plain `<T>` on a `fn`, `impl` or `trait` refuses `linear` values. Write `<T: ?Discard>` to accept them.
- `==` uses `std.Eq`, `<` uses `std.Ord`. You cannot overload `+`, `-`, `*`, `/`. Write a named method.
- There is no `as`. Write `x.to_u64()`. A conversion to a smaller integer cuts bits and does not trap.

## Derives

State a fact once. Derive it, do not write a second `match`.

| Need | Derive |
|---|---|
| copy bits | `Copy` (each field must be `Copy`) |
| `==`, `<`, map key, `"$x"` | `Eq`, `Ord`, `Hash`, `Show` |
| JSON | `std.Json` |
| binary codec | `bind.Pack` |
| columns in place of rows | `std.SoA` |
| random test input | `std.Draw` |
| command line, HTTP | `cli.Command`, `http.Api` |
| C header text | `abi.C` (the layout itself comes from `@repr(C)`) |

Implement a trait of a package for your own type:

<!-- src: pkg/http/derive_api_tests.blood -->
```blood
impl Status for ApiTodoErr {
    fn status(e: Self) -> u16 {
        match e {
            ApiTodoErr.Missing { .. } => 404u16,
            ApiTodoErr.Conflict { .. } => 409u16,
        }
    }
}
```

(This file is inside `namespace http`. In your package, write `http.Status`.)

---

## Closures

| Type | Meaning | Can capture | Can be stored |
|---|---|---|---|
| `T -> R` | second-class parameter | yes | no |
| `fn(T) -> R` | function pointer | no | yes |

- Write `xs.filter { x => x.ok }`. For no arguments write `retry() { refresh() }`.
- In an `if`, `while`, `for` or `match` header, put the call in parentheses: `if xs.any({ x => x > 0 }) { .. }`.
- The old `|x| ..` form still parses. Do not write it in new code.

To "store a callback with data", store the data in a struct or an enum, and call a function on it.

---

## Trace

- ↑ a trait with one implementation: delete the trait → `blood-m09-domain`
- ↑ a trait that touches files, network or time: that is a service → `blood-m08-effects`
- ↓ rules for `T` that no trait can say: a refined type → `blood-m05-type-driven`
