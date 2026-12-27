---
name: blood-m16-verification
description: "Use to prove or check behaviour in Blood with the verify package: design a protocol, state machine, lock, queue, cache, retry, codec or parser; prove an invariant; check code against a model; find a deadlock or a race. Triggers: verify.spec, verify.Model, explore, conform, refine, liveness, linearizable, verify.property, verify.compare, verify.breaks, Proof, .Proved, .Bounded, .Sampled, model checking, formal verification, invariant, counterexample, requires_violation, ensures_violation in .blood code."
user-invocable: false
---

# Verification

> **Layer 1: Language Mechanics**

## Core Question

**What must always be true, and which tool can show it for all cases, not only for my examples?**

The compiler proves types and ownership. It does not prove your protocol. For that, Blood has the `verify` package. Use it while you design, not after the bug.

---

## Choose the tool, strongest first

| The rule is about | Tool | A pass means |
|---|---|---|
| one value or one state | a type → `blood-m05-type-driven` | proved by the compiler |
| steps in any order: protocol, state machine, lock, pool | `verify.spec`, then `explore` | proved for the **model**, at its size |
| real code that must follow that model | `conform`, `refine` | the code agrees on each step of the model |
| "in the end, X happens" | `liveness` | proved for the model, with the fairness that you state |
| a real history from many threads | `linearizable` | **this** history is correct, not all of them |
| fast code against simple code | `verify.compare` | no difference found |
| a law for all inputs: round trip, order, no trap | `verify.property` | no counterexample found |
| one call | `requires`, `ensures` | checked at run time, also with `--release`: it traps |

Do not write a model for a pure function with no states. A property is enough. Do not write a property for a rule that a type can hold.

### When to start without being asked

Start with a model when the code has two or more actors, or steps that can come in a different order: locks, channels, cancel, retry, leases, commit and recovery. Start with `verify.compare` when you write a fast version of simple code. Start with `verify.property` for each encode and decode pair.

---

## Setup

`verify` is a package, not a part of `std`:

```
Package { name: "app", test_deps: [Dep { name: "verify", source: .Blood }] }
```

Run `blood pkg lock` once. Without it, `blood test` refuses to start. Then put the model in a `*_tests.blood` file.

---

## Prove a protocol

An airlock has two doors. They must never be open together.

**1. State and action: small, closed types.** The state derives `Eq` and `Hash`.

<!-- src: site/airlock/model.blood -->
```blood
@derive(Copy, Eq, Ord, Hash)
enum Door { Shut, Cleared, Open }

@derive(Copy, Eq, Ord, Hash)
struct State { inner: Door, outer: Door }

@derive(Copy, Eq, Ord, Hash)
enum Action { Inner, Outer }

@derive(Copy)
struct Airlock { interlock: bool }
```

`interlock` is the switch for the safety rule. You need it in step 4.

**2. The model.** `next` is a pure function: the new state, or `.None` when the step is not legal.

<!-- src: site/airlock/model.blood -->
```blood
impl verify.Model<State, Action> for Airlock {
    fn init(_m: Self, mut out: Vec<State>) {
        out.push(State { inner: .Shut, outer: .Shut })
    }
    fn actions(m: Self, s: State, mut out: Vec<Action>) {
        if next(m, s, .Inner) is .Some(_) { out.push(Action.Inner) }
        if next(m, s, .Outer) is .Some(_) { out.push(Action.Outer) }
    }
    fn step(m: Self, s: State, a: Action) -> Option<State> { next(m, s, a) }
    fn check(_m: Self, s: State, mut broken: Vec<verify.FailureId>) {
        if s.inner == Door.Open && s.outer == Door.Open {
            broken.push(verify.FailureId.invariant("airlock", verify.FailureKind.Custom("both open")))
        }
    }
}
```

**3. Visit each state.**

<!-- src: site/airlock/check_tests.blood -->
```blood
test "both doors must never be open together" {
    let lock = Airlock { interlock: true }
    let model = verify.spec<Airlock, State, Action>(lock)
    let report = model.try_explore(.{ name: "airlock" })
    assert report.verdict is verify.Proof.Proved { .. }
}
```

The short form is `explore`: it asserts for you, and returns the space for `conform` and `liveness`. Add `deadlock: true` if the system must never stop. The default is `false`.

**4. Break it on purpose.** A check that you never saw fail proves nothing. Turn the safety rule off, and require the failure:

<!-- src: pkg/verify/README.md -->
```blood
let mutant_proof = verify.spec<MyModel, MyState, MyAct>(MyModel { bug: true })
    .try_explore(.{ name: "my_proto", deadlock: true }).verdict
verify.assert_all_break([
    verify.breaks("planted_bug", mutant_proof, op: .Some("state"), kind: .Some(.Deadlock)),
])
```

Name `op` and `kind`. If you do not, an unrelated failure also counts as caught.

---

## Tie the model to the code

`explore` says nothing about your real code. `conform` runs the real code on each step of the model. Wrap the code in this trait:

<!-- src: pkg/verify/conform.blood -->
```blood
pub trait Sut<S, A> {
    fn reset(mut sut: Self);
    fn apply(mut sut: Self, a: A) fails { Refused };
    fn observe(sut: Self) -> S from {};
}
```

`apply` calls the real code, and fails with `verify.Refused` when the code does not allow the step. `observe` reads the real state. Do not copy the model into it: then the model checks itself.

