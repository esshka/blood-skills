---
name: blood-m13-domain-error
description: "Use for error strategy in Blood: error enums, retry with backoff, fallback, timeout, user message or internal detail, HTTP status for an error, secrets in errors. Triggers: retry in Blood, schedule package, transient error, circuit breaker, error hierarchy, http.Status, exit code design."
user-invocable: false
---

# Error Strategy

> **Layer 2: Design Choices**

## Core Question

**Who acts on this failure, and what can they do?**

| Failure | Who acts | Action | Blood |
|---|---|---|---|
| bad input | the user | fix the input | variant with the field and the reason |
| not found | the caller | use a default, or report it | `std.NotFound`, or `Option<T>` |
| network, busy, timeout | the program | retry with a limit | `schedule` package |
| disk, permission | the operator | fix the machine | `std.sys.IoError` with `path` and `kind` |
| broken invariant | the developer | fix the bug | a trap |

---

## Shape of an error type

| Case | Write |
|---|---|
| the variants have different data | `enum Error { Timeout, Closed, BadHeader { at: u64 } }` |
| all variants share the same data | `struct Error { kind: Error.Kind, at: u64 }` |

- The name is `Error` for the package, and `Owner.Error` for one type. Not `CsvErr`.
- The variant names the condition: `.Closed`, not `.ClosedError`.
- One function lists only the failures that it owns. Translate a lower failure at the boundary, in a `catch`. Do not let `std.sys.IoError` go up through the domain.
- Failure types cannot be `linear`.

---

## Retry

Build the policy as a value. Limit the wait **and** the number of tries:

<!-- src: bench/everyday/etl/main.blood -->
```blood
priv fn retry_schedule(max_retries: u64) -> schedule.Schedule {
    let base: schedule.Schedule = schedule.exponential(BASE_BACKOFF_NS)
    let capped: schedule.Schedule = base.capped(MAX_BACKOFF_NS) ?? base
    capped.with_recurs(max_retries) ?? schedule.recurs(max_retries)
}
```

Then use `schedule.retry_if(sched, seed, op, should_retry)`. It needs `std.sys.Clock`, so a test can give a fake clock and does not wait.

| Rule | Reason |
|---|---|
| retry only transient failures | a 400 stays a 400 |
| retry only work that is safe to repeat | a second payment is worse than an error |
| add jitter: `Schedule.jittered` | all clients must not return at the same time |
| obey a server hint: `schedule.retry_with_hint` | `Retry-After` |

The `http` package has its own `execute_with_retry`. Do not build a second one around it.

---

## Other patterns

| Pattern | Blood |
|---|---|
| fallback | `f() ?? cached`, but record that you used it |
| timeout | `with_timeout(d) { .. }`, fails `std.tasks.Timeout` |
| first good answer | `race_ok { .. }` |
| limit the damage | `scope(max_concurrency = N)`, `ratelimit`, `pool` |
| one load for many callers | `std.sync.SingleFlight`, or `cache.Loading` |

---

## Inside and outside

- To the user: what is wrong, and what to do. To the log: the full detail.
- Keep secrets in `std.Redacted`. The `config` package never puts the raw value in an error.
- HTTP: implement `http.Status` for your error type. → `blood-domain-web`
- CLI: message to stderr, `u8` exit status from `main`. → `blood-domain-cli`

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| retry around everything | retry around one call |
| `_ => fail Error.Unknown` | `_ => ?`, or name the type |
| an error that is only a `str` | data in fields, text at the edge |
| handle the same failure at three levels | handle it once, where somebody can act |

## Trace

- ↑ what does the business want? Ask: retry, or tell the user?
- ↓ syntax → `blood-m06-error-handling` · ↓ fake clock → `blood-testing`
