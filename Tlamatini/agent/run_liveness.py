# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Signs of life of a running chat agent.

WHY THIS EXISTS (Angela, 2026-12-27)
------------------------------------
``chat_agent_run_wait`` used to give up after two minutes, while an agent that
uses a local model can need eight.  Waiting until the agent finishes fixes that,
but an agent can also HANG, and then the chat would wait on a dead process.
Her decision: three minutes without any sign of life and the wait ends, and the
three minutes are a setting (``chat_agent_run_wait_hang_seconds``).

WHAT COUNTS AS A SIGN OF LIFE
-----------------------------
* its log file grew or changed;
* its process, or a child of it, used the processor, moved data, started or ended;
* for the agents that run the user's own script (Executer, Pythonxer): the script did
  anything at all, even print one short line. A program that only waits does nothing;
* a program on THIS computer that it is talking to is working.  An agent that
  waits for a slow local model is completely silent itself: the work happens in
  Ollama, on the other end of its connection.

The processor and data limits are the ones ``command_watchdog`` uses for shells.
A process that cannot be measured counts as alive: silence must be seen, never
assumed.  Nothing here kills anything; it only answers "how long has it been
silent?".  Nothing raises into the caller.
"""

from __future__ import annotations

import os
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Dict, Optional, Tuple

try:
    import psutil
except Exception:  # pragma: no cover - psutil is a hard requirement of the app
    psutil = None

#: Below BOTH of these in one window, the process tree did nothing.
WINDOW_SECONDS = 15.0
CPU_SECONDS_PER_WINDOW = 0.10
IO_BYTES_PER_WINDOW = 65536

_MAX_WATCHES = 64
#: A longer pause between two looks was spent on something else, not on waiting.
_LONGEST_LOOK_GAP_SECONDS = 60.0

#: {pid: (cpu seconds, bytes moved)}
Usage = Dict[int, Tuple[float, float]]


class Sample:
    """What the agent's tree, and the local programs it talks to, have used so far."""

    __slots__ = ("tree", "helpers", "talks_to_us", "operations")

    def __init__(self, tree: Usage, helpers: Optional[Usage] = None, talks_to_us: bool = False,
                 operations: Optional[Dict[int, int]] = None):
        self.tree = tree
        self.helpers = helpers or {}
        self.talks_to_us = talks_to_us
        #: {pid: reads, writes and other operations} of the programs the agent runs.
        self.operations = operations or {}


def _usage(process: Any) -> Optional[Tuple[float, float]]:
    cpu = moved = 0.0
    measured = False
    try:
        times = process.cpu_times()
        cpu = float(times.user) + float(times.system)
        measured = True
    except Exception:
        pass
    try:
        io = process.io_counters()
        moved = (float(getattr(io, "read_bytes", 0)) + float(getattr(io, "write_bytes", 0))
                 + float(getattr(io, "other_bytes", 0)))
        measured = True
    except Exception:
        pass
    return (cpu, moved) if measured else None


def _tree_usage(pid: int) -> Usage:
    root = psutil.Process(pid)
    processes = [root]
    try:
        processes.extend(root.children(recursive=True))
    except Exception:
        pass
    found: Usage = {}
    for process in processes:
        usage = _usage(process)
        if usage is not None:
            found[process.pid] = usage
    return found


def _script_operations(pid: int) -> Dict[int, int]:
    """Operations of the programs below the agent. Printing one line is one operation;
    a program that sleeps or waits for the keyboard makes none."""
    found: Dict[int, int] = {}
    for child in psutil.Process(pid).children(recursive=True):
        try:
            io = child.io_counters()
            found[child.pid] = (int(getattr(io, "read_count", 0)) + int(getattr(io, "write_count", 0))
                                + int(getattr(io, "other_count", 0)))
        except Exception:
            continue
    return found


def _is_this_computer(local: Any, remote: Any) -> bool:
    ip = str(getattr(remote, "ip", "") or "")
    return ip.startswith("127.") or ip in {"::1", "::ffff:127.0.0.1"} or (
        bool(ip) and ip == str(getattr(local, "ip", "") or ""))


def _local_helpers(tree: Usage) -> Tuple[Usage, bool]:
    """Usage of the local servers the agent is connected to, and whether one is Tlamatini."""
    connections = psutil.net_connections(kind="tcp")
    ports = {
        connection.raddr.port for connection in connections
        if connection.pid in tree and connection.raddr
        and connection.status == psutil.CONN_ESTABLISHED
        and _is_this_computer(connection.laddr, connection.raddr)
    }
    if not ports:
        return {}, False
    owners = {
        connection.pid for connection in connections
        if connection.pid and connection.status == psutil.CONN_LISTEN
        and connection.laddr and connection.laddr.port in ports
    } - set(tree)
    helpers: Usage = {}
    for owner in owners:
        if owner == os.getpid():
            continue
        try:
            helpers.update(_tree_usage(owner))
        except Exception:
            continue
    return helpers, os.getpid() in owners


