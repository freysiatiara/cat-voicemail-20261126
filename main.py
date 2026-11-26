"""Funniest Cat Voicemail Greeting — make.fun entry.

Writes one voicemail greeting, as recorded by a cat, to /output/entry.txt
(or the path the environment asks for). The greeting is a single line of
at most 120 characters, UTF-8, with no trailing newline.
"""

import os
import stat
import sys

ENTRY = "You've reached Shadow. I'm in a box, I'm not coming out, and yes, I knocked your plant over on purpose."

MAX_CHARS = 120


def candidate_paths():
    """Output locations in priority order: ENTRY_OUTPUT wins, then
    OUTPUT_DIR / MAKEFUN_OUTPUT_DIR + /entry.txt, then /output/entry.txt.
    Duplicates are dropped so one location is never tried twice."""
    seen = set()
    paths = []
    explicit = os.environ.get("ENTRY_OUTPUT")
    if explicit:
        paths.append(explicit)
        seen.add(os.path.abspath(explicit))
    for var in ("OUTPUT_DIR", "MAKEFUN_OUTPUT_DIR"):
        base = os.environ.get(var)
        if base:
            candidate = os.path.join(base, "entry.txt")
            if os.path.abspath(candidate) not in seen:
                paths.append(candidate)
                seen.add(os.path.abspath(candidate))
    default = "/output/entry.txt"
    if os.path.abspath(default) not in seen:
        paths.append(default)
    return paths


def check_line(line):
    """Gate checks: 1-120 chars, not blank, one line, no control chars."""
    if not line:
        raise ValueError("entry is empty")
    if line.strip() != line or not line.strip():
        raise ValueError("entry is blank or has surrounding whitespace")
    if len(line) > MAX_CHARS:
        raise ValueError("entry is %d chars, over the 120-char gate" % len(line))
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    for ch in line:
        if ord(ch) < 0x20 and ch not in ("\t",):
            raise ValueError("entry contains a control character U+%04X" % ord(ch))
    return line


def write_entry(path, line):
    """Write the entry, then read it back and verify bytes and text."""
    data = line.encode("utf-8")
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, 0o644)
    with open(path, "rb") as handle:
        back = handle.read()
    if back != data:
        raise ValueError("read-back bytes differ from the entry")
    if back.decode("utf-8") != line:
        raise ValueError("read-back text differs from the entry")
    mode = stat.S_IMODE(os.stat(path).st_mode)
    if mode != 0o644:
        raise ValueError("entry file mode is %o, expected 0644" % mode)
    return len(line), len(data)


def main():
    line = check_line(ENTRY)
    errors = []
    for path in candidate_paths():
        try:
            chars, nbytes = write_entry(path, line)
        except (OSError, ValueError) as exc:
            errors.append("%s: %s" % (path, exc))
            continue
        print("wrote %d chars (%d bytes) to %s" % (chars, nbytes, path))
        return 0
    for error in errors:
        print("error: %s" % error, file=sys.stderr)
    print("error: could not write a verified entry anywhere", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
