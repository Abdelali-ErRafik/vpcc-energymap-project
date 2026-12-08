"""Tests of instrumentation/instrumentation_files.py: apply, verify and export the instrumented sources.

The last test applies the shipped patch to a real upstream TMC2 checkout. It runs only when the environment
variable TMC2_UPSTREAM points to a checkout of commit d47e6ce (the others use small synthetic trees).
"""
import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("instrumentation_files", RACINE / "instrumentation" / "instrumentation_files.py")
inst = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(inst)

HAS_GIT = shutil.which("git") is not None


def _entry(path, raw, state="missing", repo="hm/x.cpp"):
    return {"built_path": path, "built_sha256": inst.sha(raw), "lf_sha256": None, "state": state, "repo_path": repo}


def _manifest(tmp_path, entries):
    p = tmp_path / "MANIFEST.json"
    p.write_text(json.dumps({"files": entries}), encoding="utf-8")
    return p


# ---------------------------------------------------------------- pure functions
def test_matches_accepts_the_built_form_and_the_lf_form():
    raw = b"int a;\r\nint b;\r\n"
    entry = {"built_sha256": inst.sha(raw), "lf_sha256": None}
    assert inst.matches(raw, entry)
    assert inst.matches(inst.lf(raw), {"built_sha256": None, "lf_sha256": inst.sha(inst.lf(raw))})
    # a build hash taken on the LF form also matches the same file stored with CRLF
    assert inst.matches(raw, {"built_sha256": inst.sha(inst.lf(raw)), "lf_sha256": None})
    # but the hash of a CRLF build cannot be recovered from an LF copy alone: that needs lf_sha256
    assert not inst.matches(inst.lf(raw), entry)
    assert not inst.matches(raw + b"x", entry)


def test_patched_paths_reads_the_git_headers():
    text = "diff --git a/src/A.cpp b/src/A.cpp\nindex 1..2\n--- a/src/A.cpp\n+++ b/src/A.cpp\ndiff --git a/B.h b/B.h\n"
    assert inst.patched_paths(text) == ["src/A.cpp", "B.h"]


# ---------------------------------------------------------------- export of the HM files
def test_export_hm_copies_verified_files_and_records_them(tmp_path):
    root = tmp_path / "tmc2"
    rel = inst.HM_PREFIX + "source/Lib/TLibEncoder/TEncCu.cpp"
    raw = b"void f();\r\nvoid g();\r\n"
    (root / rel).parent.mkdir(parents=True)
    (root / rel).write_bytes(raw)
    entry = _entry(rel, raw, repo="hm/source/Lib/TLibEncoder/TEncCu.cpp")
    manifest = _manifest(tmp_path, [entry])
    hm_dir = tmp_path / "hm"

    done = inst.export_hm(root, manifest, hm_dir)

    assert done == [rel]
    out = hm_dir / "source/Lib/TLibEncoder/TEncCu.cpp"
    assert out.read_bytes() == b"void f();\nvoid g();\n"  # stored in the LF form
    saved = json.loads(manifest.read_text(encoding="utf-8"))["files"][0]
    assert saved["state"] == "in_repo" and saved["lf_sha256"] == inst.sha(out.read_bytes())


