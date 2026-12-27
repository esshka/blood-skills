---
name: blood-ffi-checker
description: "Use to write or review C interop and unchecked code in Blood: extern service, @export, @c_fn, std.ffi, CStr, Ptr, std.Unsafe, abi.C, ffi manifest block, C headers, WebAssembly builds. Triggers: extern_signature, invalid_repr, missing_runtime, allow_ffi, std.os.Libc, cdylib, staticlib, wasm32, call C from Blood, call Blood from C."
user-invocable: false
---

# FFI Checker

Blood has no `unsafe` block. The dangerous places are C calls and `std.Unsafe`. The compiler cannot check what C does. **You** must.

## Is it necessary?

| Reason | Valid |
|---|---|
| call an existing C library | yes |
| give a library to C, Swift, Kotlin | yes |
| a host feature that `std.sys` does not have | yes, after you look in `blood map --sig 'std.sys.*'` |
| "faster" | only after a profile |
| to escape an ownership error | **no** → `blood-m01-ownership` |

---

## Call C

A C library is a service. So a test can see it, and callers must ask for it:

<!-- src: std/ffi/cstr_tests.blood -->
```blood
priv extern service CStrLibc {
    fn strlen(p: std.ffi.CStr) -> std.ffi.CSize = "strlen";
    fn strerror(errnum: i32) -> std.ffi.CStr = "strerror";
    fn getenv(name: std.ffi.CStr) -> Option<std.ffi.CStr> = "getenv";
}
```

The manifest must list the symbols: `ffi: Ffi { symbols: ["strlen", "strerror", "getenv"] }`.

| Blood parameter | C parameter |
|---|---|
| `x: [T]` | `const T *`, `size_t` (two arguments) |
| `@ptr x: [T]` | `const T *` only |
| `s: S`, a `@repr(C)` struct | `const S *` |
| `h: H`, a `@repr(transparent)` handle | the wrapped value, **by value** |
| `mut s: S` | `S *` |
| `move s: S` | `S` by value |
| `p: std.ffi.CStr` | `const char *` with a NUL at the end |
| `p: Option<std.ffi.Ptr<T>>` | a pointer that can be `NULL` |

`s: S` for a `@repr(C)` struct is a **pointer**. This is the usual mistake.

---

## Checks before you accept the code

**Signature**
- [ ] Each struct that crosses has `@repr(C)`, or `@repr(transparent)` for a handle.
- [ ] Each integer has the same width as in the C header. Use `std.ffi.CSize` for `size_t`.
- [ ] Each pointer that C can return as `NULL` is an `Option`. If not, `NULL` traps.

**Lifetime**
- [ ] C does not keep a pointer after the call. If it does, the buffer must live longer. Blood frees a value after its **last use**, and an address that C holds is not a use. Keep it with `defer keep(v)`, where `priv fn keep<T>(_v: T) {}`.
- [ ] It is clear who frees each result. A C handle is a `linear struct` with one closing function.
- [ ] `CStr.from_str` is inside `provide { std.mem.Arena }`.

**Errors**
- [ ] C reports an error by `errno`: use `fails { std.os.Errno }`.
- [ ] C code never sees a Blood failure. An `@export` function has no `fails`. Return a status.

**Tasks**
- [ ] The library is safe on many threads, or only one task calls it.
- [ ] A callback that C calls from its own thread touches only shared, locked state.

**Package**
- [ ] The wrapper is its own small package. The rest of the program has no `ffi` block.
- [ ] The public API of that package shows no `Ptr`.

---

## Export to C

<!-- src: examples/c-host/words.blood -->
```blood
@export("words_count")
pub fn count(text: [u8]) -> u64 { split_words(text).len() }
```

- Build: `blood build PKG --emit cdylib --emit-header out.h -o libfoo.so`, or `--emit staticlib`.
- A trap inside a library call returns zero to C. The host must then read `blood_last_trap_code()` on the same thread. Tell the host author.
- `(NULL, 0)` is an empty slice. `(NULL, n)` with `n > 0` traps.
- A signal handler is `@c_fn` with `signal_safe: true`, and does almost nothing.

---

## WebAssembly

- `blood build app.main --target wasm32-wasip1 -o app.wasm`, or `--target wasm32-unknown-unknown --emit cdylib`.
- One thread. WASI gives only `std.sys.Stdio`.
- In JavaScript a `u64` is a `BigInt`, and a `u32` arrives signed: use `x >>> 0`.
- Make the memory views again after memory grows.

---

## std.Unsafe

`std.Unsafe` allows pointer reads, writes and arithmetic. It needs a local `ffi` block. Keep each use in one small `priv` function. Above it write one comment: which rule holds, and who makes sure.

## Errors

| Code | Usual cause |
|---|---|
| `extern_signature` | a type or a form that the C ABI cannot carry |
| `invalid_repr` | `@repr` does not fit the shape of the type |
| `service_wiring` on `std.os.Libc` | it is not in `std.sys.Host`; provide it by name, and add `ffi: Ffi {}` |
| ungranted FFI | `Dep { allow_ffi: true }` or a root `Grant` → `blood-m11-ecosystem` |

## Test

Run `blood test --asan` for C code. `--ubsan` checks only the C side. Test an empty slice, a `NULL`, and the largest size.

More: `blood guide ffi`. Working examples: `examples/c-library` and `examples/c-host` in the Blood repository.
