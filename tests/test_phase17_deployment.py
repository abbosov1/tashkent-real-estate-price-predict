"""Phase 17 tests: verify deployment configuration, Dockerfile, startup script, and docs."""

from __future__ import annotations

from src.config import ARTIFACTS_DIR, DOCS_DIR, PROJECT_ROOT


def test_deployment_files_exist_and_secure() -> None:
    dockerfile = PROJECT_ROOT / "Dockerfile"
    dockerignore = PROJECT_ROOT / ".dockerignore"
    startup_sh = PROJECT_ROOT / "scripts" / "start_production.sh"
    deploy_doc = DOCS_DIR / "DEPLOYMENT.md"
    env_example = PROJECT_ROOT / ".env.example"

    for p in (dockerfile, dockerignore, startup_sh, deploy_doc, env_example):
        assert p.is_file(), f"Missing deployment file: {p}"

    df_text = dockerfile.read_text(encoding="utf-8")
    assert "USER appuser" in df_text, "Dockerfile should run as non-root user"
    assert "HEALTHCHECK" in df_text
    assert ".env" in dockerignore.read_text(encoding="utf-8")
    assert (ARTIFACTS_DIR / "metadata" / "model_metadata.json").is_file()
