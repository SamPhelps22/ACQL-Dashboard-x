"""One run at a time: an OS lock on a file.

Held for as long as the process has the file open, and let go by the system
itself if the process is killed or the PC sleeps and wakes - so a lock never
outlives its run, and a run that is still going after a night asleep still
holds it. Nothing is written to the file.

    with RunLock(path) as mine:
        if not mine:
            return            # another run has it
        ...
"""

from __future__ import annotations

import os
from pathlib import Path


class RunLock:
    def __init__(self, path: str | Path) -> None:
        self.path, self.handle = Path(path), None

    def __enter__(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, "a+")
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            self.handle = None
            return False
        return True

    def __exit__(self, *_exc) -> None:
        if self.handle is not None:
            self.handle.close()
            self.handle = None
