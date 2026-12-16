"""Forced SSH command for the dedicated rootless Podman account. Never installed on the web host."""
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys

PODMAN = "/usr/bin/podman"
CONFIG = Path.home() / ".config" / "sysuos"


def serve():
    if os.geteuid() == 0 or os.getenv("SSH_ORIGINAL_COMMAND") != "sysuos-run":
        return 1
    image = (CONFIG / "runner-image").read_text().strip()
    if not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", image):
        return 1
    # This bound also applies if several course processes share one worker.
    for i in range(2):
        slot = (CONFIG / f"slot-{i}").open("a")
        try:
            fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            slot.close()
    else:
        return 1
    info = json.loads(subprocess.check_output([PODMAN, "info", "--format=json"], timeout=5))["host"]
    if (not info["security"]["rootless"] or not info["security"]["seccompEnabled"]
            or info["cgroupVersion"] != "v2"
            or not {"cpu", "memory", "pids"} <= set(info["cgroupControllers"])):
        return 1
    data = sys.stdin.buffer.read(420001)
    if not data or len(data) > 420000:
        return 1
    command = [
        PODMAN, "run", "--rm", "--pull=never", "--interactive", "--network=none",
        "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=10001:10001",
        "--read-only", "--read-only-tmpfs=false", "--ipc=none", "--pid=private", "--cgroupns=private",
        "--tmpfs=/work:rw,noexec,nosuid,nodev,size=24m,mode=0700,uid=10001,gid=10001",
        "--pids-limit=32", "--memory=256m", "--memory-swap=256m", "--cpus=1",
        "--ulimit=nofile=64:64", "--ulimit=core=0:0", "--timeout=18",
        "--log-driver=none", "--http-proxy=false", image,
    ]
    # Podman's independent timeout also bounds orphaned jobs on transport failure.
    return subprocess.run(command, input=data, timeout=26).returncode


if __name__ == "__main__":
    try:
        sys.exit(serve())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        sys.exit(1)
