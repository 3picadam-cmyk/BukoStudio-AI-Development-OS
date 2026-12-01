"""Review the exact contents of a local release directory without changing them."""

import argparse
import os
from pathlib import Path
import re
import stat
import sys


MAX_FILE_BYTES = 4 * 1024 * 1024
SENSITIVE_NAMES = {
    ".aws", ".azure", ".git", ".git-credentials", ".kube", ".netrc", ".npmrc",
    ".pypirc", ".ssh", "_netrc", "auth.json", "cookies.txt", "kubeconfig",
    "login data", "settings.local.json", "workspace.json", "workspace-mobile.json",
}
GENERATED_NAMES = {".DS_Store", ".pytest_cache", ".venv", "__pycache__", "node_modules"}
PRIVATE_SUFFIXES = {".db", ".kdbx", ".key", ".ovpn", ".p12", ".pem", ".pfx",
                    ".ppk", ".sqlite", ".sqlite3", ".log"}
BINARY_SUFFIXES = {
    ".7z", ".bin", ".bmp", ".dll", ".docx", ".exe", ".gif", ".gz", ".ico", ".jar",
    ".jpeg", ".jpg", ".mp3", ".mp4", ".pdf", ".png", ".pptx", ".so", ".tar",
    ".tgz", ".wav", ".webp", ".whl", ".xlsx", ".xz", ".zip",
}
PRIVATE_BASENAME = re.compile(
    r"^(?:id_(?:rsa|ed25519|ecdsa|dsa)(?:\..*)?|"
    r"(?:credentials?|client[_-]?secrets?|service[_-]?accounts?|cookies|"
    r"passwords?|tokens?)(?:[._-].*)?)$", re.I,
)
TOKEN = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{35,}|"
    r"glpat-[A-Za-z0-9_-]{16,}|sk-(?:ant-|proj-|or-v1-)?[A-Za-z0-9_-]{20,}|"
    r"xox[baprs]-[A-Za-z0-9-]{16,}|(?:AKIA|ASIA)[A-Z0-9]{16}|"
    r"AIza[A-Za-z0-9_-]{35}|hf_[A-Za-z0-9]{24,}|npm_[A-Za-z0-9]{24,})\b"
)
ASSIGNED_SECRET = re.compile(
    r"""(?im)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|"""
    r"""password|passwd|secret[_-]?key)["']?\s*[:=]\s*["']?([A-Za-z0-9/+_.=-]{12,})"""
)
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----")
WEBHOOK = re.compile(
    r"https://(?:hooks\.slack\.com/services/[A-Za-z0-9/_-]+|"
    r"(?:canary\.|ptb\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+)", re.I,
)
CREDENTIAL_URL = re.compile(r"\b[a-z][a-z0-9+.\-]*://[^\s/:@]+:[^\s/@]+@", re.I)
BEARER = re.compile(r"\bbearer\s+[A-Za-z0-9_.=/-]{20,}", re.I)
HOME_PATH = re.compile(
    r"(?i)(?:\b[A-Z]:[\\/]+Users[\\/]+|(?<![\w/])/(?:Users|home)/)"
    r"(?![<$%{~])[^\s/\\\"'<>|]+"
)
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
RESERVED_DOMAINS = {"example.com", "example.org", "example.net"}
PHONE = re.compile(
    r"(?<![\w+])(?:\+[1-9]\d{0,2}[ .()-]?(?:\d[ .()-]?){8,13}\d|"
    r"\(\d{3}\)\s?\d{3}[- ]\d{4})(?!\w)"
)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def content_findings(value):
    findings = set()
    for rule, label in ((TOKEN, "credential pattern"), (ASSIGNED_SECRET, "secret assignment"),
                        (PRIVATE_KEY, "private key"), (WEBHOOK, "private webhook"),
                        (CREDENTIAL_URL, "credentials in URL"), (BEARER, "bearer credential"),
                        (HOME_PATH, "personal filesystem path"), (PHONE, "possible phone number")):
        if rule.search(value):
            findings.add(label)
    for match in EMAIL.finditer(value):
        domain = match.group(1).lower()
        if domain not in RESERVED_DOMAINS and not domain.endswith((".example", ".test", ".invalid")):
            findings.add("possible email address")
            break
    return findings


