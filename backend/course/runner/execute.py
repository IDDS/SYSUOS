"""Entrypoint inside the disposable build image. No shell or student build commands."""
import codecs
import json
import os
import selectors
import subprocess
import sys
import time
from pathlib import Path

from kernel_project import validate


def isolated():
    # Refuse to start the toolchain if the runtime silently ignored limits.
    if os.geteuid() != 10001 or os.getcwd() != "/work":
        return False
    cgroup = Path("/sys/fs/cgroup")
    cpu, period = (cgroup / "cpu.max").read_text().split()
    return (os.statvfs("/").f_flag & os.ST_RDONLY
            and int(cpu) <= int(period)
            and int((cgroup / "memory.max").read_text()) <= 256 * 1024**2
            and int((cgroup / "pids.max").read_text()) <= 32
            and os.statvfs("/work").f_flag & os.ST_NOEXEC
            and set(os.listdir("/sys/class/net")) <= {"lo"})


def emit(kind, data):
    print(json.dumps({kind: data}, ensure_ascii=False), flush=True)


def run(command, seconds, channel):
    deadline = time.monotonic() + seconds
    remaining = 12288
    decoder = codecs.getincrementaldecoder("utf8")("replace")
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT) as child, selectors.DefaultSelector() as events:
        events.register(child.stdout, selectors.EVENT_READ)
        try:
            while True:
                if not events.select(max(0, deadline - time.monotonic())):
                    raise TimeoutError
                data = os.read(child.stdout.fileno(), 1024)
                if len(data) > remaining:
                    raise OverflowError
                remaining -= len(data)
                text = decoder.decode(data, final=not data)
                if text:
                    emit(channel, text)
                if not data:
                    return child.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            if child.poll() is None:
                child.kill()


def main():
    files = json.loads(sys.stdin.buffer.read(420000))
    validate(files)
    for name, source in files.items():
        with Path(name).open("x", encoding="utf8") as out:
            out.write(source)
    emit("stage", "compiling")
    result = run(["riscv64-unknown-elf-gcc", "-march=rv64imac_zicsr", "-mabi=lp64",
                  "-mcmodel=medany", "-ffreestanding", "-fno-builtin", "-nostdlib",
                  "-fno-stack-protector", "-mno-relax", "-O1", "-Wall", "-T", "link.ld",
                  *sorted(n for n in files if n.endswith((".c", ".S"))), "-o", "kernel.elf"], 8, "build")
    if result:
        return "build_error"
    emit("stage", "booting")
    result = run(["qemu-system-riscv64", "-machine", "virt", "-accel", "tcg,thread=single,tb-size=8",
                  "-m", "32M", "-smp", "1", "-bios", "none", "-nodefaults", "-no-reboot",
                  "-display", "none", "-serial", "stdio", "-monitor", "none", "-nic", "none",
                  "-kernel", "kernel.elf"], 6, "serial")
    return "exited" if result == 0 else "boot_error"


if __name__ == "__main__":
    try:
        status = main() if isolated() else "runner_error"
    except (TimeoutError, subprocess.TimeoutExpired):
        status = "timeout"
    except OverflowError:
        status = "output_limit"
    except (OSError, ValueError):
        status = "runner_error"
    emit("done", status)
