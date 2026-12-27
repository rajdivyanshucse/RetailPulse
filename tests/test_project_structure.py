"""Lightweight Phase 1 repository structure and hygiene validation tests.

Uses only the Python standard library so it can run before installing
third-party dependencies from requirements.txt.
"""

from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestProjectStructure(unittest.TestCase):
    """Validate required Phase 1 directories, files, and hygiene rules."""

    REQUIRED_DIRS = [
        "data/raw",
        "data/processed",
        "notebooks",
        "src/config",
        "src/ingestion",
        "src/cleaning",
        "src/transformation",
        "src/validation",
        "src/utils",
        "sql/schema",
        "sql/staging",
        "sql/analytics",
        "sql/reports",
        "powerbi/dashboards",
        "powerbi/measures",
        "powerbi/documentation",
        "reports/figures",
        "reports/business_insights",
        "docs",
        "tests",
        "logs",
    ]

    REQUIRED_FILES = [
        "data/README.md",
        "docs/PROJECT_PLAN.md",
        "docs/BUSINESS_REQUIREMENTS.md",
        "docs/TECH_STACK.md",
        "docs/DATABASE_DESIGN.md",
        "docs/KPI_DICTIONARY.md",
        "docs/ARCHITECTURE.md",
        "requirements.txt",
        ".gitignore",
        ".env.example",
        "README.md",
        "PROJECT_STATUS.md",
    ]

    def test_required_directories_exist(self) -> None:
        missing = [d for d in self.REQUIRED_DIRS if not (REPO_ROOT / d).is_dir()]
        self.assertEqual(missing, [], f"Missing directories: {missing}")

    def test_required_files_exist_and_non_empty(self) -> None:
        issues = []
        for rel_path in self.REQUIRED_FILES:
            path = REPO_ROOT / rel_path
            if not path.is_file():
                issues.append(f"Missing file: {rel_path}")
            elif path.stat().st_size == 0:
                issues.append(f"Empty file: {rel_path}")
        self.assertEqual(issues, [], "\n".join(issues))

    def test_no_raw_or_processed_datasets_tracked_in_git(self) -> None:
        result = subprocess.run(
            ["git", "ls-files", "data/raw", "data/processed"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        tracked = [
            line.strip()
            for line in result.stdout.splitlines()
            if line.strip() and not line.strip().endswith(".gitkeep")
        ]
        self.assertEqual(tracked, [], f"Tracked dataset files found in Git: {tracked}")

    def test_no_real_env_file_exists(self) -> None:
        self.assertFalse(
            (REPO_ROOT / ".env").exists(),
            "A local .env file should not be committed or present in baseline checks.",
        )

    def test_gitignore_covers_required_categories(self) -> None:
        content = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        expected_patterns = [
            ".venv/",
            "__pycache__/",
            ".ipynb_checkpoints/",
            ".env",
            "logs/*",
            "*.tmp",
            "data/raw/*",
            "data/processed/*",
            ".pytest_cache/",
        ]
        missing = [p for p in expected_patterns if p not in content]
        self.assertEqual(missing, [], f"Missing .gitignore patterns: {missing}")

    def test_requirements_lines_valid(self) -> None:
        lines = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        req_pattern = re.compile(r"^[A-Za-z0-9_.\-\[\]]+(?:[<>=!~]+[A-Za-z0-9_.*,<>=!~]+)*$")
        invalid = []
        pkg_count = 0
        for idx, raw_line in enumerate(lines, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            pkg_count += 1
            if not req_pattern.match(line):
                invalid.append(f"Line {idx}: {line}")
        self.assertGreater(pkg_count, 0, "requirements.txt must declare dependencies")
        self.assertEqual(invalid, [], f"Invalid requirements entries: {invalid}")

    def test_env_example_uses_placeholders(self) -> None:
        content = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        for key in ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD", "DATABASE_URL"):
            self.assertIn(f"{key}=", content, f"Missing {key} in .env.example")
        self.assertIn("your_db_password", content)

    def test_no_mern_stack_files(self) -> None:
        forbidden = ["package.json", "package-lock.json", "yarn.lock", "tsconfig.json"]
        found = [f for f in forbidden if (REPO_ROOT / f).exists()]
        self.assertEqual(found, [], f"Unexpected JS/MERN files: {found}")


if __name__ == "__main__":
    unittest.main()