<!-- src: pkg/verify/sync_linear_tests.blood -->
```blood
test "sync conformance: Latch matches exhaustive saturating-countdown model" {
    let m = LatchModel { init_count: 3u64 }
    let sp = verify.spec<LatchModel, u64, LatchOp>(m)
    let space = sp.explore(.{ name: "sync_latch_explore", deadlock: false })
    let sut = LatchSut { init_count: 3u64, latch: std.sync.Latch.new(3u64) }
    sp.conform(space, mut sut, .{ name: "sync_latch_conform" })
}
```

The model must also implement `verify.Named`: `action_name` gives each action a text for the report. When the code has more detail than the model, use `refine`.

## Something good must happen

`check` finds bad states. It cannot see "waits forever". For that, implement `verify.Temporal` and call `sp.liveness(space, .{ name: ".." })`:

<!-- src: pkg/verify/liveness_tests.blood -->
```blood
fn properties(_m: Self, mut props: Vec<verify.Property<LeakPred>>, mut fair: Vec<verify.Fairness<LeakLaw>>) {
    props.push(verify.Property.AlwaysEventually { pred: LeakPred.NoLeak })
    fair.push(verify.Fairness.Weak { law: LeakLaw.Close })
    fair.push(verify.Fairness.Weak { law: LeakLaw.Open })
}
```

Fairness is an assumption: "this step is not delayed forever". Each law needs its own `law_bit`. Tell the user which fairness you assumed.

## Real threads

Record each call as `verify.Call.completed(client, invoke_t, return_t, key, op)`, then call `sp.linearizable(calls, .{ name: ".." })`. Put the **result** in the action, for example `TryWait(bool)`, and let `step` return `.None` when the result is wrong for that state. For a call with no answer, use `verify.Call.indeterminate`.

---

## Laws and twins

<!-- src: docs/guide/testing.md -->
```blood
test "zigzag" {
    verify.property(seed: 494, trials: 200) { mut t =>
        let bits = t.draw<u64>()
        zigzag_decode(zigzag_encode(bits)) == bits
    }
}
```

<!-- src: pkg/verify/README.md -->
```blood
test "fast matches reference oracle" (seed: u64) {
    verify.compare<Vec<u64>, u64>(
        .{ name: "fast_max", seed, trials: 64, shrink_replays: 512 },
        { mut t: std.Tape => t.vec<u64>(16) { mut t => t.draw<u64>() } },
        { xs: Vec<u64> => max_fast(xs) },
        { xs: Vec<u64> => max_oracle(xs) },
    )
}
```

Draw the values at the edge with purpose: `t.pick(n)`, `t.uint_span(lo, hi)`. A plain `draw<u64>()` almost never gives 0 or a small number of equal items.

---

## Read the verdict

| Verdict | Say to the user | Next step |
|---|---|---|
| `.Proved` | "proved for the model with these sizes" | give the sizes and the number of states |
| `.Bounded` | "not proved: the search stopped at a limit" | make the model smaller, or raise `max_states` |
| `.Sampled` | "tested with N random cases, no proof" | keep it, or write a model |
| `.Violated` | the steps to the failure | first ask: is the code wrong, or the model? |
| `.Unknown` | "no answer" | read `reason`: often all inputs were rejected |

**Never say "verified" or "proved" for `.Sampled` or `.Bounded`.**

### See the steps to the failure

The message of `explore` gives only the number of steps. To see them, add `verify.Statechart` to the `@derive` of the state, and `std.Show` to the types of its fields. Then print `sp.format_proof("airlock", report.verdict, .None)`. Use `blood test --show-output` with `dbg`.

A property prints a token. Put it in `regress:`, so that the case runs each time: `.{ regress: [tok], trials: 200 }`. `blood test --replay` takes only tokens from tests with `(seed: u64)`.

---

## Green, but it proves nothing

| Trap | Do this |
|---|---|
| `try_explore`, `try_conform`, `verify.check`, `verify.simulate`, `verify.campaign` **assert nothing**. A `.Violated` that you drop is a pass. `blood lint` does not see a dropped `verify.check`. | use `explore`, `conform`, `verify.property`; or call `assert_proved()`, `assert_ok()` on the result |
| `assert_ok()` also takes `.Sampled` | `assert_proved()` when you want a proof |
| no `check` in the model, and no `deadlock: true` | each model passes. Write the invariant first |
| `actions` forgets a step | the bad state is never reached. Compare `space.states_len()` with your own count, and do step 4 |
| the model has one client | most races need two. Then try three |
| `t.assume(..)` rejects most inputs | build a valid input, do not filter |
| you change the invariant until it passes | the invariant is the requirement. Ask the user before you make it weaker |

## Too many states

Make counters and queues as small as the bug allows: 2 clients, 2 or 3 items. Keep time, payloads and long numbers out of the state. If clients are equal, implement `verify.Symmetric` and use `sp.fold()`. `liveness` and `conform` do not take a folded space.

---

## Done means

- [ ] The invariant is one sentence that the user can read.
- [ ] `explore` or `assert_proved()` passes, with no `max_states` limit reached.
- [ ] One mutant for each safety rule, and `verify.breaks` catches it.
- [ ] `conform` ties the model to the real code. If not, say "only the model is proved".
- [ ] The report names the verdict, the sizes, and each assumption.

## Trace

- ↑ which rule must never break? → `blood-m09-domain`
- ↑ can a type hold the rule? → `blood-m05-type-driven`
- ↓ tasks and locks in the real code → `blood-m07-concurrency` · ↓ seeds, fake layers → `blood-testing`
- More: `blood guide testing`, `blood map --sig 'verify.*'`
