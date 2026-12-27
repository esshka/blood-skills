---
name: blood-m06-error-handling
description: "Use for Blood failures and traps: fails rows, ?, ??, try/catch, Option, Result, assert. Triggers: unhandled_failure, undeclared_failure, unreachable_catch_arm, invalid_error_type, invalid_pattern_guard, integer_overflow, bounds_check, blood trap, blood failure, 'throw in Blood', 'unwrap in Blood'."
user-invocable: false
---

# Failures and Traps

> **Layer 1: Language Mechanics**

## Core Question

**Is this absence, a failure, or a bug?**

| It is | Use | The caller |
|---|---|---|
| normal absence | `Option<T>` | handles `.None` |
| something that can go wrong | `fails { E }` | catches it, or passes it on |
| an outcome that you store or send | `Result<T, E>` | matches on it |
| a bug | `assert`, `requires`, `v[i]` | cannot catch it: **a trap ends the process** |

A trap exits with 101 and skips `defer`. So input from outside must never reach `v[i]`, `+` on unchecked numbers, or `Month(n)`.

---

## Syntax

The return type comes before `needs` and `fails`.

<!-- src: docs/guide/examples.blood -->
```blood
@derive(Copy, Show) struct TooBig { n: u64 }

fn checked(n: u64) -> u64 fails { TooBig } {
    if n > 100 { fail TooBig { n } } else { n }
}

fn use(x: u64) -> u64 {
    let a = try { checked(x)? } catch { TooBig { .. } => 100 }
    a + (checked(x) ?? 100)
}

pub fn main() -> u8 needs { std.sys.Stdio } {
    try { let _ = checked(200)?; 0 } catch { e => { std.sys.Stdio.eprintln("app: $e"); 1 } }
}
```

| Form | Meaning |
|---|---|
| `fail E { .. }`, `fail .NotFound` | raise |
| `f()?` | pass the failure up |
| `f() ?? v` | a default for each failure, or for `.None` |
| `try { .. } catch { A { .. } => x, _ => ? }` | handle some, pass the rest on |
| `try f()` | turn one failure type into `Result<T, E>` |
| `let .Some(v) = o else { return }` | leave early |

`?` on an `Option` works only in a function that returns an `Option`. Tests infer their `fails` row.

---

## Error → Design Question

| Code | Do not just | Ask |
|---|---|---|
| `unhandled_failure` | write `?? 0` | Can the caller do something useful? Then add it to `fails`. |
| `undeclared_failure` | widen the row | Does this function own that failure, or does it leak a detail? |
| `unreachable_catch_arm` | delete it | Did the callee change its contract? |
| `invalid_error_type` | wrap it in a `str` | Name a struct or an enum. |
| `invalid_pattern_guard` | move the test out | Keep the guard read-only. Put the effect in the arm. |

---

## Traps and their safe forms

| Trap | Comes from | Safe form |
|---|---|---|
| `bounds_check` | `v[i]` | `v.get_view(i)` (borrows), `v.get(i)?` (clones) |
| `integer_overflow` | `+ - *` in **all** builds | `checked_add`, or `wrapping_add` on purpose |
| `division_by_zero` | `/`, `%` | `checked_div` |
| `utf8_boundary` | `s[a..b]` | `.is_char_boundary(i)`, `.chars()` |
| `requires_violation` | a broken contract | check before the call |

Integer conversions do not trap. `to_u8()` cuts bits. Clamp first: `std.num.clamp(n, 0, 255).to_u8()`.

---

## Rules

- Name the expected error types. End with `_ => ?`. The lints `silent_catch` and `empty_catch_swallow` warn when you drop a failure.
- In a `catch`, write the full type: `Error.NotFound`, not `.NotFound`.
- An uncaught failure in `main` prints only the type name. Catch it there and print a useful message.
- `defer` runs on `fail` and `?`. `errdefer` runs only on failure. → `blood-m12-lifecycle`

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `catch { _ => () }` | name the type, or pass it on |
| one `Error` with a `str` message | an `enum` with one variant for each condition |
| `Result` as the return type everywhere | `fails { E }`; keep `Result` for stored outcomes |
| `x ?? 0` on a parse of user input | tell the user what was wrong |

## Trace

- ↑ who recovers, and how? → `blood-m13-domain-error`
- ↑ can the type make the failure impossible? → `blood-m05-type-driven`
- More: `blood guide effects`, `blood guide traps`
