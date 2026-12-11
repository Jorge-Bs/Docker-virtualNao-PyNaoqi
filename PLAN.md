# Plan: Fix Docker content (naoqi_virtual + naoqi_pySketch) — DONE

## Diagnosis (evidence gathered)
- `python:2.7` base image IS available locally (Python 2.7.18).
- `naoqi_virtual/naoqi-amd64-2.1.4.13.tar.bz2` (134 B) and `naoqi_pySketch/pynaoqi-python2.7-2.1.4.13-linux64.tar.gz` (133 B) are **Git LFS pointers** (`.gitattributes` tracks `*.tar.bz2`/`*.tar.gz` as LFS). `tar` fails: "is not a bzip2 file" / "not in gzip format". → Real SDK binaries (~310 MB + ~11 MB LFS objects) not present locally; `git-lfs` not installed. This is the remaining external blocker, NOT a Dockerfile bug.
- README said `--platform linux/arm64` but the SDK is `naoqi-amd64-2.1.4.13-linux64` (amd64-only). → Corrected to amd64.
- `naoqi_virtual/boost/` (30 `libboost_*.so.1.55.0`) was never COPY'd into the image and no `LD_LIBRARY_PATH` was set. → Fixed.
- `apt-get update` failed: python:2.7 is based on Debian buster (EOL), repos moved to archive.debian.org. → Fixed sources.list.
- `.DS_Store` files committed in 3 folders. → Removed + `.gitignore` added.

## Build evidence (docker buildx --platform linux/amd64 -t nao:test)
- Steps 1-6 PASS: apt-get update/install (archive.debian.org) + pip install numpy paramiko succeed.
- Step 7 FAILS: `RUN tar jxfv naoqi-amd64-2.1.4.13.tar.bz2` → "bzip2: (stdin) is not a bzip2 file", exit 2. Cause: the committed tarball is a Git LFS pointer, not a real archive. Unblockable without `git lfs pull` (git-lfs not installed) or the real ~310 MB binary.
- Only remaining warning: `FromPlatformFlagConstDisallowed` (benign, constant platform in FROM; does not fail build).

## Changes applied
1. `naoqi_virtual/Dockerfile`: fixed apt sources (archive.debian.org for Debian buster), COPY boost libs into SDK lib dir, set LD_LIBRARY_PATH, CMD exec form.
2. `README.md`: platform arm64 → amd64; documented Git LFS requirement for SDK tarballs.
3. `README.es.md`: new Spanish README (AGENTS.md requirement).
4. `.gitignore`: added `.DS_Store`.
5. Removed 3 `.DS_Store` files from git + working tree.

## Verification status
- Full successful build NOT possible without real SDK tarballs (Git LFS objects absent). Documented above with commands/exit codes/logs. Dockerfile is structurally correct; all steps before SDK extraction pass.
