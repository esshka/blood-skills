---
name: blood-router
description: "Use FIRST for all work in the Blood programming language (blood-lang.org): writing, reviewing, debugging or designing .blood code, package.blood or workspace.blood, the blood CLI, a Blood diagnostic, or a question about Blood. It selects the right blood-* skill. Triggers: Blood language, blood-lang, .blood file, blood check, blood test, blood build, blood pkg, needs/fails/provide, @derive, verify.spec, prove an invariant, view_escapes, live_view, service_wiring."
---

# Blood Router

> **Baseline:** Blood v0.0.24, docs of 2026-12-26. Blood is pre-alpha: syntax and APIs change in each release.

## Before you write Blood

1. **Do not write Blood from memory, and do not guess from Rust.** Many forms look like Rust and are refused.
2. Run `blood --version`. If `blood` is missing, say so. Ask before you install it (`blood-learner`).
3. Read the "Write this" table and the `std` signatures in `official/guide.md` before the first line of code.
4. When sources disagree, trust them in this order:
   1. the compiler: `blood check`, `blood show --sig SYM`, `blood map --sig 'std.text.*'`
   2. `blood guide TOPIC`: it matches the installed version
   3. `official/`: a copy of Blood's own skill
   4. the `blood-*` skills: they help you decide, they do not define the language

If you cannot run the compiler, tell the user that the code is not compiled.

## Work loop

```
design → state the invariant, then select the check (below)
edit → blood test [-k TEXT] [FILE]      repeat; it checks what the tests reach
done → blood check && blood lint        once; also covers code with no tests
binary → blood build                    once
```

Exit code `2` from `blood test` means that no test ran: no match, a wrong flag, or no project. That is not a pass.

## Types, ownership, proof

Blood gives an agent three checks. Use all three, in this order:

| Check | Shows | Skill |
|---|---|---|
| types | a bad **value** cannot exist | `blood-m05-type-driven` |
| ownership | a bad **use** of memory or a resource cannot exist | `blood-m01-ownership`, `blood-m12-lifecycle` |
| `verify` | a bad **order of steps** cannot occur in the model, and the code follows the model | `blood-m16-verification` |

The first two always run. **The third one runs only if you write it.** Load `blood-m16-verification` before you write code with states, two or more actors, retry, cancel or recovery, a codec, or a fast version of simple code. For other code, normal tests are enough.

## Three layers

Do not answer from one layer only. Find the layer where the question starts, then trace.

```
Layer 3: Domain constraints (WHY)      blood-domain-*
Layer 2: Design choices (WHAT)         blood-m09 … blood-m15
Layer 1: Language mechanics (HOW)      blood-m01 … blood-m08, blood-m16
```

| The user has | Start at | Trace |
|---|---|---|
| A diagnostic code | Layer 1, table below | UP: which design caused it? |
| "How do I design …" | Layer 2 | UP to the domain, then DOWN |
| "Build a CLI / server / UI" | Layer 3 | DOWN |
| "Is this correct?", "Can this deadlock?" | `blood-m16-verification` | UP: which rule must hold? |
| "It is slow" | `blood-m10-performance` | measure first |
| "Is this idiomatic?" | `blood-m15-anti-pattern` | DOWN to the rule |

**Load two skills when a domain word is present**: the domain skill and the Layer 1 skill.
Example: `worker_violation` in an HTTP handler needs `blood-m07-concurrency` and `blood-domain-web`.

**Three strikes:** if the third fix for the same diagnostic fails, stop. The design is wrong, not the line. Go up one layer.

## Diagnostic → skill

The full list, with a fix for each code, is in `official/references/errors.md`.

| Code | Skill |
|---|---|
| `use_after_move`, `moved_read_param`, `move_from_index`, `view_escapes`, `region_escape_return`, `not_copyable`, `convention_mismatch` | `blood-m01-ownership` |
| `linear_not_consumed`, `linear_copy`, `jump_out_of_defer` | `blood-m12-lifecycle` |
| `live_view`, `call_aliases`, `aliased_call_arguments`, `aliased_loop_source`, `cannot_mutate_immutable_borrow`, `invalid_inout_argument`, `mut_place_empty` | `blood-m03-mutability` |
| `trait_impl`, `type_argument`, `dot_call`, `blanket_impl`, `orphan_impl`, `overlapping_impl`, `derive_attr`, `second_class_closure` | `blood-m04-zero-cost` |
| `privacy_violation`, `sealed_field_write`, `non_exhaustive_match`, `contract_violation_static`, `totality_violation` | `blood-m05-type-driven` |
| `unhandled_failure`, `undeclared_failure`, `unreachable_catch_arm`, `invalid_error_type`, `invalid_pattern_guard` | `blood-m06-error-handling` |
| `worker_violation`, `loop_move_capture` | `blood-m07-concurrency` |
| `service_wiring`, `missing_provider`, `ambiguous_provider`, `provider_cycle`, `layer_service_mismatch`, `layer_captures_borrow`, `effect_kind_mismatch` | `blood-m08-effects` |
| `requires_violation`, `ensures_violation`, a `verify` verdict that is not `.Proved` | `blood-m16-verification` |
| `manifest_refused`, `dbg_in_external` | `blood-m11-ecosystem` |
| `extern_signature`, `invalid_repr`, `missing_runtime` | `blood-ffi-checker` |
| `syntax_error`, `old_syntax`, `untyped_literal`, `unbound_name` | `official/guide.md`, "Write this" |

Fix the first fault first. `callee_facts` lines are echoes of a fault in a callee.

## Skills

| Layer 1 | Use for |
|---|---|
| `blood-m01-ownership` | borrow, `move`, `view`, clone |
| `blood-m02-resource` | which container or handle: `Vec`, `Box`, `Shared`, `Arena`, maps |
| `blood-m03-mutability` | `mut`, aliasing, locks |
| `blood-m04-zero-cost` | generics, traits, derives, closures |
| `blood-m05-type-driven` | refined types, sealed fields, enums for states |
| `blood-m06-error-handling` | `fails`, `?`, `??`, `catch`, traps |
| `blood-m07-concurrency` | tasks, channels, `Mutex`, cancel |
| `blood-m08-effects` | `needs`, `provide`, services, layers |
| `blood-m16-verification` | prove an invariant or a protocol, check code against a model, properties |

| Layer 2 | Use for |
|---|---|
| `blood-m09-domain` | domain model |
| `blood-m10-performance` | profile, bench, allocations |
| `blood-m11-ecosystem` | packages, capabilities, grants |
| `blood-m12-lifecycle` | `linear`, `defer`, cleanup, pools |
| `blood-m13-domain-error` | retry, fallback, error design |
| `blood-m14-mental-model` | explain Blood; come from Rust, Go, TypeScript |
| `blood-m15-anti-pattern` | review, code smells |

| Layer 3 | Use for |
|---|---|
| `blood-domain-cli` | command-line programs |
| `blood-domain-web` | HTTP servers and clients |
| `blood-domain-ui` | desktop and terminal UI |

| Tools | Use for |
|---|---|
| `blood-coding-guidelines` | names, visibility, layout |
| `blood-testing` | tests, fake layers, seeds, fuzz |
| `blood-ffi-checker` | C calls, exports, WebAssembly |
| `blood-navigator` | find definitions and callers, refactor |
| `blood-learner` | install, versions, upgrade, refresh these skills |

## Hard limits to tell the user

- No backward compatibility before 1.0.
- Cryptography and TLS are not audited. Do not use them in production.
- Prebuilt compilers: macOS 15+ arm64, Linux x86-64 and arm64, Windows x86-64 (experimental).
