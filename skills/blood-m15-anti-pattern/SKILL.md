---
name: blood-m15-anti-pattern
description: "Use to review Blood code or to make it idiomatic: Rust habits, needless clones, swallowed failures, wide needs, old syntax. Triggers: review this .blood file, is this idiomatic Blood, blood lint findings, code smell, refactor Blood, needless_clone, silent_catch, unwired_export, wildcard_enum_match."
user-invocable: false
---

# Anti-Patterns and Review

> **Layer 2: Design Choices**

## Core Question

**Does this line fight the language, or hide a design problem?**

Run the tools first: `blood check`, `blood lint`, `blood test`. Do not report by hand what the linter reports.

---

## Rust and TypeScript habits

| Written | Correct |
|---|---|
| `let mut i = 0` | `let i: u64 = 0` |
| `Some(x)`, `None`, `Ok(x)` as values | `.Some(x)`, `.None`, `.Ok(x)` |
| `a::b::c` | `a.b.c` |
| `x as u8` | `x.to_u8()` |
| `10u8` for a newline | `'\n'` |
| `xs.iter().map(..)` | `for x in xs`, `[f(x) for x in xs]`, `xs.filter { .. }` |
| `\|x\| x + 1` | `{ x => x + 1 }` |
| `a + b` on `str` | `"$a$b"`, or `s.push(b)` |
| `"$user.name"` | `"${user.name}"` |
| `/* .. */` | `//` lines |
| `match x { .Some(_) => true, _ => false }` | `x is .Some(_)` |
| `Vec.new<T>()` | `[]` |
| line that ends with `;` | no `;` |

---

## Design smells

| Smell | Hides | Go to |
|---|---|---|
| many `.clone()` | nobody decided who owns the data | `blood-m01-ownership` |
| `v.get(i)?` in a hot loop | a clone in each round | `blood-m10-performance` |
| `?? 0`, `?? ""`, `catch { _ => () }` | a lost failure | `blood-m06-error-handling` |
| `v[i]` with `i` from outside | a trap that a user can cause | `blood-m06-error-handling` |
| `needs { std.sys.Host }` in a helper | too much access | `blood-m08-effects` |
| `needs` on a pure rule | I/O in the core | `blood-m09-domain` |
| `Shared` with one task | no decision about the owner | `blood-m02-resource` |
| `bool` parameter | two functions in one, or a missing `enum` | `blood-m05-type-driven` |
| `_ =>` on your own `enum` | the next variant will be forgotten | `blood-m05-type-driven` |
| `Map` with keys from a request | slow on purpose by an attacker | `blood-m02-resource` |
| `defer` far below `open` | a leak on `?` | `blood-m12-lifecycle` |
| bare `fn` helper | it is public today | `blood-coding-guidelines` |
| own retry, LRU, CSV, `.env` code | a package already does it | `blood-m11-ecosystem` |

---

## Lints that find real bugs

| Lint | Meaning |
|---|---|
| `silent_catch`, `empty_catch_swallow` | a failure is dropped |
| `assertless_test`, `conditional_assert` | the test proves nothing |
| `sleep_in_test` | use a test clock |
| `unwired_export` | only tests call it: make it `priv` |
| `clone_in_loop`, `needless_clone` | pay once, or not at all |
| `wildcard_enum_match` | name the variants |
| `unused_needs` | remove the access |

`blood lint --fix --dry-run` shows the safe automatic fixes. `blood lint --dead` finds code that nobody reaches.

---

## Review checklist

- [ ] Input from outside goes through `.check(..)`, `get_view`, `checked_*` or `parse_*`. It never traps.
- [ ] Each `fails` row names only failures that the caller can use.
- [ ] No `catch` drops a failure in silence.
- [ ] `needs` is the smallest set. Only roots `provide` host layers.
- [ ] `defer` is on the line after the open.
- [ ] Each `.clone()` has a second owner.
- [ ] New items say `pub` or `priv`.
- [ ] Untrusted map keys use `std.SecureMap`.
- [ ] Protocols, locks and state machines have a model, and a mutant that it catches. → `blood-m16-verification`
- [ ] No `try_explore`, `verify.check` or `verify.simulate` result is dropped.
- [ ] Tests use fake layers: no real clock, disk or network.
- [ ] No cryptography or TLS package on a production path.

Report each finding with file, line, what goes wrong, and the fix. Put trap and leak findings first.

## Trace

- ↑ the same smell in many files is one design problem. Report it once.
- ↓ mechanical change in many files → `blood-navigator`
