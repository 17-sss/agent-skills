#!/usr/bin/env python3
"""Supply only the inspected sequence and the explicit squash messages to Git."""

from pathlib import Path
import sys


def main():
    mode, filename = sys.argv[1:]
    folder = Path(__file__).parent
    destination = Path(filename)
    if mode == "sequence" and destination.name == "git-rebase-todo":
        expected = (folder / "original").read_text().splitlines()
        picks = [line.split()[1] for line in destination.read_bytes().splitlines()
                 if line.startswith(b"pick ")]
        if len(picks) != len(expected) or any(
            not oid.startswith(abbrev.decode("ascii")) for oid, abbrev in zip(expected, picks)
        ):
            sys.exit("Git's commit sequence differs from the inspected range.")
        source = folder / "sequence"
    elif mode == "message" and destination.name == "COMMIT_EDITMSG":
        messages = sorted(folder.glob("message-*"))
        if not messages:
            sys.exit("Unexpected commit message editor request.")
        source = messages[0]
    else:
        sys.exit("Unexpected Git editor request.")
    destination.write_bytes(source.read_bytes())
    source.unlink()


if __name__ == "__main__":
    main()
