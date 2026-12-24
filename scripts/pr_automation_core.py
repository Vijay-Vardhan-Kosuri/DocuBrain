"""Shared GitHub PR automation engine for DocuBrain (110 PRs across 8 phases)."""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass(frozen=True)
class PRSpec:
    number: int
    phase: str
    title: str
    commit_message: str
    developer: int  # 1 or 2

    @property
    def branch_name(self) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-")[:45]
        return f"pr-{self.number:03d}-{slug}"


# All 110 PRs across Phases 1-8, alternating between Developer 1 (odd) and Developer 2 (even)
RAW_PRS: list[tuple[int, str, str, str]] = [
    # Phase 1 – Project Foundation and Infrastructure (001-015)
    (1, "Phase 1", "Initialize DocuBrain repository structure", "chore: initialize DocuBrain project structure"),
    (2, "Phase 1", "Add project README and development guidelines", "docs: add project overview and development guidelines"),
    (3, "Phase 1", "Configure Python backend environment", "build: configure Python backend environment"),
    (4, "Phase 1", "Initialize Django backend application", "feat: initialize Django backend application"),
    (5, "Phase 1", "Configure Django REST Framework", "build: configure Django REST Framework"),
    (6, "Phase 1", "Configure React frontend with Vite", "feat: initialize React frontend with Vite"),
    (7, "Phase 1", "Configure TypeScript and frontend aliases", "build: configure TypeScript and module aliases"),
    (8, "Phase 1", "Integrate Tailwind CSS styling infrastructure", "build: integrate Tailwind CSS"),
    (9, "Phase 1", "Configure MySQL database connectivity", "feat: configure MySQL database connectivity"),
    (10, "Phase 1", "Integrate Redis infrastructure", "feat: integrate Redis infrastructure"),
    (11, "Phase 1", "Configure Celery background task infrastructure", "feat: configure Celery background processing"),
    (12, "Phase 1", "Add Docker development environment", "build: add Docker development environment"),
    (13, "Phase 1", "Add environment configuration and validation", "feat: implement environment configuration validation"),
    (14, "Phase 1", "Configure centralized backend logging", "feat: implement centralized application logging"),
    (15, "Phase 1", "Add initial GitHub Actions CI workflow", "ci: add initial GitHub Actions pipeline"),
    # Phase 2 – Authentication and User Management (016-028)
    (16, "Phase 2", "Implement custom user model", "feat: implement custom user model"),
    (17, "Phase 2", "Add user registration API", "feat: implement user registration endpoint"),
    (18, "Phase 2", "Implement secure login functionality", "feat: implement secure user authentication"),
    (19, "Phase 2", "Add JWT access and refresh token handling", "feat: implement JWT token lifecycle management"),
    (20, "Phase 2", "Implement user logout and token revocation", "feat: implement secure logout and token revocation"),
    (21, "Phase 2", "Add email verification workflow", "feat: implement email verification workflow"),
    (22, "Phase 2", "Implement forgot password functionality", "feat: add password recovery workflow"),
    (23, "Phase 2", "Add secure password reset functionality", "feat: implement secure password reset"),
    (24, "Phase 2", "Implement user profile management", "feat: add user profile management"),
    (25, "Phase 2", "Add password change functionality", "feat: implement authenticated password changes"),
    (26, "Phase 2", "Implement user account deactivation", "feat: add account deactivation workflow"),
    (27, "Phase 2", "Add user session management", "feat: implement active session management"),
    (28, "Phase 2", "Implement authentication frontend screens", "feat: build authentication and account screens"),
    # Phase 3 – RBAC, Organizations and Workspaces (029-043)
    (29, "Phase 3", "Implement role database models", "feat: add dynamic role management models"),
    (30, "Phase 3", "Implement permission database models", "feat: add granular permission management models"),
    (31, "Phase 3", "Add role-permission assignment services", "feat: implement role permission assignment"),
    (32, "Phase 3", "Implement backend RBAC permission classes", "feat: enforce role permissions across API endpoints"),
    (33, "Phase 3", "Add Super Admin role and privileges", "feat: implement Super Admin authorization"),
    (34, "Phase 3", "Implement Organization Admin capabilities", "feat: add organization administration permissions"),
    (35, "Phase 3", "Add Workspace Manager permissions", "feat: implement workspace manager authorization"),
    (36, "Phase 3", "Add Document Manager permissions", "feat: implement document manager authorization"),
    (37, "Phase 3", "Implement AI Analyst and Standard User permissions", "feat: add AI analyst and standard user roles"),
    (38, "Phase 3", "Implement Viewer and Auditor permissions", "feat: add viewer and auditor access policies"),
    (39, "Phase 3", "Build role and permission administration screens", "feat: build RBAC administration interface"),
    (40, "Phase 3", "Implement organization management", "feat: add organization management functionality"),
    (41, "Phase 3", "Implement organization membership management", "feat: add organization membership workflows"),
    (42, "Phase 3", "Implement workspace management", "feat: add workspace management functionality"),
    (43, "Phase 3", "Add workspace invitations and membership controls", "feat: implement workspace invitations and membership"),
    # Phase 4 – Document Upload and Document Management (044-058)
    (44, "Phase 4", "Implement document database models", "feat: add document management data models"),
    (45, "Phase 4", "Add secure document storage service", "feat: implement secure document storage service"),
    (46, "Phase 4", "Implement PDF upload functionality", "feat: support PDF document uploads"),
    (47, "Phase 4", "Add DOC and DOCX document uploads", "feat: support Word document uploads"),
    (48, "Phase 4", "Add TXT and CSV document uploads", "feat: support text and CSV document uploads"),
    (49, "Phase 4", "Implement XLS and XLSX uploads", "feat: support spreadsheet document uploads"),
    (50, "Phase 4", "Add PPTX document upload support", "feat: support PowerPoint document uploads"),
    (51, "Phase 4", "Implement multi-document batch uploads", "feat: implement batch document uploading"),
    (52, "Phase 4", "Add file validation and duplicate detection", "feat: validate uploads and detect duplicate documents"),
    (53, "Phase 4", "Implement document metadata extraction", "feat: extract document metadata during upload"),
    (54, "Phase 4", "Add document tagging and categorization", "feat: implement document tagging and categories"),
    (55, "Phase 4", "Implement document version management", "feat: add document version management"),
    (56, "Phase 4", "Build document library interface", "feat: build document library interface"),
    (57, "Phase 4", "Implement document preview and download", "feat: add secure document preview and download"),
    (58, "Phase 4", "Add document deletion and restoration workflows", "feat: implement document lifecycle management"),
    # Phase 5 – Document Processing and Extraction Infrastructure (059-071)
    (59, "Phase 5", "Implement document processing job models", "feat: add document processing job tracking"),
    (60, "Phase 5", "Add asynchronous document processing pipeline", "feat: implement asynchronous document processing"),
    (61, "Phase 5", "Implement PDF text extraction", "feat: extract text from PDF documents"),
    (62, "Phase 5", "Add Word document text extraction", "feat: extract text from Word documents"),
    (63, "Phase 5", "Implement spreadsheet data extraction", "feat: extract structured spreadsheet content"),
    (64, "Phase 5", "Add PowerPoint text extraction", "feat: extract presentation content"),
    (65, "Phase 5", "Implement OCR for scanned documents", "feat: add OCR support for scanned documents"),
    (66, "Phase 5", "Add page-level document content storage", "feat: persist page-level extracted content"),
    (67, "Phase 5", "Implement document text normalization", "feat: normalize extracted document text"),
    (68, "Phase 5", "Add configurable document chunking", "feat: implement configurable document chunking"),
    (69, "Phase 5", "Implement processing retry and failure handling", "feat: add document processing retry management"),
    (70, "Phase 5", "Build document processing status interface", "feat: display document processing progress and status"),
    (71, "Phase 5", "Add processing history and error reporting", "feat: track document processing history and errors"),
    # Phase 6 – AI Integration and RAG Engine (072-087)
    (72, "Phase 6", "Implement configurable AI provider architecture", "feat: add configurable AI provider abstraction"),
    (73, "Phase 6", "Add LLM provider integration", "feat: integrate configurable language model providers"),
    (74, "Phase 6", "Implement embedding generation service", "feat: add document embedding generation"),
    (75, "Phase 6", "Integrate vector database infrastructure", "feat: integrate vector database for document retrieval"),
    (76, "Phase 6", "Implement document vector indexing", "feat: index document chunks in vector storage"),
    (77, "Phase 6", "Add semantic similarity retrieval", "feat: implement semantic document retrieval"),
    (78, "Phase 6", "Implement RAG context construction", "feat: build retrieval augmented generation context"),
    (79, "Phase 6", "Add document-grounded question answering", "feat: implement document question answering"),
    (80, "Phase 6", "Implement multi-document question answering", "feat: support cross-document question answering"),
    (81, "Phase 6", "Add page-level citation generation", "feat: generate page-level document citations"),
    (82, "Phase 6", "Implement citation validation", "feat: validate AI response source references"),
    (83, "Phase 6", "Add insufficient-evidence response handling", "feat: handle questions without supporting evidence"),
    (84, "Phase 6", "Implement AI conversation persistence", "feat: persist AI conversation history"),
    (85, "Phase 6", "Add conversational follow-up question support", "feat: support contextual follow-up questions"),
    (86, "Phase 6", "Implement streaming AI responses", "feat: stream AI responses to chat interface"),
    (87, "Phase 6", "Build AI chat workspace interface", "feat: build document intelligence chat workspace"),
    # Phase 7 – Summarization, Extraction and Intelligent Search (088-099)
    (88, "Phase 7", "Implement AI document summarization service", "feat: implement AI document summarization"),
    (89, "Phase 7", "Add executive and detailed summary modes", "feat: add configurable summary generation modes"),
    (90, "Phase 7", "Implement hierarchical long-document summarization", "feat: support hierarchical document summarization"),
    (91, "Phase 7", "Add key-point and action-item extraction", "feat: extract key points and action items"),
    (92, "Phase 7", "Build document summary workspace", "feat: build document summarization interface"),
    (93, "Phase 7", "Implement table extraction service", "feat: extract structured tables from documents"),
    (94, "Phase 7", "Add extracted table preview and editing", "feat: add extracted table preview and editing"),
    (95, "Phase 7", "Implement CSV and XLSX extraction exports", "feat: export extracted tables to CSV and XLSX"),
    (96, "Phase 7", "Add structured entity and field extraction", "feat: extract structured entities and important fields"),
    (97, "Phase 7", "Implement full-text document search", "feat: add full-text document search"),
    (98, "Phase 7", "Add semantic search functionality", "feat: implement semantic document search"),
    (99, "Phase 7", "Build unified search results interface", "feat: build intelligent document search interface"),
    # Phase 8 – Collaboration, Analytics, Security and Production Readiness (100-110)
    (100, "Phase 8", "Implement document sharing and access management", "feat: implement document sharing and access controls"),
    (101, "Phase 8", "Add document comments and annotations", "feat: add document collaboration and annotations"),
    (102, "Phase 8", "Implement in-app notification system", "feat: implement in-app notifications"),
    (103, "Phase 8", "Add email notification integration", "feat: integrate email notification delivery"),
    (104, "Phase 8", "Build document intelligence analytics dashboard", "feat: build document analytics dashboard"),
    (105, "Phase 8", "Implement administrative audit logging", "feat: add comprehensive administrative audit logging"),
    (106, "Phase 8", "Add AI usage and storage monitoring", "feat: monitor AI usage and document storage"),
    (107, "Phase 8", "Implement application security hardening", "security: strengthen application security controls"),
    (108, "Phase 8", "Add comprehensive backend and frontend test coverage", "test: expand automated application test coverage"),
    (109, "Phase 8", "Add production deployment and health-check configuration", "build: add production deployment and health checks"),
    (110, "Phase 8", "Finalize application documentation and release readiness", "docs: finalize DocuBrain deployment and release documentation"),
]