def take_sample(pid: Optional[int]) -> Optional[Sample]:
    """Measure the agent now.  ``None`` means it cannot be measured."""
    if psutil is None or not pid:
        return None
    try:
        tree = _tree_usage(int(pid))
    except Exception:
        return None
    if not tree:
        return None
    try:
        helpers, talks_to_us = _local_helpers(tree)
    except Exception:
        helpers, talks_to_us = {}, False
    try:
        operations = _script_operations(int(pid))
    except Exception:
        operations = {}
    return Sample(tree, helpers, talks_to_us, operations)


def _worked(before: Usage, after: Usage, seconds: float) -> bool:
    # Windows counts processor time in steps of 16 ms; a very short look must not take one
    # step of a process that only wakes up to check something for work.
    share = max(seconds, WINDOW_SECONDS / 3) / WINDOW_SECONDS
    cpu = moved = 0.0
    for pid, (cpu_now, moved_now) in after.items():
        if pid in before:
            cpu += max(0.0, cpu_now - before[pid][0])
            moved += max(0.0, moved_now - before[pid][1])
    return cpu >= CPU_SECONDS_PER_WINDOW * share or moved >= IO_BYTES_PER_WINDOW * share


def made_progress(before: Sample, after: Sample, seconds: float, *, runs_a_script: bool = False) -> bool:
    """Did anything happen between the two samples?"""
    if runs_a_script and any(count > before.operations.get(pid, count)
                             for pid, count in after.operations.items()):
        return True
    if after.talks_to_us:
        # It is waiting for an answer of Tlamatini's own process (a visible terminal, for
        # example), which has its own check for commands that hang.
        return True
    if set(before.tree) != set(after.tree):
        return True
    return _worked(before.tree, after.tree, seconds) or _worked(before.helpers, after.helpers, seconds)


class RunWatch:
    """How long ONE run has been silent, and how long this request has waited for it."""

    def __init__(self, log_path: str = "", *,
                 sampler: Callable[[Optional[int]], Optional[Sample]] = take_sample,
                 clock: Callable[[], float] = time.monotonic,
                 window: float = WINDOW_SECONDS,
                 runs_a_script: bool = False):
        self._runs_a_script = runs_a_script
        self._log_path = log_path or ""
        self._sampler = sampler
        self._clock = clock
        self._window = window
        self._log_state = self._read_log_state()
        self._base: Optional[Sample] = None
        self._base_at: Optional[float] = None
        self._last_sign = clock()
        self._request: Any = None
        self._last_look: Optional[float] = None
        #: Time this request has spent waiting for the run, over all its waits and looks.
        self.waited_seconds = 0.0

    def _read_log_state(self) -> Optional[Tuple[int, int]]:
        try:
            state = os.stat(self._log_path)
            return state.st_size, state.st_mtime_ns
        except (OSError, ValueError):
            return None

    @property
    def quiet_seconds(self) -> float:
        """How long it had been silent at the last look; measures nothing."""
        return max(0.0, self._clock() - self._last_sign)

    def silent_seconds(self, pid: Optional[int], *, limit: float = 0.0, request: Any = None) -> float:
        """Look at the run now and say how long it has shown no sign of life.

        Every look also adds to ``waited_seconds``; a new ``request`` of the user
        starts that count again.

        With a ``limit``, the run is measured once more before the answer reaches
        it, so nothing is called silent on an old measurement.
        """
        now = self._clock()
        if request != self._request:
            self._request, self._last_look, self.waited_seconds = request, None, 0.0
        if self._last_look is not None:
            self.waited_seconds += min(now - self._last_look, _LONGEST_LOOK_GAP_SECONDS)
        self._last_look = now
        log_state = self._read_log_state()
        if log_state != self._log_state:
            self._log_state = log_state
            self._last_sign = now
        elapsed = self._window if self._base_at is None else now - self._base_at
        if elapsed >= self._window or (limit and elapsed > 0 and now - self._last_sign >= limit):
            sample = self._sampler(pid)
            if sample is None or (self._base is not None
                                  and made_progress(self._base, sample, elapsed,
                                                    runs_a_script=self._runs_a_script)):
                self._last_sign = now
            self._base, self._base_at = sample, now
        return max(0.0, now - self._last_sign)


_WATCHES: "OrderedDict[str, RunWatch]" = OrderedDict()
_LOCK = threading.Lock()


def watch_for(run: Any, *, runs_a_script: bool = False) -> RunWatch:
    """The watch of this run; the same one for every wait on it."""
    key = str(getattr(run, "runId", "") or "")
    with _LOCK:
        watch = _WATCHES.get(key)
        if watch is None:
            watch = RunWatch(str(getattr(run, "logPath", "") or ""), runs_a_script=runs_a_script)
            _WATCHES[key] = watch
            while len(_WATCHES) > _MAX_WATCHES:
                _WATCHES.popitem(last=False)
        return watch


def forget(run: Any) -> None:
    """The run ended: its watch is no longer needed."""
    with _LOCK:
        _WATCHES.pop(str(getattr(run, "runId", "") or ""), None)
