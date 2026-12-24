#!/usr/bin/env python3
"""Compare the tables and examples in the docs with the source, as text and AST."""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


def rows(page, header):
    """Cells of each row of the table whose first header cell is `header`."""
    lines = (ROOT / page).read_text().splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(f"| {header} |")), None)
    if start is None:
        errors.append(f"{page}: no table '{header}'")
        return []
    out = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        out.append([c.strip() for c in line.strip("|").split("|")])
    return out


def defaults(table):
    return {r[0].strip("`"): ast.literal_eval(r[1].strip("`")) for r in table}


source = ast.parse((ROOT / "ovos_microphone_plugin_alsa/__init__.py").read_text())
cls = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == "AlsaMicrophone")
fields = {n.target.id: ast.literal_eval(n.value) for n in cls.body
          if isinstance(n, ast.AnnAssign) and not n.target.id.startswith("_")}
methods = {n.name for n in cls.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")}
logs = [(n.args[0].value, {"exception": "error"}.get(n.func.attr, n.func.attr)) for n in ast.walk(cls)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name) and n.func.value.id == "LOG"]

# plugin keys
documented = defaults(rows("README.md", "Plugin key"))
check(documented == fields, f"plugin keys: docs {documented} != source {fields}")
print(f"plugin keys compared: {len(documented)}")

# audio format keys: the base class is in ovos-plugin-manager, the tests assert three defaults
audio = defaults(rows("README.md", "Audio format key"))
tests = (ROOT / "test/test_microphone.py").read_text()
asserted = {k: int(v) for k, v in re.findall(r"assert mic\.(sample_\w+) == (\d+)", tests)}
for key, value in asserted.items():
    check(audio.get(key) == value, f"{key}: docs {audio.get(key)} != test {value}")
print(f"audio format keys compared with the tests: {sorted(asserted)}")
print(f"not compared (ovos-plugin-manager): {sorted(set(audio) - set(asserted))}")

frames = audio["chunk_size"] // (audio["sample_width"] * audio["sample_channels"])
capture = (ROOT / "docs/capture.md").read_text()
check(f"{frames} frames" in capture and f"{frames / audio['sample_rate']} seconds" in capture,
      "docs/capture.md: chunk duration does not match the README defaults")

# methods and log messages
named = {r[0].strip("`").removesuffix("()") for r in rows("docs/python.md", "Method")}
check(named == methods, f"methods: docs {named} != source {methods}")
messages = [(r[0].strip("`"), r[1]) for r in rows("docs/capture.md", "Message starts with")]
for message, level in messages:
    check(any(text.startswith(message) and level == lvl for text, lvl in logs),
          f"no {level} log call starts with '{message}'")
check(len(messages) == len(logs), f"{len(messages)} log messages in docs, {len(logs)} in source")
print(f"methods compared: {len(named)}, log messages compared: {len(messages)}")

# examples
project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
entry_points = project["entry-points"]["opm.microphone"]
keys = set(fields) | set(audio)
attributes = keys | methods | {"frames_per_chunk", "seconds_per_chunk"}
blocks = 0
for page in PAGES:
    for lang, body in re.findall(r"^```(json|python)\n(.*?)^```", page.read_text(), re.S | re.M):
        blocks += 1
        if lang == "json":
            mic = json.loads(body)["listener"]["microphone"]
            check(mic["module"] in entry_points, f"{page.name}: unknown module {mic['module']}")
            unknown = set(mic.get(mic["module"], {})) - keys
            check(not unknown and set(mic) <= {"module", mic["module"]},
                  f"{page.name}: unknown keys {unknown or set(mic)}")
            continue
        for node in ast.walk(ast.parse(body)):
            if isinstance(node, ast.Attribute) and getattr(node.value, "id", "") == "mic":
                check(node.attr in attributes, f"{page.name}: mic.{node.attr} does not exist")
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "AlsaMicrophone":
                unknown = {k.arg for k in node.keywords} - keys
                check(not unknown, f"{page.name}: unknown arguments {unknown}")
            if isinstance(node, ast.Constant) and str(node.value).startswith("ovos-microphone-"):
                check(node.value in entry_points, f"{page.name}: unknown module {node.value}")
print(f"json and python blocks checked: {blocks}")
print("NOT_RUN: python blocks (they need an ALSA capture device)")

for error in errors:
    print("FAIL", error)
print(f"differences: {len(errors)}")
sys.exit(1 if errors else 0)
