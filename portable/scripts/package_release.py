"""Build the self-contained MantleOS_Portable.zip release bundle and SHA256SUMS.txt."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
ZIP_PATH = DIST / "MantleOS_Portable.zip"
SUMS_PATH = DIST / "SHA256SUMS.txt"

INCLUDE_FILES = [
    "README.md",
    "MantleOS_LLM_Artifact.md",
    "framework/MantleOS_Blueprint.md",
    "framework/check.py",
    "elements/sequence.py",
    "elements/binding.py",
    "elements/plan.py",
    "examples/ReplaceRange.anchor",
    "examples/ReviseQueue.anchor",
    "examples/EditDocument.anchor",
    "examples/EditQueue.anchor",
    "examples/ConfirmDocument.anchor",
    "examples/CommitQueue.anchor",
    "examples/ConfirmWrite.anchor",
    "examples/ConfirmHandoff.anchor",
    "examples/SelectRange.anchor",
    "examples/SelectAll.anchor",
    "examples/FindLiteral.anchor",
    "examples/ReplaceLiteral.anchor",
    "examples/RecordHistory.anchor",
    "examples/UndoHistory.anchor",
    "examples/RedoHistory.anchor",
    "examples/ResetHistory.anchor",
    "examples/ProjectDocument.anchor",
    "examples/ProjectQueue.anchor",
    "examples/EditorEvents.anchor",
    "examples/EditorCommands.json",
    "examples/FilePlans.json",
    "examples/StatePlans.json",
    "examples/NotepadCommandRoute.anchor",
    "examples/AdapterContracts.md",
    "examples/reconstruct_editor.py",
    "examples/real_host.py",
    "examples/reconstructed_face.py",
    "examples/DesktopFaceContract.md",
    "tests/test_reconstructed_face.py",
    "evidence/desktop-face-qualification.md",
    "examples/ProductionAdapterInventory.md",
    "tests/test_real_host.py",
    "evidence/real-host-qualification.md",
    "tests/test_reconstructed_editor.py",
    "evidence/reconstruction-qualification.md",
    "examples/FileWritePolicy.anchor",
    "examples/EditorFace.json",
    "examples/ConfirmSelectedMatch.anchor",
    "examples/ReplaceDocument.anchor",
    "examples/InsertDocument.anchor",
    "examples/DeleteDocument.anchor",
    "genesis/__init__.py",
    "genesis/circuits.py",
    "genesis/anchor.py",
    "genesis/geometry.py",
    "genesis/closure.py",
    "genesis/supply.py",
    "genesis/continuity.py",
    "genesis/immunity.py",
    "genesis/audit.py",
    "anchors/count-four.anchor",
    "anchors/echo.anchor",
    "anchors/fit.anchor",
    "anchors/fourth.anchor",
    "anchors/freshness.anchor",
    "anchors/inbox.anchor",
    "anchors/long-reset.anchor",
    "anchors/parity-xor.anchor",
    "anchors/parity.anchor",
    "anchors/remember.anchor",
    "anchors/rhythm.anchor",
    "anchors/route.anchor",
    "anchors/startle-reflex.anchor",
    "lab/lab.py",
    "lab/lab.template.html",
    "lab/continuity.js",
    "lab/immunity.js",
    "lab/verify_immunity.mjs",
    "runtime/Heart.py",
    "runtime/TheCompiler.py",
    "protocol/TOOLS.json",
    "protocol/client.py",
    "adapters/broker_local.py",
    "adapters/broker_alt.py",
    "adapters/broker_llm.py",
    "hosts/calculator_app/pyproject.toml",
    "hosts/calculator_app/app.py",
    "hosts/editor_app/pyproject.toml",
    "hosts/editor_app/editor.py",
    "hosts/biosoftware_inbox/pyproject.toml",
    "hosts/biosoftware_inbox/biosoftware.py",
    "demos/run_hermes_demo.py",
    "demos/parity-plan.json",
    "scripts/sync_genesis_core.py",
    "scripts/build_llm_artifact.py",
    "scripts/package_release.py",
    "tests/test_sequence_element.py",
    "tests/test_element_binding.py",
    "tests/test_face_events.py",
    "tests/test_command_plan.py",
    "tests/test_genesis_foundation.py",
    "tests/test_tensor_geometry.py",
    "tests/test_rh_verification.py",
    "tests/test_runtime_and_protocol.py",
    "tests/test_acceptance_38.py",
    "evidence/sequence-element.md",
    "evidence/element-binding.md",
    "evidence/state-transition.md",
    "evidence/freshness.md",
    "evidence/observation-match.md",
    "evidence/commit-plan.md",
    "evidence/face-projection.md",
    "evidence/face-events.md",
    "evidence/command-payloads.md",
    "evidence/binding-consolidation.md",
    "evidence/owner-handoff.md",
    "evidence/sequence-observation.md",
    "evidence/literal-search.md",
    "evidence/history-policy.md",
    "evidence/command-contracts.md",
    "evidence/command-assembly.md",
    "evidence/file-owner-plans.md",
    "evidence/release-readiness.md",
    "evidence/file-eligibility.md",
    "evidence/state-owner-plans.md",
    "evidence/rc-handoff.md",
    "tests/test_file_write_policy.py",
    "tests/test_release_packaging.py",
    "evidence/acceptance_receipts.json",
    "evidence/hermes_demo_report.json",
    "evidence/immunity.json",
    "evidence/Genesis.html",
]


def file_digest(path: Path) -> str:
    h = sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    DIST.mkdir(parents=True, exist_ok=True)
    missing = [rel for rel in INCLUDE_FILES if not (ROOT / rel).is_file()]
    if missing:
        raise RuntimeError(f"Missing files for release bundle: {missing}")

    lines: list[str] = []
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in INCLUDE_FILES:
            src = ROOT / rel
            info = zipfile.ZipInfo(rel)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zf.writestr(info, src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
            lines.append(f"{file_digest(src)}  {rel}")

    zip_digest = file_digest(ZIP_PATH)
    lines.append(f"{zip_digest}  dist/MantleOS_Portable.zip")
    SUMS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Packaged {len(INCLUDE_FILES)} files -> {ZIP_PATH} (sha256={zip_digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
