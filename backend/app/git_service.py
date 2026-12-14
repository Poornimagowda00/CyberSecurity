import os
import re
import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

class GitService:
    def __init__(self, root: Path = PROJECT_ROOT):
        self.root = root

    def run(self, *args: str, timeout: int = 120):
        completed = subprocess.run(
            list(args), cwd=self.root, capture_output=True, text=True,
            timeout=timeout, check=False,
        )
        return {
            "success": completed.returncode == 0,
            "code": completed.returncode,
            "stdout": completed.stdout.strip(),
            "stderr": completed.stderr.strip(),
        }

    def git_available(self):
        executable = shutil.which("git")
        return bool(executable), executable

    def is_repository(self):
        if not self.git_available()[0]:
            return False
        result = self.run("git", "rev-parse", "--is-inside-work-tree")
        if not result["success"]:
            return False
        return Path(self.run("git", "rev-parse", "--show-toplevel")["stdout"]).resolve() == self.root.resolve()

    def initialize(self):
        available, _ = self.git_available()
        if not available:
            raise RuntimeError("Git is not installed or is not available in PATH")
        if self.is_repository():
            return {"initialized": True, "message": "Repository already initialized"}
        result = self.run("git", "init")
        if not result["success"]:
            raise RuntimeError(result["stderr"] or "Could not initialize Git repository")
        branch = self.run("git", "branch", "-M", "main")
        if not branch["success"]:
            raise RuntimeError(branch["stderr"] or "Could not set the main branch")
        return {"initialized": True, "message": "Initialized Git repository and set branch to main"}

    def branch(self):
        result = self.run("git", "branch", "--show-current")
        return result["stdout"] or "main"

    def remotes(self):
        result = self.run("git", "remote", "-v")
        remotes = []
        if result["success"]:
            for line in result["stdout"].splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    remotes.append({"name": parts[0], "url": parts[1]})
        unique = {}
        for remote in remotes:
            unique[remote["name"]] = remote["url"]
        return [{"name": name, "url": url} for name, url in unique.items()]

    def status(self):
        if not self.is_repository():
            return {"initialized": False, "branch": "", "changed_files": [], "changed_count": 0, "remotes": [], "has_conflicts": False}
        porcelain = self.run("git", "status", "--porcelain=v1")
        files = []
        conflicts = []
        for line in porcelain["stdout"].splitlines():
            if len(line) >= 4:
                code = line[:2]
                path = line[3:].strip()
                files.append({"status": code, "path": path})
                if code in ("UU", "AA", "DD"):
                    conflicts.append(path)
        return {
            "initialized": True,
            "branch": self.branch(),
            "changed_files": files,
            "changed_count": len(files),
            "remotes": self.remotes(),
            "has_conflicts": bool(conflicts),
            "conflicts": conflicts,
        }

    def validate_repository_url(self, url: str):
        url = url.strip()
        if re.match(r"^git@[^:\s]+:[^\s]+(?:\.git)?$", url):
            return True
        if re.match(r"^https://github\.com/[^\s/]+/[^\s/]+(?:\.git)?$", url):
            return True
        if re.match(r"^ssh://git@[^\s/]+/[^\s/]+/[^\s/]+(?:\.git)?$", url):
            return True
        return False

    def connect(self, url: str):
        if not self.validate_repository_url(url):
            raise RuntimeError("Invalid GitHub repository URL. Use HTTPS or SSH.")
        if not self.is_repository():
            self.initialize()
        existing = {remote["name"]: remote["url"] for remote in self.remotes()}
        if "origin" in existing:
            if existing["origin"] != url:
                raise RuntimeError("Origin already exists with a different URL. Remove or change it manually before reconnecting.")
            return {"connected": True, "remote":"origin", "url":url}
        result = self.run("git", "remote", "add", "origin", url)
        if not result["success"]:
            raise RuntimeError(result["stderr"] or "Could not add GitHub remote")
        return {"connected": True, "remote":"origin", "url":url}

    def check_secrets(self):
        suspicious = []
        for path in self.root.rglob("*"):
            if not path.is_file() or ".git" in path.parts:
                continue
            name = path.name.lower()
            if (name == ".env" or name == "credentials.json" or name.endswith(".pem") or name.endswith(".key")):
                suspicious.append(str(path.relative_to(self.root)))
        return sorted(set(suspicious))

    def stage_and_commit(self, message: str, confirm: bool):
        if not confirm:
            raise RuntimeError("Explicit confirmation is required before staging and committing")
        if not self.is_repository():
            self.initialize()
        if self.status()["has_conflicts"]:
            raise RuntimeError("Merge conflicts detected. Resolve them before pushing.")
        secret_files = self.check_secrets()
        if secret_files:
            raise RuntimeError("Secret or private files detected: " + ", ".join(secret_files[:10]))
        add = self.run("git", "add", "--all")
        if not add["success"]:
            raise RuntimeError(add["stderr"] or "Could not stage project files")
        staged = self.run("git", "diff", "--cached", "--name-status")
        status = self.status()
        if status["changed_count"] == 0 and not staged["stdout"]:
            raise RuntimeError("No changes to commit")
        commit_message = message.strip() or "Project update"
        commit = self.run("git", "commit", "-m", commit_message)
        if not commit["success"]:
            stderr = commit["stderr"].lower()
            if "nothing to commit" in stderr:
                raise RuntimeError("No changes to commit")
            raise RuntimeError(commit["stderr"] or "Could not create commit")
        return {"committed": True, "message": commit_message, "output": commit["stdout"] or commit["stderr"], "staged_files": staged["stdout"]}

    def push(self, confirm: bool):
        if not confirm:
            raise RuntimeError("Explicit confirmation is required before the first push")
        remotes = self.remotes()
        if not any(remote["name"] == "origin" for remote in remotes):
            raise RuntimeError("No origin remote is configured")
        branch_result = self.run("git", "branch", "-M", "main")
        if not branch_result["success"]:
            raise RuntimeError(branch_result["stderr"] or "Could not set main branch")
        push = self.run("git", "push", "-u", "origin", "main", timeout=300)
        if not push["success"]:
            message = push["stderr"] or push["stdout"] or "Push failed"
            if "authentication" in message.lower() or "permission denied" in message.lower():
                message = "GitHub authentication or permission denied. Configure Git Credential Manager or SSH keys."
            elif "rejected" in message.lower():
                message = "Push rejected. Pull latest changes or resolve remote differences before pushing."
            raise RuntimeError(message)
        return {"pushed": True, "branch": "main", "output": push["stdout"] or push["stderr"]}

    def pull(self):
        if not any(remote["name"] == "origin" for remote in self.remotes()):
            raise RuntimeError("No origin remote is configured")
        pull = self.run("git", "pull", "--ff-only", "origin", "main", timeout=300)
        if not pull["success"]:
            raise RuntimeError(pull["stderr"] or "Pull failed")
        return {"pulled": True, "output": pull["stdout"]}


git_service = GitService()