def public_location(parts):
    safe_parts = []
    for part in parts:
        if content_findings(part):
            safe_parts.append("[redacted name]")
        else:
            # Escape terminal controls, directional formatting characters and delimiters.
            safe_parts.append(re.sub(r"[^A-Za-z0-9._ -]", "?", part))
    return "/".join(safe_parts) or "."


def is_link(mode_info):
    return stat.S_ISLNK(mode_info.st_mode) or bool(
        getattr(mode_info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def review(root):
    findings = []
    files = 0

    def report(parts, label):
        findings.append((public_location(parts), label))

    try:
        root_info = root.lstat()
    except OSError:
        return 0, [(".", "directory unavailable")]
    if is_link(root_info) or not stat.S_ISDIR(root_info.st_mode):
        return 0, [(".", "expected a directory without a link or reparse point")]

    pending = [(root, ())]
    while pending:
        directory, prefix = pending.pop()
        try:
            with os.scandir(directory) as listing:
                entries = sorted(listing, key=lambda entry: entry.name)
        except OSError:
            report(prefix, "unreadable directory")
            continue
        for entry in entries:
            parts = (*prefix, entry.name)
            try:
                # Windows DirEntry.stat() can omit the link count. Query the path itself.
                info = os.lstat(entry.path)
                if is_link(info):
                    report(parts, "link or reparse point")
                    continue
                is_dir = stat.S_ISDIR(info.st_mode)
                if is_dir and not prefix and entry.name == ".git":
                    continue
                name = entry.name.lower()
                suffix = Path(name).suffix
                if (name in SENSITIVE_NAMES or PRIVATE_BASENAME.fullmatch(name)
                        or name == ".env" or name.startswith(".env.") or name.endswith(".env")
                        or suffix in PRIVATE_SUFFIXES):
                    report(parts, "sensitive filename")
                if entry.name in GENERATED_NAMES or suffix in {".pyc", ".pyo"}:
                    report(parts, "generated local artifact")
                for label in content_findings(entry.name):
                    report(parts, label + " in filename")
                if is_dir:
                    pending.append((Path(entry.path), parts))
                    continue
                if not stat.S_ISREG(info.st_mode):
                    report(parts, "unsupported filesystem entry")
                    continue
                files += 1
                if info.st_nlink > 1:
                    report(parts, "file has multiple hard links")
                    continue
                if suffix in BINARY_SUFFIXES:
                    report(parts, "binary file type")
                    continue
                if info.st_size > MAX_FILE_BYTES:
                    report(parts, "file exceeds review limit")
                    continue
                with open(entry.path, "rb") as stream:
                    data = stream.read(MAX_FILE_BYTES + 1)
                if len(data) > MAX_FILE_BYTES:
                    report(parts, "file exceeds review limit")
                    continue
                contents = data.decode("utf-8-sig")
                if CONTROL.search(contents):
                    report(parts, "binary or control characters")
                for label in content_findings(contents):
                    report(parts, label)
            except UnicodeDecodeError:
                report(parts, "binary or invalid UTF-8")
            except OSError:
                report(parts, "unreadable entry")
    return files, sorted(findings)


def main():
    parser = argparse.ArgumentParser(
        description="Review a local UTF-8 text release and print relative locations and categories.",
        epilog="Includes hidden files. Skips only the top-level .git directory. Links, binary "
               "files and files larger than 4 MiB require review. Heuristics can miss private "
               "material and can flag harmless examples. Check authorship, licenses, privacy "
               "and repository history separately before publishing.",
    )
    parser.add_argument("directory", type=Path, help="exact release tree to review")
    args = parser.parse_args()
    files, findings = review(args.directory)
    for location, label in findings:
        print(f"{location}  [{label}]")
    print(f"Reviewed {files} files. Findings: {len(findings)}.")
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