PR_SPECS: list[PRSpec] = [
    PRSpec(number=num, phase=phase, title=title, commit_message=msg, developer=1 if num % 2 == 1 else 2)
    for num, phase, title, msg in RAW_PRS
]


def _run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if check and res.returncode != 0:
        err_msg = re.sub(r"(gh[pousr]_[A-Za-z0-9_]+|basic\s+[A-Za-z0-9+/=]+)", "***REDACTED***", res.stderr.strip())
        raise RuntimeError(f"Command failed ({res.returncode}): {err_msg or res.stdout.strip()}")
    return res


def _git_auth_header(token: str) -> str:
    b64 = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    return f"AUTHORIZATION: basic {b64}"


def _detect_github_repo(explicit_repo: str | None) -> tuple[str, str]:
    if explicit_repo and "/" in explicit_repo:
        owner, repo = explicit_repo.split("/", 1)
        return owner.strip(), repo.strip()
    env_repo = os.getenv("GITHUB_REPOSITORY", "").strip()
    if "/" in env_repo:
        owner, repo = env_repo.split("/", 1)
        return owner.strip(), repo.strip()
    res = _run(["git", "remote", "get-url", "origin"], check=False)
    url = res.stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/.]+)(?:\.git)?$", url)
    if not m:
        raise RuntimeError(
            "Could not detect GitHub repository from 'origin' remote. "
            "Set GITHUB_REPOSITORY=owner/repo or pass --repo owner/repo."
        )
    return m.group(1), m.group(2)


