---
name: blood-m10-performance
description: "Use for Blood performance: profile, benchmark, allocations, hidden clones, SIMD, budgets, binary flags. Triggers: slow Blood program, blood profile, blood bench, heap_budget_exceeded, buffer_copy_budget_exceeded, step_budget_exceeded, @budget, @inline, @overflow(wrap), std.simd, 'make it faster' in .blood code."
user-invocable: false
---

# Performance

> **Layer 2: Design Choices**

## Core Question

**Which line costs the time, and did you measure it?**

---

## Measure first

| Question | Command |
|---|---|
| Where is the time? | `blood profile ENTRY --lines` |
| Who calls the hot function? | `blood profile ENTRY --callers SUBSTR` |
| What allocates? | `blood profile ENTRY --alloc` |
| What is still live at exit? | `blood profile ENTRY --heap-live` |
| Which traps and spills are left? | `blood profile ENTRY --static` |
| Machine code of one function | `blood profile ENTRY --fn SUBSTR --asm` |
| Did my change help? | `blood profile ENTRY --save before`, change, `blood profile ENTRY --compare before` |
| Small benchmarks | `blood bench -k SUBSTR` |
| Is the **compiler** slow? | `blood check --self-profile` |

`blood build` optimizes. `blood run` and `blood test` do not, unless you add `--release`. Never compare a `--dev` number.

---

## Order of work

```
1. Algorithm            loop in a loop → Map, Set, one sort at the end
2. Hidden clones        table below
3. Allocation in a loop reuse with .clear(), Vec.with_capacity
4. Data layout          @derive(std.SoA), flat Vec with IDs
5. Parallel             std.tasks.par_map, par_for_chunks_mut
6. SIMD, @inline        only at a measured hot spot
```

---

## Hidden clones

| This clones or allocates | Use |
|---|---|
| `v.get(i)` | `v[i]`, `v.get_view(i)` |
| `Map.get`, `m.lookup(k)` | `m.get_view(k)`, `m.get_view_str(key)` |
| `v.filter { .. }` | `v.retain { .. }`, or a `for` loop |
| `v.find { .. }` | `v.find_index { .. }` |
| `Map.keys`, `Map.values` | `m.keys_view()`, `m.values_view()`, `m.for_each` |
| `Vec.append_cloned` | `Vec.append_move`, `Vec.append_copy` |
| `Vec.slice(v, a, b)` | `v.view_of()[a..b]` |
| `let t = s[a..b]` | `let t: view str = s[a..b]` |
| a `str` built with small pushes | `std.bytes.Bytes`, then `Bytes.into_str(move b)` |
| `s.byte(i)` in a loop | `let b: [u8] = s` once |
| `v.remove(0)` in a loop | `std.VecDeque`, or `for x in move v` |

---

## Benchmark

A public function with the name `bench_*`. It has no `needs` and no `fails`:

<!-- src: docs/guide/examples.blood -->
```blood
pub fn bench_sum(mut b: std.perf.Bencher) -> u64 {
    let acc: u64 = 0u64
    while b.step() {
        acc = acc.wrapping_add(1u64)
    }
    acc
}
```

Keep a value alive with `x.black_box()`. Overflow checks stay on in release builds. A fair Rust rival needs `-C overflow-checks=yes`.

## Lock the result

Put `@budget(max_heap_allocs: 0)` on a **private test wrapper**, not on the hot function. A budget stops inlining. When the code goes over the limit, the test traps at the exact allocation.

## SIMD

Vector blocks, then a scalar tail:

<!-- src: site/examples.blood -->
```blood
fn has_byte(data: [u8], b: u8) -> bool {
    let needle = std.simd.u8x32.splat(b)
    let pos: u64 = 0
    while pos + 32 <= data.len() {
        let block = std.simd.u8x32.load(data, pos)
        if (block == needle).any() { return true }
        pos += 32
    }
    data[pos..].any { byte => byte == b }
}
```

Many scans already exist in `std.bytes`, for example `find_byte`. Look there first.

---

## Build switches

| Need | Switch |
|---|---|
| more speed | `blood build --opt 3 --lto thin`; then profile again |
| profile-guided | `blood build --pgo generate`, run it, merge the raw profiles, then `--pgo use=merged.profdata` |
| this machine only | `BLOOD_CPU=native` |
| old x86 machines | `BLOOD_CPU=generic`; the default needs AVX2 |

## Trace

- ↑ how fast must it be? Ask for a number before you start.
- ↓ remove a clone → `blood-m01-ownership` · ↓ arena or pool → `blood-m02-resource`, `blood-m12-lifecycle`
- ↓ more threads → `blood-m07-concurrency`

## Anti-Patterns

| Anti-pattern | Better |
|---|---|
| `@overflow(wrap)` for speed only | keep the check; use `wrapping_add` where wrap is the meaning |
| `@inline(always)` on each function | split a small fast path from a `@cold` slow path |
| `std.perf.heap_allocs()` as "live memory" | it only counts up; compare two readings |

More: `blood guide perf`
