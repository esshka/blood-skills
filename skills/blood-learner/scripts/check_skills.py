#!/usr/bin/env python3
"""Check the blood-* skills against a checkout of the Blood repository.

    python3 -I check_skills.py PATH_TO_BLOOD_REPO [SKILLS_DIR]

It reads files only. It does not compile: `blood check` is still the judge.
"""
import re
import sys
from pathlib import Path

REPO = Path(sys.argv[1])
SKILLS = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2]
SOURCES = ("docs", "skills", "std", "pkg", "site", "examples", "bench/everyday", "compiler/drive", "compiler/lint")

# Names that the skills invent for examples, or quote from other languages.
EXAMPLES = ("Order.", "shop.", "Fs.")
FOREIGN = {"catch_unwind", "context.Context", "xs.iter", "csv.parse_csv_row", "sql.SqlError"}

problems = []


def lines_of(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def is_excerpt(block, source):
    want, have = lines_of(block), lines_of(source)
    return any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1))


def declared(path):
    """Full names of the definitions in one .blood file."""
    namespace = ""
    for line in path.read_text(errors="replace").splitlines():
        if found := re.match(r"namespace ([\w.]+)", line):
            namespace = found.group(1)
        elif found := re.match(r"(?:@\w+ )*(?:pub |priv )?(?:\w+ )?(?:fn|struct|enum|service|layer|trait|type|const) ([\w.]+)", line):
            yield f"{namespace}.{found.group(1)}"


def snake(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


corpus = "\n".join(
    path.read_text(errors="replace")
    for top in SOURCES
    for path in sorted((REPO / top).rglob("*"))
    if path.suffix in {".md", ".blood", ".tsv"} and "node_modules" not in path.parts
)
words = set(re.findall(r"\w+", corpus))
names_in_blood = {name for top in ("std", "pkg") for path in (REPO / top).rglob("*.blood") for name in declared(path)}
lint_enum = (REPO / "compiler/lint/types.blood").read_text().split("pub enum RuleId {")[1].split("\n}")[0]
words |= {snake(rule) for rule in re.findall(r"[A-Z]\w+", lint_enum)}

cli = (REPO / "compiler/drive/cli_parse.blood").read_text()
verb_flags = {
    verb: set(re.findall(r"(?<![\w-])--?[a-z][\w-]*", row))
    for verb, row in re.findall(r'verb: "([a-z]+)",(.*?)(?=VerbSpec \{|\n\])', cli, re.S)
}
global_flags = set(re.findall(r"--[a-z][\w-]*", (SKILLS / "blood-router/official/guide.md").read_text().split("Global flags:")[1].split("\n")[0]))
topics = {row.split("\t")[0] for row in (REPO / "docs/guide/topics.tsv").read_text().splitlines() if row and row[0] != "#"}
topics |= {"std", "list"}

skills = sorted(path for path in SKILLS.glob("blood-*") if path.is_dir())
names = {path.name for path in skills}
blocks = 0

for skill in skills:
    file = skill / "SKILL.md"
    if not file.exists():
        problems.append(f"{skill.name}: no SKILL.md")
        continue
    text = file.read_text()

    def bad(message):
        problems.append(f"{skill.name}: {message}")

    head = re.match(r'---\nname: (\S+)\ndescription: "(.+?)"\n(?:[\w-]+: .+\n)*---\n', text)
    if not head or head.group(1) != skill.name:
        bad("frontmatter is wrong, or `name` is not the folder name")
    elif len(head.group(2)) > 1024:
        bad("description is longer than 1024 characters")

    for ref in set(re.findall(r"`(blood-(?:m\d\d-|domain-)?[a-z]+(?:-[a-z]+)*)`", text)) - names:
        bad(f"no skill with the name `{ref}`")
    for ref in re.findall(r"`((?:official|scripts)/[^`]+)`", text):
        if not ((skill / ref).exists() or (SKILLS / "blood-router" / ref).exists()):
            bad(f"no file `{ref}`")

    fences = re.findall(r"(<!-- src: (\S+) -->\n)?```blood\n(.*?)```", text, re.S)
    for marker, source, block in fences:
        blocks += 1
        first = lines_of(block)[0]
        if not marker:
            bad(f"code block has no source: {first}")
        elif not (REPO / source).exists():
            bad(f"no source file {source}")
        elif not is_excerpt(block, (REPO / source).read_text()):
            bad(f"code block is not word for word in {source}: {first}")

    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    for code in set(re.findall(r"`([^`\n]+)`", prose)):
        if re.fullmatch(r"[a-z]+(?:_[a-z0-9]+)+", code) and code not in words | FOREIGN:
            bad(f"unknown word `{code}`")
        symbol = re.fullmatch(r"([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)+)(?:\(.*\))?", code)
        if symbol and not symbol.group(1).endswith((".md", ".blood", ".json", ".lock", ".txt", ".py", ".tsv")):
            path = symbol.group(1)
            tail = ".".join(path.split(".")[-2:])
            if path in FOREIGN or path.startswith(EXAMPLES):
                continue
            if path not in names_in_blood and path not in corpus and tail not in corpus:
                bad(f"unknown symbol `{path}`")

    for command in set(re.findall(r"(?:`|^)blood ([a-z][^`\n#]*)", text, re.M)):
        verb, *rest = command.split()
        if verb not in verb_flags:
            bad(f"unknown command `blood {verb}`")
            continue
        if verb == "guide":
            for topic in re.split(r"[|\s]", " ".join(rest)):
                if topic and topic.isalpha() and topic.islower() and topic not in topics:
                    bad(f"unknown guide topic `{topic}`")
        for flag in re.findall(r"(?<![\w-])--?[a-z][\w-]*", " ".join(rest).split(" -- ")[0]):
            if flag not in verb_flags[verb] | global_flags:
                bad(f"unknown flag `blood {verb} {flag}`")

print("\n".join(problems) or f"ok: {len(skills)} skills, {blocks} code blocks")
sys.exit(1 if problems else 0)
