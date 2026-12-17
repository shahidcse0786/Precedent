
import re
from pathlib import PurePosixPath


def parse_diff(diff_text: str) -> dict:
    """Extract changed files, additions, deletions, and diff sections."""

    files = []
    current_file = None

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            match = re.match(
                r"diff --git a/(.+) b/(.+)",
                line,
            )

            if match:
                current_file = {
                    "old_path": match.group(1),
                    "new_path": match.group(2),
                    "additions": [],
                    "deletions": [],
                    "hunks": [],
                }
                files.append(current_file)

        elif line.startswith("+++ b/") and current_file:
            current_file["new_path"] = line[6:]

        elif line.startswith("@@") and current_file:
            current_file["hunks"].append(line)

        elif current_file and line.startswith("+") and not line.startswith("+++"):
            current_file["additions"].append(line[1:])

        elif current_file and line.startswith("-") and not line.startswith("---"):
            current_file["deletions"].append(line[1:])

    for file_info in files:
        file_info["addition_count"] = len(file_info["additions"])
        file_info["deletion_count"] = len(file_info["deletions"])

    return {
        "files": files,
        "changed_file_count": len(files),
        "total_additions": sum(f["addition_count"] for f in files),
        "total_deletions": sum(f["deletion_count"] for f in files),
    }


def get_changed_paths(diff_text: str) -> list[str]:
    """Return safe, unique paths changed in a diff."""

    parsed = parse_diff(diff_text)
    paths = []

    for file_info in parsed["files"]:
        path = file_info["new_path"]

        if path == "/dev/null":
            path = file_info["old_path"]

        pure_path = PurePosixPath(path)

        if pure_path.is_absolute() or ".." in pure_path.parts:
            continue

        if path not in paths:
            paths.append(path)

    return paths