def _github_api(method: str, path: str, token: str, payload: dict | None = None) -> tuple[int, dict]:
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "DocuBrain-PR-Automation",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, json.loads(body)
        except Exception:
            return err.code, {"message": body}


def _execute_pr(
    spec: PRSpec,
    git_name: str,
    git_email: str,
    token: str,
    owner: str,
    repo: str,
    base_branch: str,
    push: bool,
    merge: bool,
    allow_empty: bool,
    no_wait: bool,
) -> None:
    print(f"[PR {spec.number:03d}] {spec.title} (branch: {spec.branch_name})")
    _run(["git", "checkout", base_branch])
    _run(["git", "checkout", "-B", spec.branch_name])

    commit_cmd = [
        "git",
        "-c",
        f"user.name={git_name}",
        "-c",
        f"user.email={git_email}",
        "commit",
        "-m",
        spec.commit_message,
        "--author",
        f"{git_name} <{git_email}>",
    ]
    if allow_empty:
        commit_cmd.append("--allow-empty")
    _run(commit_cmd)

    if push:
        if token:
            _run(
                [
                    "git",
                    "-c",
                    f"http.https://github.com/.extraheader={_git_auth_header(token)}",
                    "push",
                    "-u",
                    "origin",
                    spec.branch_name,
                    "--force",
                ]
            )
        else:
            _run(["git", "push", "-u", "origin", spec.branch_name, "--force"])

    if push and token:
        pr_title = f"[PR {spec.number:03d}] {spec.title}"
        pr_body = (
            f"### {spec.phase} — PR {spec.number:03d}\n\n"
            f"- **Commit**: `{spec.commit_message}`\n"
            f"- **Author**: {git_name} (`{git_email}`)\n"
        )
        code, data = _github_api(
            "POST",
            f"/repos/{owner}/{repo}/pulls",
            token,
            {"title": pr_title, "head": spec.branch_name, "base": base_branch, "body": pr_body},
        )
        if code in (200, 201):
            pr_number = data["number"]
            print(f"  -> Created PR #{pr_number}: {data.get('html_url')}")
        elif code == 422:
            # PR may already exist for this head branch
            _, existing = _github_api(
                "GET", f"/repos/{owner}/{repo}/pulls?head={owner}:{spec.branch_name}&state=open", token
            )
            if isinstance(existing, list) and existing:
                pr_number = existing[0]["number"]
                print(f"  -> Reusing existing PR #{pr_number}")
            else:
                raise RuntimeError(f"Failed to create PR {spec.number:03d}: {data}")
        else:
            raise RuntimeError(f"GitHub PR creation failed ({code}): {data}")

        if merge:
            if not no_wait:
                time.sleep(3)
            m_code, m_data = _github_api(
                "PUT",
                f"/repos/{owner}/{repo}/pulls/{pr_number}/merge",
                token,
                {"merge_method": "squash", "commit_title": f"{spec.commit_message} (#{pr_number})"},
            )
            if m_code in (200, 201):
                print(f"  -> Merged PR #{pr_number}")
                _run(["git", "checkout", base_branch])
                _run(
                    [
                        "git",
                        "-c",
                        f"http.https://github.com/.extraheader={_git_auth_header(token)}",
                        "pull",
                        "origin",
                        base_branch,
                    ],
                    check=False,
                )
            else:
                print(f"  -> Merge warning ({m_code}): {m_data.get('message')}")

    _run(["git", "checkout", base_branch])


