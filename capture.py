#!/usr/bin/env python3
"""
SecondSelf Phase 1: The Archivist — Capture Pipeline

Captures text notes, URLs, and files into the immutable raw/ storage.
Each capture gets a unique ID and timestamped metadata.
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import uuid
import shutil
import requests

from config import RAW_DIR, PARA_CATEGORIES


def _generate_id() -> str:
    """Generate a unique capture ID: {YYYYMMDD_HHMMSS}_{6-char-uuid}"""
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    short_uuid = uuid.uuid4().hex[:6]
    return f"{timestamp}_{short_uuid}"


def _compute_hash(content: bytes) -> str:
    """Compute SHA-256 hash of content."""
    return "sha256:" + hashlib.sha256(content).hexdigest()


def _save_capture(
    capture_id: str,
    capture_type: str,
    content: bytes,
    original_filename: str = None,
) -> Path:
    """
    Save a capture to raw/{capture_id}/ with metadata.
    
    Creates:
    - raw/{capture_id}/meta.json
    - raw/{capture_id}/content.txt
    - raw/{capture_id}/original.{ext} (for files only)
    
    Returns path to capture folder.
    """
    capture_dir = RAW_DIR / capture_id
    capture_dir.mkdir(parents=True, exist_ok=True)
    
    # Compute content hash
    content_hash = _compute_hash(content)
    
    # Create metadata
    now = datetime.now(timezone.utc)
    meta = {
        "id": capture_id,
        "timestamp": now.isoformat(),
        "type": capture_type,
        "source": "cli",
        "content_hash": content_hash,
        "original_filename": original_filename,
    }
    
    # Write meta.json
    meta_path = capture_dir / "meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    
    # Write content.txt (always as UTF-8 text)
    content_path = capture_dir / "content.txt"
    if isinstance(content, bytes):
        try:
            text = content.decode("utf-8", errors="replace")
        except Exception:
            text = content.hex()
    else:
        text = content
    
    with open(content_path, "w", encoding="utf-8") as f:
        f.write(text)
    
    # For file captures, also copy the original file
    if capture_type == "file" and original_filename:
        ext = Path(original_filename).suffix
        original_copy = capture_dir / f"original{ext}"
        shutil.copy2(original_filename, original_copy)
    
    return capture_dir


def capture_note(text: str) -> str:
    """
    Capture a text note.
    
    Args:
        text: The note content
    
    Returns:
        The capture ID
    
    Raises:
        ValueError: If text is empty
    """
    if not text or not text.strip():
        raise ValueError("Note text cannot be empty")
    
    capture_id = _generate_id()
    content = text.strip().encode("utf-8")
    _save_capture(capture_id, "note", content)
    return capture_id


def capture_link(url: str) -> str:
    """
    Capture a URL link with optional title fetch.
    
    Args:
        url: The URL to capture
    
    Returns:
        The capture ID
    
    Raises:
        ValueError: If URL is empty or malformed
    """
    if not url or not url.strip():
        raise ValueError("URL cannot be empty")
    
    url = url.strip()
    
    # Basic URL validation
    if not url.startswith(("http://", "https://", "ftp://", "file://")):
        url = "https://" + url
    
    capture_id = _generate_id()
    
    # Try to fetch title from URL
    title = None
    try:
        response = requests.head(url, timeout=5, allow_redirects=True)
        if response.status_code == 200:
            # Try to get more info from GET request
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                # Simple title extraction from HTML
                if "<title>" in resp.text:
                    start = resp.text.find("<title>") + 7
                    end = resp.text.find("</title>")
                    if end > start:
                        title = resp.text[start:end].strip()
    except Exception:
        pass
    
    # Store URL + optional title
    content_text = url
    if title:
        content_text = f"{url}\n\nTitle: {title}"
    
    content = content_text.encode("utf-8")
    _save_capture(capture_id, "link", content)
    return capture_id


def capture_file(file_path: str) -> str:
    """
    Capture a file (PDF, image, document, etc.).
    
    Args:
        file_path: Path to the file to capture
    
    Returns:
        The capture ID
    
    Raises:
        FileNotFoundError: If file does not exist
        ValueError: If file is empty
    """
    path = Path(file_path).resolve()
    
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    if not path.is_file():
        raise ValueError(f"Not a file: {file_path}")
    
    # Check file size
    file_size = path.stat().st_size
    if file_size == 0:
        raise ValueError(f"File is empty: {file_path}")
    
    capture_id = _generate_id()
    
    # Read file content
    with open(path, "rb") as f:
        content = f.read()
    
    _save_capture(capture_id, "file", content, original_filename=str(path))
    return capture_id


def main():
    """CLI entry point using argparse."""
    parser = argparse.ArgumentParser(
        description="SecondSelf Capture: Save notes, links, and files to your brain.",
        prog="python capture.py",
    )
    
    # Positional argument for note text (default mode)
    parser.add_argument(
        "text",
        nargs="?",
        default=None,
        help="Text note to capture (default mode)",
    )
    
    # Optional arguments for link and file
    parser.add_argument(
        "--link",
        type=str,
        default=None,
        help="Capture a URL link",
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="Capture a file (PDF, image, document, etc.)",
    )
    
    args = parser.parse_args()
    
    # Determine which capture mode to use
    try:
        if args.file:
            capture_id = capture_file(args.file)
            print(f"[OK] File captured: {capture_id}")
        elif args.link:
            capture_id = capture_link(args.link)
            print(f"[OK] Link captured: {capture_id}")
        elif args.text:
            capture_id = capture_note(args.text)
            print(f"[OK] Note captured: {capture_id}")
        else:
            parser.print_help()
            sys.exit(1)
        
        # Return 0 for success
        sys.exit(0)
    
    except (ValueError, FileNotFoundError) as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
