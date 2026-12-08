#!/usr/bin/env python3
"""Apply, verify and export the EnergyMap instrumentation of TMC2 and HM.

The lot C encoder (data/native_substage_four_sequences_v1) was built from upstream TMC2 plus our changes.
MANIFEST.json lists every instrumented source file with the SHA-256 it had in that build.

    python instrumentation/instrumentation_files.py apply     --tmc2-root <upstream TMC2 checkout>
    python instrumentation/instrumentation_files.py apply-hm  --tmc2-root <same tree, after cmake cloned HM>
    python instrumentation/instrumentation_files.py verify    --tmc2-root <instrumented tree>
    python instrumentation/instrumentation_files.py export-hm --tmc2-root <instrumented tree, measuring machine>

Line endings: upstream stores CRLF, Git here stores LF, so every comparison hashes the LF form.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MANIFEST = AQUI / "MANIFEST.json"
PATCH = AQUI / "tmc2" / "tmc2-native.patch"
HM_DIR = AQUI / "hm"
HM_PREFIX = "dependencies/HM-16.20+SCM-8.8/"
NEW_FILES = ("EnergyMapNative.cpp", "EnergyMapNative.h")


def lf(data):
    return data.replace(b"\r\n", b"\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_manifest(path=MANIFEST):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def patched_paths(patch_text):
    """Files modified by a git-format patch, from its 'diff --git a/X b/X' headers."""
    return [line.split(" b/", 1)[1] for line in patch_text.splitlines() if line.startswith("diff --git ")]


def matches(data, entry):
    """True if `data` is the file of this manifest entry (as built, or in its LF form)."""
    flat = sha(lf(data))
    return flat == entry.get("lf_sha256") or entry.get("built_sha256") in (sha(data), flat)


def _git_apply(root, patch, *flags):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn", *flags, str(patch)],
                          cwd=root, capture_output=True, text=True)


def apply_patch(tmc2_root, patch=PATCH, new_files_dir=None):
    """Apply the TMC2 patch to an upstream checkout and add the new source files. Idempotent."""
    root = Path(tmc2_root)
    patch = Path(patch)
    new_files_dir = Path(new_files_dir) if new_files_dir else patch.parent
    paths = patched_paths(patch.read_text(encoding="utf-8"))
    missing = [p for p in paths if not (root / p).is_file()]
    if missing:
        raise SystemExit(f"not a TMC2 checkout, missing: {missing[:3]}")
    if _git_apply(root, patch, "--check", "--reverse").returncode == 0:
        status = "already applied"
    else:
        for p in paths:  # upstream files are CRLF, the patch is LF
            (root / p).write_bytes(lf((root / p).read_bytes()))
        r = _git_apply(root, patch)
        if r.returncode != 0:
            raise SystemExit("patch does not apply (is this upstream commit d47e6ce?):\n" + r.stderr[:600])
        status = f"applied to {len(paths)} files"
    (root / "instrumentation").mkdir(exist_ok=True)
    for name in NEW_FILES:
        (root / "instrumentation" / name).write_bytes(lf((new_files_dir / name).read_bytes()))
    return status


def verify(tmc2_root, manifest_path=MANIFEST, include_hm=None):
    """Compare every shipped or exported file of `tmc2_root` with the manifest.

    HM files are checked only once HM exists in the tree (CMake clones it at the first configure):
    `include_hm=None` decides by looking for the HM folder, True or False forces the choice."""
    root = Path(tmc2_root)
    if include_hm is None:
        include_hm = (root / HM_PREFIX).is_dir()
    good, bad = [], []
    for e in load_manifest(manifest_path)["files"]:
        if e["state"] != "in_repo":
            continue
        if e["repo_path"].startswith("hm/") and not include_hm:
            continue
        f = root / e["built_path"]
        if not f.is_file():
            bad.append((e["built_path"], "absent"))
        elif matches(f.read_bytes(), e):
            good.append(e["built_path"])
        else:
            bad.append((e["built_path"], "differs"))
    return good, bad


def apply_hm(tmc2_root, manifest_path=MANIFEST, hm_dir=HM_DIR):
    """Overlay the exported HM files onto the HM tree that cmake cloned inside `tmc2_root`."""
    root = Path(tmc2_root)
    done, todo = [], []
    for e in load_manifest(manifest_path)["files"]:
        if not e["repo_path"].startswith("hm/"):
            continue
        src = Path(hm_dir) / e["repo_path"][len("hm/"):]
        if e["state"] != "in_repo" or not src.is_file():
            todo.append(e["built_path"])
            continue
        dst = root / e["built_path"]
        if not dst.parent.is_dir():
            raise SystemExit(f"HM not cloned yet: run cmake once first ({dst.parent} missing)")
        dst.write_bytes(src.read_bytes())
        done.append(e["built_path"])
    return done, todo


def export_hm(tmc2_root, manifest_path=MANIFEST, hm_dir=HM_DIR):
    """Copy the HM files listed by the lot manifest out of the measuring machine's tree, after checking their SHA-256.

    All-or-nothing: if any file differs from the lot C build, nothing is copied and the manifest is untouched."""
    root = Path(tmc2_root)
    manifest = load_manifest(manifest_path)
    todo = [e for e in manifest["files"] if e["state"] == "missing"]
    staged, problems = [], []
    for e in todo:
        f = root / e["built_path"]
        if not f.is_file():
            problems.append(f"{e['built_path']}: absent")
        elif not matches(f.read_bytes(), e):
            problems.append(f"{e['built_path']}: differs from the lot C build (edited since?)")
        else:
            staged.append((e, f.read_bytes()))
    if problems:
        raise SystemExit("nothing exported:\n  " + "\n  ".join(problems))
    for e, data in staged:
        out = Path(hm_dir) / e["repo_path"][len("hm/"):]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(lf(data))
        e["lf_sha256"] = sha(lf(data))
        e["state"] = "in_repo"
    Path(manifest_path).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return [e["built_path"] for e, _ in staged]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["apply", "apply-hm", "verify", "export-hm"])
    p.add_argument("--tmc2-root", type=Path, required=True)
    a = p.parse_args(argv)
    if a.command == "apply":
        print("TMC2 patch:", apply_patch(a.tmc2_root))
        good, bad = verify(a.tmc2_root, include_hm=False)     # HM does not exist yet: CMake clones it later
        print(f"verified {len(good)} TMC2 files against MANIFEST.json (HM files: run `verify` after `apply-hm`)")
        for path, why in bad:
            print(f"  {why}: {path}")
        return 1 if bad else 0
    if a.command == "verify":
        good, bad = verify(a.tmc2_root)
        print(f"{len(good)} files match MANIFEST.json, {len(bad)} do not")
        for path, why in bad:
            print(f"  {why}: {path}")
        return 1 if bad else 0
    if a.command == "apply-hm":
        done, todo = apply_hm(a.tmc2_root)
        print(f"overlaid {len(done)} HM files; {len(todo)} still not exported")
        return 1 if todo else 0
    done = export_hm(a.tmc2_root)
    print(f"exported {len(done)} HM files to instrumentation/hm/ and updated MANIFEST.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
