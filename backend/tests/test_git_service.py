from pathlib import Path

from app.git_service import GitService


def configure_repo(service: GitService):
    assert service.initialize()["initialized"]
    service.run("git", "config", "user.name", "Test User")
    service.run("git", "config", "user.email", "test@example.com")


def test_commit_preserves_current_branch_and_generates_message(tmp_path: Path):
    service = GitService(tmp_path)
    configure_repo(service)
    service.run("git", "checkout", "-b", "approved")
    (tmp_path / "change.txt").write_text("updated", encoding="utf-8")

    result = service.stage_and_commit("", True)

    assert result["committed"]
    assert service.branch() == "approved"
    assert service.latest_commit()["subject"] == "Project update"


def test_secret_content_is_detected_before_commit(tmp_path: Path):
    service = GitService(tmp_path)
    configure_repo(service)
    (tmp_path / "config.py").write_text("api_key = " + '"live-secret-value"', encoding="utf-8")

    assert "config.py" in service.check_secrets()


def test_ignored_private_database_does_not_block_eligible_commit(tmp_path: Path):
    service = GitService(tmp_path)
    configure_repo(service)
    (tmp_path / ".gitignore").write_text("*.db\n", encoding="utf-8")
    (tmp_path / "private.db").write_bytes(b"private")
    (tmp_path / "change.txt").write_text("updated", encoding="utf-8")

    result = service.stage_and_commit("Test update", True)

    assert result["committed"]
    assert "private.db" not in service.run("git", "show", "--pretty=", "--name-only", "HEAD")["stdout"]


def test_push_uses_current_branch_and_verifies_remote(tmp_path: Path):
    service = GitService(tmp_path)
    configure_repo(service)
    service.run("git", "checkout", "-b", "approved")
    (tmp_path / "change.txt").write_text("updated", encoding="utf-8")
    service.stage_and_commit("Test update", True)

    bare = tmp_path.parent / "remote.git"
    service.run("git", "init", "--bare", str(bare))
    service.run("git", "remote", "add", "origin", str(bare))

    result = service.push(True)

    assert result["branch"] == "approved"
    assert result["remote_verified"] is True
