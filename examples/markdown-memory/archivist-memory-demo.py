#!/usr/bin/env python3
"""Run a synthetic Archivist 0.3.5 demo in a new temporary Git repository."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if len(sys.argv) > 2:
    sys.exit("Usage: python archivist-memory-demo.py [path/to/ddocs]")
binary = Path(sys.argv[1] if len(sys.argv) == 2 else shutil.which("ddocs") or "ddocs").resolve()
if not binary.is_file():
    sys.exit("Install Archivist 0.3.5 or pass the full path to ddocs/ddocs.exe.")
root = Path(tempfile.mkdtemp(prefix="archivist-memory-demo-"))
print(f"Disposable fixture: {root}", flush=True)

def write(name, data):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data.encode("utf-8"))

def invoke(*args, **kwargs):
    env = os.environ.copy()
    if args[0] == "git":
        env = {k: v for k, v in env.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(args, cwd=root, check=True, env=env, **kwargs)

write(".ddocs/config.toml", """docs_root = "memory"
index_file = "INDEX.md"

[index]
enabled = true

[links]
enabled = false

[parent_link]
folder_indexes = false
indexed_files = false

[frontmatter]
enabled = true
default_format = "yaml"
unknown_fields = "ignore"

[frontmatter.fields.document_type]
type = "string"
default = "general"

[frontmatter.fields.status]
type = "string"
default = "unreviewed"

[[frontmatter.rules]]
when_field = "document_type"
equals = "decision"
require = "status"

[format]
enabled = true
schema_dir = ".ddocs/schemas"
default_schema = "general"

[[format.path_rules]]
pattern = "**/INDEX.md"
schema = "index"
""")
write(".ddocs/schemas/general.toml", 'version = 1\nname = "general"\n')
index_headings = [
    "Ownership", "Does Not Belong", "Direct Files", "Stub Files", "Direct Folders",
    "Related Docs", "Notes",
]
write(
    ".ddocs/schemas/index.toml",
    'version = 1\nname = "index"\n' + "".join(
        f'\n[[sections]]\nid = "{heading.lower().replace(" ", "-")}"\nheading = "{heading}"\n'
        for heading in index_headings
    ),
)
write(".ddocs/schemas/decision.toml", """version = 1
name = "decision"

[[sections]]
id = "decision"
heading = "Decision"
aliases = ["Decison"]
canonicalize_aliases = true
""")
startup = "# Native memory index\n\nAn example agent owns this file.\n"
write("MEMORY.md", startup)
(root / "memory/decisions").mkdir(parents=True)
write("memory/decisions/previous.md", "# Previous decision\n\nThe canary starts at ten percent.\n")
invoke(str(binary), "fix", "--indexes", stdout=subprocess.DEVNULL)
invoke(str(binary), "fix", "--frontmatter", "--format", stdout=subprocess.DEVNULL)
note = "memory/decisions/rollout.md"
prose = "Roll out to ten percent first. Revert if the error rate doubles."
write(note, f"---\ndocument_type: decision\n---\n\n# Rollout gate\n\n## Decison\n\n{prose}\n")
invoke("git", "init", "-q")
invoke("git", "-c", "core.autocrlf=false", "add", "MEMORY.md", "memory", ".ddocs/config.toml", ".ddocs/schemas")
invoke("git", "-c", "user.name=Archivist demo", "-c", "user.email=demo@example.invalid", "-c", "core.hooksPath=" + str(root / "unused-hooks"), "-c", "commit.gpgsign=false", "commit", "-qm", "Synthetic starting files")
flags = ["--indexes", "--frontmatter", "--format"]
print("\n1. Read-only check (expected to fail)", flush=True)
before = subprocess.run([str(binary), "check", *flags], cwd=root)
if before.returncode != 1:
    sys.exit(f"Expected check exit 1, got {before.returncode}.")
invoke("git", "diff", "--exit-code")
print("\n2. Apply configured repairs in the throwaway repo", flush=True)
invoke(str(binary), "fix", "--indexes")
invoke(str(binary), "fix", "--frontmatter", "--format")
print("\n3. Show what changed; check again", flush=True)
invoke("git", "--no-pager", "diff", "--", "memory", "MEMORY.md")
invoke(str(binary), "check", *flags)
changed = invoke("git", "diff", "--name-only", capture_output=True, text=True).stdout.splitlines()
assert set(changed) == {note, "memory/decisions/INDEX.md"}, changed
after = (root / note).read_text(encoding="utf-8")
assert "## Decision\n\n" + prose + "\n" in after
assert "status: unreviewed" in after
assert (root / "MEMORY.md").read_bytes() == startup.encode("utf-8")
print("\nVerified: decision text and native MEMORY.md unchanged.", flush=True)
