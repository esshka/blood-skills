---
name: blood-domain-cli
description: "Use to build command-line programs in Blood: arguments, stdin/stdout filters, exit status, config, broken pipe, file paths. Triggers: CLI in Blood, cli.Command, cli.parse, cli.report, std.os.args, std.sys.Stdio, exit code, subcommand, pipe, .env or TOML settings."
user-invocable: false
---

# CLI Domain

> **Layer 3: Domain Constraints**

## Constraints → Design

| Rule | Why | Blood |
|---|---|---|
| data to stdout, messages to stderr | pipes | `std.sys.Stdio.write_out(s)?`, `std.sys.Stdio.eprintln(s)` |
| non-zero exit on each error | scripts | `pub fn main() -> u8` |
| `--help` and usage errors for free | users | `@derive(cli.Command)` + `cli.report(u)` |
| a closed pipe is normal (`\| head`) | users | first `std.sys.Process.ignore_sigpipe()`, then `std.sys.Stdio.write_out_or_broken_pipe` (`false` = closed). Without the first call the signal ends the process. |
| file names can be any bytes | real disks | `std.path.OsPath`, `cli.RawOperand` |
| flags > env > file > defaults | users expect it | `config` package, last layer wins |

---

## Program shape

<!-- src: skills/blood/examples/cli/main.blood -->
```blood
/// `greet [-n N] NAME...`: greet each name `n` times (default once).
@derive(cli.Command)
pub struct Greet {
    @cli.Command(short: "n", help: "How many times to greet", default: "1")
    count: u64,
    @cli.Command(positional: true, help: "Who to greet")
    names: Vec<str>,
}

/// Greets every name in `g`.
pub fn greet(g: Greet) needs { std.sys.Stdio } fails { std.sys.IoError } {
    for name in g.names {
        for _ in 0..g.count {
            std.sys.Stdio.write_out("hello, $name\n")?
        }
    }
}

/// The program entry: parse argv, greet, or report usage.
pub fn main() -> u8 needs { std.sys.Env, std.sys.Stdio } {
    try {
        let g = cli.parse<Greet>(std.os.args())?
        greet(g)?
        0
    } catch {
        std.sys.IoError { .. } => 1,
        u => cli.report(u),
    }
}
```

Three parts, always: a struct for the arguments, a function that does the work with `needs`, and a small `main` that connects them.

**Trap:** `std.os.args()[0]` is the **first argument**, not the program name.

---

## Test without a process

<!-- src: skills/blood/examples/cli/main.blood -->
```blood
test "greets each name" {
    provide { std.sys.Stdio.Capture } {
        greet(Greet { count: 2, names: ["ana"] })?
        assert std.sys.Stdio.Capture.stdout_text()? == "hello, ana\nhello, ana\n"
    }
}
```

You can call `main()` in a test too, with `std.sys.Env.Test`, `std.sys.MemFs` and `std.sys.Stdio.Capture`. See `official/examples/top3.blood` (in `blood-router`).

---

## Decisions

| Need | Use |
|---|---|
| read all of stdin as text | `std.sys.Stdio.read_all_bytes(cap)?.to_str()?` with a real `cap` |
| fast filter on bytes | `std.os.filter { s, mut o => .. }?`; it needs `std.os.Libc` and `ffi: Ffi {}` |
| replace a file so that it survives a power loss | `std.sys.Fs.write` |
| replace a file fast, never half-written | `std.sys.Fs.write_atomic` (no flush to the disk) |
| walk a tree with `.gitignore` | `walk` package |
| start another program | `std.sys.Process` |
| full-screen UI | `blood-domain-ui` |
| secrets from the environment | `std.Redacted` |

For non-UTF-8 paths use `cli.parse_bytes<T>(std.os.args_bytes())`.

---

## Common Mistakes

| Mistake | Effect | Fix |
|---|---|---|
| let a failure leave `main` | prints only the type name | `try { .. } catch { .. }` in `main` |
| message to stdout | breaks the pipe | `std.sys.Stdio.eprintln` |
| `std.os.print`, `std.os.exit` | needs C access | `std.sys.Stdio.write_out`, return a `u8` |
| `needs { std.sys.Host }` everywhere | each helper can do anything | the smallest service |
| build output with many small writes | slow | collect in `std.bytes.Bytes`, write once |

## Trace ↓

`blood-m06-error-handling` (exit path) · `blood-m08-effects` (layers) · `blood-m11-ecosystem` (`config`, `walk`) · `blood-testing`
