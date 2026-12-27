---
name: blood-m09-domain
description: "Use for domain modelling in Blood: entity, value object, aggregate, repository, domain event, invariants, namespace boundaries, pure core and I/O at the edge. Triggers: 'how should I model this in Blood', DDD, business rules, repository, where to put this function."
user-invocable: false
---

# Domain Modelling

> **Layer 2: Design Choices**

## Core Question

**What is this concept, and which rule must always be true for it?**

---

## Concept → Blood

| Concept | Blood | Ownership |
|---|---|---|
| Value object | refined type, or `@derive(Copy, Eq)` struct | copy or clone freely |
| Entity | struct with its own ID type | one owner |
| Aggregate | struct with `priv` fields; its methods are the only way in | the root owns its children |
| Domain event | `enum` with data in the variants | moves to the consumer |
| Domain rule | free pure function: no `needs` | borrows its input |
| Repository, gateway | `service`, with `.Live` and `.Memory` layers | the layer owns the state |
| Workflow | function with `needs` and `fails` | connects the parts |

The signature shows the kind of function. No `needs` means that it only computes (except `std.perf.now_ns()` and `dbg`).

---

## Shape

```
pure core      fn price(cart: Cart, rules: Rules) -> Money          no needs
workflow       fn checkout(..) -> Order needs { Orders } fails { .. }
root           main: provide { Orders.Live } { .. }
test           provide { Orders.Memory } { .. }
```

Read at the edge, compute in the core, write at the edge.

---

## Types and methods

<!-- src: docs/guide/examples.blood -->
```blood
namespace shop.cart
pub struct Line { sku: str, qty: u64 = 1 }
@derive(Copy, Eq, Show) pub enum Status { Open, Paid { at: u64 } }
pub fn Line.total(l: Line) -> u64 { l.qty * 3 }
```

- `Line.total` is a method: `l.total()`. There is no `impl` block for methods.
- A `.clone()` is not equality of entities. Compare IDs, not whole entities.
- `Paid { at: u64 }` keeps the time with the state. A second field `paid_at: Option<u64>` could disagree with the status.

---

## Boundaries

- **One namespace for each concept.** `priv` fields are sealed to the package and the namespace. Another namespace cannot build or change them.
- There are no imports. The path is part of the name: `shop.cart.Line`. So do not write `CartLine`.
- A type that belongs to one other type gets a dotted name: `Order.Draft`, `Order.Error`. A typed ID stays one word: `OrderId`.
- A package is a boundary for host access. Split there when one part needs the network and the other does not. → `blood-m11-ecosystem`

---

## Thinking Prompt

1. What makes two of these "the same"? An ID → entity. All fields → value object.
2. Which rule must never break? Put it in a type or a constructor. → `blood-m05-type-driven` If it is about the order of steps, prove it. → `blood-m16-verification`
3. What must change together? That is one aggregate, with one owner.
4. Who else points to it? Store the ID, not the value and not a `Shared`.

## Trace

| Question | Go to |
|---|---|
| ↑ rules of the field | `blood-domain-*`, or ask the user |
| ↓ who owns the children | `blood-m01-ownership` |
| ↓ fake the repository in a test | `blood-m08-effects` |
| ↓ which failures the domain has | `blood-m13-domain-error` |

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `str` for each ID | an own struct with `priv raw: u32` or `priv raw: u64` |
| a service with one layer and no I/O | a plain function |
| parent links as views | IDs into a `Vec`, `blood-m02-resource` |
| two `bool` fields for one state | one `enum` |
| time or random values in the core | pass them in as parameters |