def test_export_hm_refuses_a_file_edited_since_the_lot(tmp_path):
    root = tmp_path / "tmc2"
    good, edited = inst.HM_PREFIX + "a.cpp", inst.HM_PREFIX + "b.cpp"
    for rel, data in ((good, b"one\n"), (edited, b"two EDITED\n")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
    manifest = _manifest(tmp_path, [_entry(good, b"one\n", repo="hm/a.cpp"), _entry(edited, b"two\n", repo="hm/b.cpp")])
    before = manifest.read_text(encoding="utf-8")

    with pytest.raises(SystemExit, match="differs"):
        inst.export_hm(root, manifest, tmp_path / "hm")

    assert not (tmp_path / "hm").exists()  # all-or-nothing: the good file was not copied either
    assert manifest.read_text(encoding="utf-8") == before


def test_export_hm_refuses_a_missing_file(tmp_path):
    rel = inst.HM_PREFIX + "a.cpp"
    manifest = _manifest(tmp_path, [_entry(rel, b"one\n", repo="hm/a.cpp")])
    with pytest.raises(SystemExit, match="absent"):
        inst.export_hm(tmp_path / "empty", manifest, tmp_path / "hm")


def test_apply_hm_overlays_exported_files_and_reports_the_missing_ones(tmp_path):
    root = tmp_path / "tmc2"
    rel_ok, rel_todo = inst.HM_PREFIX + "ok.cpp", inst.HM_PREFIX + "todo.cpp"
    (root / rel_ok).parent.mkdir(parents=True)
    (root / rel_ok).write_bytes(b"upstream\n")
    hm_dir = tmp_path / "hm"
    hm_dir.mkdir()
    (hm_dir / "ok.cpp").write_bytes(b"instrumented\n")
    ok = _entry(rel_ok, b"instrumented\n", state="in_repo", repo="hm/ok.cpp")
    todo = _entry(rel_todo, b"x\n", state="missing", repo="hm/todo.cpp")

    done, remaining = inst.apply_hm(root, _manifest(tmp_path, [ok, todo]), hm_dir)

    assert done == [rel_ok] and remaining == [rel_todo]
    assert (root / rel_ok).read_bytes() == b"instrumented\n"


# ---------------------------------------------------------------- patch application
@pytest.mark.skipif(not HAS_GIT, reason="git not available")
def test_apply_patch_roundtrip_on_crlf_files_and_is_idempotent(tmp_path):
    old, new = tmp_path / "a", tmp_path / "b"
    for d, text in ((old, b"line1\nline2\nline3\n"), (new, b"line1\nline2 CHANGED\nline3\n")):
        (d / "src").mkdir(parents=True)
        (d / "src" / "x.cpp").write_bytes(text)
    patch = tmp_path / "t.patch"
    r = subprocess.run(["git", "-c", "core.autocrlf=false", "diff", "--no-index", "--no-prefix", "--no-color", "a", "b"],
                       cwd=tmp_path, capture_output=True)
    patch.write_bytes(r.stdout)
    extra = tmp_path / "extra"
    extra.mkdir()
    for name in inst.NEW_FILES:
        (extra / name).write_bytes(b"// new\r\n")

    root = tmp_path / "checkout"
    (root / "src").mkdir(parents=True)
    (root / "src" / "x.cpp").write_bytes(b"line1\r\nline2\r\nline3\r\n")  # upstream form: CRLF

    assert inst.apply_patch(root, patch, extra).startswith("applied")
    assert (root / "src" / "x.cpp").read_bytes() == b"line1\nline2 CHANGED\nline3\n"
    assert (root / "instrumentation" / "EnergyMapNative.cpp").read_bytes() == b"// new\n"
    assert inst.apply_patch(root, patch, extra) == "already applied"


@pytest.mark.skipif(not HAS_GIT, reason="git not available")
def test_apply_patch_rejects_a_tree_that_is_not_upstream(tmp_path):
    root = tmp_path / "tmc2"
    root.mkdir()
    with pytest.raises(SystemExit, match="missing"):
        inst.apply_patch(root)  # the real patch against an empty directory


# ---------------------------------------------------------------- shipped artefacts agree with each other
def test_shipped_manifest_matches_the_shipped_new_files_and_the_patch():
    manifest = inst.load_manifest()
    by_path = {e["built_path"]: e for e in manifest["files"]}
    for name in inst.NEW_FILES:
        data = (RACINE / "instrumentation" / "tmc2" / name).read_bytes()
        entry = by_path["instrumentation/" + name]
        assert entry["state"] == "in_repo" and inst.matches(data, entry), name
    patched = inst.patched_paths(inst.PATCH.read_text(encoding="utf-8"))
    for rel in patched:
        assert by_path[rel]["state"] == "in_repo" and by_path[rel]["repo_path"] == "tmc2/tmc2-native.patch", rel
    in_patch = {e["built_path"] for e in manifest["files"] if e["repo_path"] == "tmc2/tmc2-native.patch"}
    assert in_patch == set(patched)
    assert manifest["upstream"]["commit"] == "d47e6ce879206b8a7881ecabce9e1ad2e8254a38"
    assert b"\r" not in inst.PATCH.read_bytes()  # LF in Git: .gitattributes forces eol=lf on *.patch


def test_every_exported_hm_file_is_listed_as_in_repo():
    """Once Mohamed exports the HM files, the manifest state and the files on disk must agree."""
    for e in inst.load_manifest()["files"]:
        if e["repo_path"].startswith("hm/"):
            on_disk = (inst.HM_DIR / e["repo_path"][3:]).is_file()
            assert on_disk == (e["state"] == "in_repo"), e["built_path"]
            if on_disk:
                assert inst.matches((inst.HM_DIR / e["repo_path"][3:]).read_bytes(), e)


# ---------------------------------------------------------------- end to end on the real upstream commit
@pytest.mark.skipif(not os.environ.get("TMC2_UPSTREAM"), reason="set TMC2_UPSTREAM to an upstream checkout (commit d47e6ce)")
def test_patch_on_real_upstream_reproduces_the_lot_c_sources(tmp_path):
    upstream = Path(os.environ["TMC2_UPSTREAM"])
    patched = inst.patched_paths(inst.PATCH.read_text(encoding="utf-8"))
    for rel in patched:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(upstream / rel, tmp_path / rel)  # CRLF, as stored upstream

    assert inst.apply_patch(tmp_path).startswith("applied")

    good, bad = inst.verify(tmp_path)
    assert bad == []
    assert len(good) == len(patched) + len(inst.NEW_FILES)  # 5 patched + 2 new files


def test_verify_checks_hm_files_only_once_hm_exists_in_the_tree(tmp_path):
    """After the HM export the manifest lists the HM files as in_repo; `apply` must still work before CMake clones HM."""
    hm_rel = inst.HM_PREFIX + "a.cpp"
    entry = {"built_path": hm_rel, "built_sha256": inst.sha(b"x\n"), "lf_sha256": inst.sha(b"x\n"), "state": "in_repo",
             "repo_path": "hm/a.cpp"}
    manifest = _manifest(tmp_path, [entry])
    root = tmp_path / "tmc2"
    root.mkdir()
    assert inst.verify(root, manifest) == ([], [])                       # no HM folder yet: nothing to check, nothing missing
    assert inst.verify(root, manifest, include_hm=True)[1] == [(hm_rel, "absent")]
    (root / hm_rel).parent.mkdir(parents=True)
    (root / hm_rel).write_bytes(b"x\n")
    assert inst.verify(root, manifest) == ([hm_rel], [])                 # HM folder present: file checked and good
    (root / hm_rel).write_bytes(b"y\n")
    assert inst.verify(root, manifest)[1] == [(hm_rel, "differs")]


@pytest.mark.skipif(not (os.environ.get("TMC2_UPSTREAM") and os.environ.get("HM_PRISTINE_RDO")) or not HAS_GIT,
                    reason="set TMC2_UPSTREAM and HM_PRISTINE_RDO to replay the whole procedure except the compilation")
def test_full_replay_apply_then_overlay_then_verify(tmp_path):
    """The documented procedure on real upstream trees: apply, check HM, overlay HM, check everything."""
    upstream, hm = Path(os.environ["TMC2_UPSTREAM"]), Path(os.environ["HM_PRISTINE_RDO"])
    for rel in inst.patched_paths(inst.PATCH.read_text(encoding="utf-8")):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(upstream / rel, tmp_path / rel)
    for e in _hm_entries():                                   # the HM files as CMake leaves them (HM + TMC2 patch)
        dst = tmp_path / e["built_path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(hm / _rel(e), dst)

    assert inst.apply_patch(tmp_path).startswith("applied")
    good, bad = inst.verify(tmp_path)
    assert {_rel_path.split("HM-16.20+SCM-8.8/")[1] for _rel_path, why in bad if why == "differs"} == \
        {_rel(e) for e in _hm_entries() if b"energy_map::" in (inst.HM_DIR / e["repo_path"][3:]).read_bytes()}
    done, todo = inst.apply_hm(tmp_path)
    assert len(done) == 16 and todo == []
    good, bad = inst.verify(tmp_path)
    assert bad == [] and len(good) == 23                       # 7 TMC2 files + 16 HM files


# ---------------------------------------------------------------- our HM changes: 21 added lines in six files
HM_PROBES_PATCH = inst.HM_DIR / "hm-probes.patch"


def _hm_entries():
    return [e for e in inst.load_manifest()["files"] if e["repo_path"].startswith("hm/")]


def _rel(entry):
    return entry["built_path"].split("HM-16.20+SCM-8.8/")[1]


def test_hm_probes_patch_only_adds_lines_to_the_files_that_carry_probes():
    """The whole HM instrumentation is small and purely additive: 21 added lines, none removed, in six files."""
    data = HM_PROBES_PATCH.read_bytes()
    assert b"\r" not in data  # LF in Git
    text = data.decode("utf-8")
    added = [x for x in text.splitlines() if x.startswith("+") and not x.startswith("+++")]
    removed = [x for x in text.splitlines() if x.startswith("-") and not x.startswith("---")]
    assert len(added) == 21 and not removed
    patched = inst.patched_paths(text)
    with_probe = {_rel(e) for e in _hm_entries() if b"energy_map::" in (inst.HM_DIR / e["repo_path"][3:]).read_bytes()}
    assert len(patched) == 6 and set(patched) == with_probe
    assert all("EnergyMapNative.h" in "".join(x for x in added if "#include" in x) for _ in [0])  # the probe header is included


@pytest.mark.skipif(not os.environ.get("HM_PRISTINE_RDO") or not HAS_GIT,
                    reason="set HM_PRISTINE_RDO to HM-16.20+SCM-8.8 with TMC2's with_RDO patch applied")
def test_hm_probes_patch_on_real_hm_reproduces_the_exported_files(tmp_path):
    """Ten exported files are identical to HM + TMC2's patch; the patch turns the other six into the exported ones."""
    hm = Path(os.environ["HM_PRISTINE_RDO"])
    patched = inst.patched_paths(HM_PROBES_PATCH.read_text(encoding="utf-8"))
    for e in _hm_entries():
        rel = _rel(e)
        exported = inst.lf((inst.HM_DIR / e["repo_path"][3:]).read_bytes())
        if rel not in patched:
            assert inst.lf((hm / rel).read_bytes()) == exported, f"{rel} should be identical to HM + TMC2 patch"
        else:
            (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / rel).write_bytes(inst.lf((hm / rel).read_bytes()))
    r = subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn", str(HM_PROBES_PATCH)],
                       cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for e in _hm_entries():
        if _rel(e) in patched:
            assert (tmp_path / _rel(e)).read_bytes() == inst.lf((inst.HM_DIR / e["repo_path"][3:]).read_bytes()), _rel(e)


# ---------------------------------------------------------------- the atlas bitstream is outside the ten stages
def test_the_atlas_writer_is_not_one_of_the_ten_instrumented_stages():
    """The article says TMC2 writes the atlas (patch information) bitstream after the encoder proper, outside the
    ten stages. Our patch must therefore not touch the application file that calls the bitstream writer, nor add a probe
    around it."""
    text = (RACINE / "instrumentation" / "tmc2" / "tmc2-native.patch").read_text(encoding="utf-8", errors="replace")
    assert not [p for p in inst.patched_paths(text) if "PccAppEncoder" in p or "Bitstream" in p]
    added = "\n".join(line for line in text.splitlines() if line.startswith("+"))
    assert "bitstreamWriter" not in added and "PCCBitstreamWriter" not in added


@pytest.mark.skipif(not os.environ.get("TMC2_UPSTREAM"), reason="set TMC2_UPSTREAM to an upstream checkout (commit d47e6ce)")
def test_upstream_runs_the_atlas_writer_after_the_encoder():
    src = (Path(os.environ["TMC2_UPSTREAM"]) / "source" / "app" / "PccAppEncoder" / "PccAppEncoder.cpp").read_text(
        encoding="utf-8", errors="replace")
    assert 0 <= src.index("encoder.encode(") < src.index("bitstreamWriter.encode(")


@pytest.mark.skipif(not os.environ.get("TMC2_UPSTREAM"), reason="set TMC2_UPSTREAM to an upstream checkout (commit d47e6ce)")
def test_upstream_encoder_sources_contain_no_gpu_code():
    root = Path(os.environ["TMC2_UPSTREAM"]) / "source" / "lib" / "PccLibEncoder"
    hits = [p.name for p in root.rglob("*") if p.suffix in (".cpp", ".h", ".cu", ".txt")
            and any(w in p.read_text(encoding="utf-8", errors="replace").lower() for w in ("cuda", "opencl"))]
    assert not hits, hits
