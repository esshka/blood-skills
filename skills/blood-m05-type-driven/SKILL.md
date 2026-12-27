---
name: blood-m05-type-driven
description: "Use for type-driven design in Blood: refined types (type X = u8 where ...), sealed priv fields, enums in place of bool flags, linear types as protocol states, requires/ensures. Triggers: contract_violation_static, totality_violation, privacy_violation, sealed_field_write, sealed_field_read, non_exhaustive_match, invalid state, newtype, validation in .blood code."
user-invocable: false
---

# Type-Driven Design

> **Layer 1: Language Mechanics**

## Core Question

**Can the compiler make the bad state impossible?**

---

## Tools, strongest first

| Need | Tool | Checked |
|---|---|---|
| only some states exist | `enum` | at compile time |
| a number in a range | `type T = u8 where ..` | at compile time if it can prove it, or at the constructor |
| an invariant across fields | `priv` fields + a constructor | at compile time (nobody else can build it) |
| "you must finish this" | `linear struct` | at compile time |
| a rule on one call | `requires`, `ensures` | at run time, it traps |

`requires` and `ensures` are run-time contracts. They are not a proof. Do not use them for bad user input: a trap stops the program. For a rule about the order of steps, use a model → `blood-m16-verification`.

---

## Refined types

<!-- src: site/Refinements.blood -->
```blood
type Month = u8 where self >= 1 && self <= 12

fn quarter(m: Month) -> str {
    match m {
        1 | 2 | 3 => "Q1"
        4 | 5 | 6 => "Q2"
        7 | 8 | 9 => "Q3"
        10 | 11 | 12 => "Q4"
    }
}
```

The `match` needs no `_` arm. A guard proves the range:

<!-- src: site/Refinements.blood -->
```blood
pub fn quarter_of(n: u8) -> Option<str> {
    if n >= 1 && n <= 12 {
        .Some(quarter(n))
    } else {
        .None
    }
}
```

| Form | Result |
|---|---|
| a literal, or a value behind a guard | proved, no check at run time (unsigned base types) |
| `Month.check(n)` | `Option<Month>`: **use this for input from outside** |
| `Month(n)` | traps if the rule is broken |

---

## Enums for states

Two `bool` fields allow four states. If only three are real, write three:

<!-- src: docs/guide/examples.blood -->
```blood
@derive(Copy) pub enum Door { Open, Closed, Locked }
```

Name each variant in a `match`. A `_` arm hides the next variant that somebody adds.

## Sealed fields

Mark the field `priv`. Then only the same package **and** the same namespace can build, change or destructure the struct. Give a constructor that returns `Option` or declares `fails`. For an ID, wrap `priv raw: u32` in its own struct, so that a user ID cannot go where an order ID goes.

## Protocol states

Make each state its own `linear` type. A transition takes the old state by `move` and returns the new one. The compiler then refuses a forgotten step (`linear_not_consumed`) and a repeated step (`use_after_move`).

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `type_mismatch` on a refined type | call `Month(n)` | Where does `n` come from? If from outside, use `.check(n)`. |
| `privacy_violation`, `sealed_field_write` | remove `priv` | Which operation is missing on the owner type? |
| `sealed_field_read` | make the field `pub` | Is a `pub` method the real contract? |
| `non_exhaustive_match` | add `_` | What must the program do for the new case? |
| `totality_violation` | simplify until it passes | Is this rule a check, or is it work? Keep it pure, with no recursion and no `fails`. |

---

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `bool` mode parameter | `@derive(Copy) enum` |
| `0`, `""` or `MAX` for "nothing" | `Option<T>`; a refined type can give `Option` for free |
| the same check in five functions | check once, then pass the refined type |
| a comment that says "must call `finish`" | `linear struct` |
| a secret in a `str` | `std.Redacted` |

## Trace

- ↑ which states are real? → `blood-m09-domain`
- ↓ a constructor that can fail → `blood-m06-error-handling`
- ↓ `linear` in detail → `blood-m12-lifecycle`
- → a rule that no type can hold → `blood-m16-verification`