def run_cli(developer_id: int) -> int:
    parser = argparse.ArgumentParser(
        description=f"DocuBrain Developer {developer_id} PR Automation CLI"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help=f"List all PRs assigned to Developer {developer_id}")

    for cmd_name in ("run-all", "run-pr"):
        p = sub.add_parser(cmd_name, help=f"Execute PR(s) for Developer {developer_id}")
        if cmd_name == "run-pr":
            p.add_argument("number", type=int, help="PR number (1-110)")
        p.add_argument("--push", action="store_true", help="Push branch and open GitHub PR")
        p.add_argument("--merge", action="store_true", help="Merge opened GitHub PR")
        p.add_argument("--allow-empty", action="store_true", help="Allow empty commits if tree is clean")
        p.add_argument("--no-wait", action="store_true", help="Merge immediately without waiting")
        p.add_argument("--repo", default=None, help="GitHub repo (owner/name); defaults to origin remote")
        p.add_argument("--base", default="main", help="Base branch (default: main)")

    args = parser.parse_args()
    assigned = [s for s in PR_SPECS if s.developer == developer_id]

    if args.command == "list":
        for s in assigned:
            print(f"{s.number:03d} | {s.phase} | {s.title} | {s.commit_message}")
        print(f"Total assigned to Developer {developer_id}: {len(assigned)} PRs")
        return 0

    name_var = f"DEV{developer_id}_GIT_NAME"
    email_var = f"DEV{developer_id}_GIT_EMAIL"
    token_var = f"DEVELOPER_{developer_id}_GITHUB_TOKEN"

    git_name = os.getenv(name_var, "").strip()
    git_email = os.getenv(email_var, "").strip()
    token = os.getenv(token_var, "").strip()

    if not git_name or not git_email:
        print(f"Error: {name_var} and {email_var} environment variables must be set.", file=sys.stderr)
        return 1
    if args.push and not token:
        print(f"Error: {token_var} environment variable must be set when using --push.", file=sys.stderr)
        return 1

    owner, repo = _detect_github_repo(args.repo) if args.push else ("", "")

    targets = assigned if args.command == "run-all" else [s for s in PR_SPECS if s.number == args.number]
    if not targets:
        print(f"Error: PR {getattr(args, 'number', '')} not found.", file=sys.stderr)
        return 1

    for spec in targets:
        _execute_pr(
            spec=spec,
            git_name=git_name,
            git_email=git_email,
            token=token,
            owner=owner,
            repo=repo,
            base_branch=args.base,
            push=args.push,
            merge=args.merge,
            allow_empty=args.allow_empty,
            no_wait=args.no_wait,
        )
    return 0
