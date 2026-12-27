---
name: blood-testing
description: "Use to write, run or debug Blood tests: test blocks, blood test flags, fake layers (MemFs, Clock.Test, Stdio.Capture), seeds, std.Tape, fuzz, replay, verify package, flaky tests. Triggers: blood test, assert, *_tests.blood, --seeds, --fuzz, --replay, verify.property, model checking, mock in Blood."
user-invocable: false
---

# Testing

## Core Question

**Which fact must stay true, and what is the cheapest test that breaks when it does not?**

---

## Run

| Need | Command |
|---|---|
| inner loop | `blood test path/to/file.blood -k TEXT` |
| all tests that reach the change | `blood test path/to/file.blood --all-reaching` |
| only the failed ones again | `blood test --failed` |
| see `dbg(x)` and output | `blood test -k TEXT --show-output` |
| step through one test | `blood test --trace TEST` |
| optimized build | `blood test --release` |
| find slow tests | `blood test --slowest 10` |

- **Exit code 2: no test ran** (no match, a wrong flag, or no project). Do not report it as a pass.
- Do not run `blood check` in the inner loop: `blood test` checks what the tests reach. Run it once at the end, because untested code is not checked by `blood test`.
- `--update` can change source files. Do not add it without a reason.

---

## Replace the world, not the function

`provide` swaps a layer. Each `provide` starts with fresh state.

<!-- src: skills/blood/examples/io.blood -->
```blood
test "wc_main reads stdin and writes counts" {
    provide { std.sys.Stdio.Capture } {
        std.sys.Stdio.Capture.feed_text("a b a\n")
        assert wc_main() == 0
        assert std.sys.Stdio.Capture.stdout_text()? == "a=2\nb=1\n"
    }
}
```

| World | Test layer |
|---|---|
| files | `std.sys.MemFs`; a real folder: `std.test.TempDir` |
| disk that fails | `std.sim.SimDisk` with `std.sys.SimFs` |
| clock | `std.sys.Clock.Fixed`; one that you move: `std.sys.Clock.Test` |
| environment | `std.sys.Env.Test` |
| stdin, stdout | `std.sys.Stdio.Capture`, `std.sys.Stdio.BrokenPipe` |
| random | `std.sys.Random.Fixed` |
| tasks | `std.tasks.Tasks.Deterministic` |
| HTTP | `http.Call.Loopback`, `http.Client.Stub(.empty())` |

A failure path is one line more:

<!-- src: site/examples.blood -->
```blood
test "a failed save keeps the original note" {
    provide {
        std.sim.SimDisk, std.sys.SimFs,
        std.sys.Clock.Fixed
    } {
        std.sys.Fs.write("/note", b"first")?
        std.sim.Disk.faults(.{ eio_at: 2, space: 0 })

        let saved = try save_note("/note", b"second")
        assert saved is .Err
        assert std.sys.Fs.read_text("/note")? == "first"
    }
}
```

---

## Random input

Give the test a tape. The runner draws the input, and makes a failing input smaller:

<!-- src: site/Shrinking.blood -->
```blood
test "a locked balance never decreases" (seed: u64, mut random: std.Tape) {
    let v = Vault { balance: 0, locked: false }
    for _ in 0..random.pick(10) {
        let before = v
        apply(mut v, random.draw<Action>())
        if !before.locked { continue }
        assert v.balance >= before.balance
    }
}
```

This test fails on purpose in Blood's own demo. The failure prints a token. Run it again with `blood test --replay TOKEN`. When you fix the bug, keep the small case as a normal test.

| Need | Use |
|---|---|
| the same test with seeds 0 to 7 | `test "x" (seed: u64) { .. }` |
| more seeds (the test must take `(seed: u64)`) | `blood test --seeds 1000` |
| search for a time | `blood test --fuzz 30s` |
| a law for all inputs | `verify.property(seed: 1, trials: 200) { mut t => .. }` |
| fast version equals simple version | `verify.compare` |
| all states of a protocol | `verify.spec` with `explore` |

`.Proved` is a proof. `.Sampled` and `.Bounded` are not. Say which one you got.

---

## Rules

- One `assert` for one fact. `==` prints both values.
- Tests can use `?`. An unexpected failure then fails the test.
- For an expected failure: `assert try { let _ = f()?; false } catch { std.Malformed { .. } => true }`.
- No `sleep` in a test. Move `std.sys.Clock.Test`.
- A helper that asserts in another file starts with `assert`, `expect`, `check` or `verify`. If not, the lint `assertless_test` can complain.
- Allocation limit: `@budget(max_heap_allocs: 0)` on a private wrapper. → `blood-m10-performance`

## Flaky test

1. Does it use a real clock, disk or network? Replace the layer.
2. Does it use tasks? Give the test a `(seed: u64)` parameter, then run `blood test --engine vm --seeds 100`. Without the parameter, `--seeds` skips the test ("not a seeded test").
3. A race in native code: `blood test --tsan`.
4. Memory from C code: `blood test --asan`.

## Related

`blood-m08-effects` · `blood-m07-concurrency` · `blood guide testing`
