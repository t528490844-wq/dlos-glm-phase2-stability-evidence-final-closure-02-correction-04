#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correction-03 unified portable path resolution for all verification scripts.

Resolution rules (documented in --help of every script importing this module):
  * Default --root = parent directory of 02-scripts/ (resolved from __file__).
  * Relative --root resolves against the current working directory.
  * Relative --publish-dir / --archive / --output-dir resolve against --root.
  * Default --publish-dir = <root>/01-publish
  * Default --output-dir  = <root>/03-logs
  * Default --archive     = <root>/FINAL-ARCHIVE.zip, else <root>/<root-name>.zip,
                            else the single *.zip under <root>/00-input-frozen.
  * No hardcoded user name, Desktop path, drive letter or fixed source directory.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_PROJECT_ROOT = SCRIPT_DIR.parent


class PathError(Exception):
    """Readable path validation error."""


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--root", default=None,
        help="Project root (default: parent of 02-scripts). Relative --root resolves against current working directory."
    )
    parser.add_argument(
        "--publish-dir", default=None,
        help="Authoritative publish directory (default: <root>/01-publish). Relative paths resolve against --root."
    )
    parser.add_argument(
        "--archive", default=None,
        help="ZIP archive to verify (default: <root>/FINAL-ARCHIVE.zip or single ZIP in <root>/00-input-frozen). Relative paths resolve against --root."
    )
    parser.add_argument(
        "--output-dir", default=None,
        help="Directory for verification logs (default: <root>/03-logs). Relative paths resolve against --root."
    )


def _resolve(value, base: Path) -> Path:
    p = Path(value).expanduser()
    if not p.is_absolute():
        p = base / p
    return p.resolve(strict=False)


def _check_symlink_escape(path: Path, base: Path) -> None:
    """Detect symlink components that redirect outside their declared parent."""
    cur = path
    parts = []
    while True:
        parts.append(cur)
        if cur == cur.parent:
            break
        cur = cur.parent
    for part in reversed(parts):
        if part.is_symlink():
            target = part.resolve(strict=False)
            if base not in target.parents and target != base:
                raise PathError("symlink escapes expected boundary: %s -> %s" % (part, target))


def _is_inside(child: Path, parent: Path) -> bool:
    return child == parent or parent in child.parents


def discover_archive(root: Path) -> Path | None:
    candidates = [root / "FINAL-ARCHIVE.zip", root / (root.name + ".zip")]
    frozen = root / "00-input-frozen"
    if frozen.is_dir():
        candidates.extend(sorted(frozen.glob("*.zip")))
    found = []
    for c in candidates:
        if c.is_file() and c not in found:
            found.append(c)
    if len(found) == 1:
        return found[0].resolve()
    if len(found) > 1:
        raise PathError("multiple ZIP candidates under %s; specify --archive explicitly: %s"
                        % (root, ", ".join(str(p) for p in found)))
    return None


def resolve_context(args,
                    require_publish: bool = True,
                    require_archive: bool = True,
                    require_output: bool = True,
                    check_overlap: bool = True) -> dict:
    cwd = Path.cwd().resolve()
    root = _resolve(args.root, cwd) if getattr(args, "root", None) else DEFAULT_PROJECT_ROOT
    if not root.is_dir():
        raise PathError("project root does not exist or is not a directory: %s" % root)
    _check_symlink_escape(root, root.parent if root.parent.exists() else root)

    publish = _resolve(args.publish_dir, root) if getattr(args, "publish_dir", None) else (root / "01-publish").resolve()
    output = _resolve(args.output_dir, root) if getattr(args, "output_dir", None) else (root / "03-logs").resolve()
    archive = _resolve(args.archive, root) if getattr(args, "archive", None) else discover_archive(root)

    if require_publish and not publish.is_dir():
        raise PathError("publish directory does not exist: %s" % publish)
    if require_archive and (archive is None or not archive.is_file()):
        raise PathError("archive ZIP does not exist: %s (use --archive to specify)" % (archive or "not found"))
    if require_output:
        try:
            output.mkdir(parents=True, exist_ok=True)
            probe = output / ".portable-write-probe"
            probe.write_text("ok", encoding="ascii")
            probe.unlink()
        except Exception as e:
            raise PathError("output directory is not writable: %s (%s)" % (output, e))
    _check_symlink_escape(publish, root)
    _check_symlink_escape(output, root)
    if archive is not None:
        _check_symlink_escape(archive, root if _is_inside(archive, root) else archive.parent)

    frozen = (root / "00-input-frozen").resolve()
    if check_overlap:
        if require_output and (_is_inside(output, publish) or _is_inside(publish, output)):
            raise PathError("input publish directory and output directory overlap: %s vs %s" % (publish, output))
        if require_output and _is_inside(output, frozen):
            raise PathError("output directory must not be inside frozen input: %s" % output)
        if require_publish and _is_inside(publish, frozen):
            raise PathError("publish directory must not be inside frozen input: %s" % publish)
        if archive is not None and require_publish and _is_inside(archive, publish):
            raise PathError("archive must not be inside publish directory: %s" % archive)
        if archive is not None and require_output and _is_inside(archive, output):
            raise PathError("archive must not be inside output directory: %s" % archive)
    return {"root": root, "publish": publish, "archive": archive, "output": output, "cwd": cwd}


def fail(message: str, code: int = 2) -> None:
    print("ERROR (portable_paths): " + message, file=sys.stderr)
    raise SystemExit(code)
