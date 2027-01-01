"""Says when a coding assistant that ACPX started may be stopped.

A time limit never stops a program that is working, however long it takes. It is
stopped only when its limit has passed and it has done nothing at all for a long
time. ``_OwnLimit``, ``_shared_limit`` and ``_WorkWatch`` are the same text as in the
SHARED TIME LIMIT HELPERS of the agents; ``test_valid_long_run_tests`` compares them.

Standard library and psutil only, and nothing from ``agent.*``: ``tlamatini_acpx.py``
loads this file by its path, outside Django.
"""
import os
import subprocess


# --- the same text as in every agent that runs programs ---
class _OwnLimit(float):
    """A limit somebody set for this agent or this run. It is kept exactly."""


def _shared_limit(own_value, entry, default):
    """Seconds a program may run.

    The agent's own setting wins. Without one, the general entry in Tlamatini's
    main config.json decides. ``default`` is used when neither holds a number.
    Only an own setting is exact: a general limit never stops a program that is
    still working (see ``_WorkWatch``).
    """
    import json
    import math
    values = [own_value]
    try:
        path = (os.environ.get('CONFIG_PATH') or '').strip()
        folder = os.path.dirname(os.path.abspath(__file__))
        while not path:
            parent = os.path.dirname(folder)
            if parent == folder:
                break
            if os.path.basename(folder).lower() == 'agents':
                candidate = os.path.join(parent, 'config.json')
                if os.path.isfile(candidate):
                    path = candidate
            folder = parent
        if path:
            with open(path, 'r', encoding='utf-8-sig') as stream:
                values.append(json.load(stream).get(entry))
    except Exception:
        pass
    for position, value in enumerate(values):
        if value is None or isinstance(value, bool):
            continue
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(seconds) and seconds > 0:
            seconds = min(seconds, 604800.0)
            return seconds if position else _OwnLimit(seconds)
    return default if isinstance(default, _OwnLimit) else float(default)


class _WorkWatch:
    """Says when a program's time is really over.

    A general limit never stops a program that is working, however long it takes.
    It is working while it, or any program it started, uses the processor, reads,
    writes, prints, or starts or ends a program. It is stopped only when its limit
    has passed AND it did none of that for ``quiet`` seconds. What cannot be
    measured counts as work, and time nobody watched (a sleeping computer) is not
    silence. A limit somebody set (``_OwnLimit``) is kept exactly.
    """

    def __init__(self, process, limit, quiet=None):
        import time
        self._clock = time.monotonic
        self.process, self.limit = process, limit
        self.exact = limit is None or isinstance(limit, _OwnLimit)
        if quiet is None:
            quiet = _shared_limit(None, 'chat_agent_run_wait_hang_seconds', 180)
            quiet = min(quiet, limit or quiet)
        self.quiet = float(quiet)
        self.step = min(60.0, max(0.25, self.quiet / 12.0))
        self.started, self.silence = self._clock(), 0.0
        self._looked = self._seen = self._said = None
        self._known, self._read = {}, {}

    def wait_seconds(self):
        """How long to wait for the program before asking ``over()`` again."""
        passed = self._clock() - self.started
        if self.limit is None:
            return 3600.0
        if self.exact:
            return min(3600.0, max(0.01, self.limit - passed))
        return min(3600.0, max(self.step, self.limit - self.quiet - self.step - passed))

    def over(self):
        """True when the program must be stopped now."""
        passed = self._clock() - self.started
        if self.limit is None or self.exact:
            return self.limit is not None and passed >= self.limit
        if passed < self.limit - self.quiet - self.step:
            return False
        silent = self.silent_seconds()
        if passed < self.limit:
            return False
        if silent >= self.quiet:
            self._say('warning', f'No sign of work for {silent:.0f}s and the {self.limit:g}s limit '
                                 'has passed: the program is stopped.')
            return True
        if silent < 2 * self.step and (self._said is None or passed - self._said >= 600):
            self._said = passed
            self._say('info', f'Still working after {passed:.0f}s, so it is not stopped. '
                              f'Its {self.limit:g}s limit is only for a program without any work.')
        return False

    def silent_seconds(self):
        """How long the program has shown no sign of work, as far as it was watched."""
        if self._looked is None or self._clock() - self._looked >= self.step:
            self._look()
        return self.silence

    @staticmethod
    def _say(level, text):
        try:
            import logging
            getattr(logging, level)('\u23f3 ' + text)
        except Exception:
            pass

    def _look(self):
        try:
            ended = self.process.poll() is not None
            seen = self._measure()
        except Exception:
            ended, seen = False, None
        before, looked, self._looked = self._seen, self._looked, self._clock()
        self._seen = seen
        if looked is None:
            return
        passed = self._looked - looked
        if seen is None or before is None or self._worked(before, seen, passed, ended):
            self.silence = 0.0
        else:
            # After a longer gap the computer was asleep: that time counts for nothing.
            self.silence += min(passed, 2 * self.step) if passed <= 60 + 2 * self.step else 0.0

    @staticmethod
    def _worked(before, after, seconds, ended=False):
        if set(before) != set(after):
            return True
        processor = data = 0
        for program, (used, operations, moved) in after.items():
            if used is None or before[program][0] is None:
                return True
            # Once the program itself has ended, the pulse of a service it left open is not work.
            if operations > before[program][1] and not ended:
                return True
            processor += used - before[program][0]
            data += moved - before[program][2]
        # Windows counts processor time in steps of 16 ms; an idle program takes one sometimes.
        part = max(seconds, 5.0) / 15.0
        return processor >= 0.10 * part or data >= 65536 * part

    def _measure(self):
        """{program: (processor seconds, operations, bytes)} of everything this run has open."""
        import time
        import psutil
        try:
            links = psutil._ppid_map()
        except Exception:
            links = {item.pid: item.info['ppid'] for item in psutil.process_iter(['ppid'])}
        mark = getattr(self.process, '_tlm_mark', None)
        known, found = self._known, {}
        if not known:
            try:
                known[self.process.pid] = psutil.Process(self.process.pid).create_time()
            except Exception:
                known[self.process.pid] = (getattr(self.process, '_tlm_started', 0) or time.time()) - 2
        for pid in list(known):
            if pid in links:
                try:
                    program = psutil.Process(pid)
                    if abs(program.create_time() - known[pid]) <= 2.1:
                        found[pid] = program
                    else:
                        known.pop(pid)
                except Exception:
                    pass
        children = {}
        for pid, parent in links.items():
            children.setdefault(parent, []).append(pid)
        pending = list(known)
        while pending:
            parent = pending.pop()
            for pid in children.get(parent, []):
                if pid in known or pid == os.getpid():
                    continue
                try:
                    program = psutil.Process(pid)
                    born = program.create_time()
                except Exception:
                    continue
                if born >= known[parent] - 0.1:
                    known[pid], found[pid] = born, program
                    pending.append(pid)
        # A helper that closed at once left no link to its programs: read the mark.
        for pid in [pid for pid in self._read if pid not in links]:
            del self._read[pid]
        for pid in (links if mark else ()):
            if pid in known or self._read.get(pid, 0) > 2 or pid == os.getpid():
                continue
            self._read[pid] = self._read.get(pid, 0) + 1
            try:
                program = psutil.Process(pid)
                if mark in program.environ().get('TLAMATINI_RUN_MARKS', ''):
                    known[pid], found[pid] = program.create_time(), program
                else:
                    self._read[pid] = 3
            except Exception:
                pass
        used = {}
        for pid, program in found.items():
            try:
                times = program.cpu_times()
                processor = float(times.user) + float(times.system)
            except psutil.NoSuchProcess:
                continue
            except Exception:
                processor = None
            operations = moved = 0
            try:
                io = program.io_counters()
                operations = sum(int(getattr(io, name, 0))
                                 for name in ('read_count', 'write_count', 'other_count'))
                moved = sum(int(getattr(io, name, 0))
                            for name in ('read_bytes', 'write_bytes', 'other_bytes'))
            except Exception:
                pass
            used[(pid, known[pid])] = (processor, operations, moved)
        return used
# --- end of the shared text ---


def silence_allowed(config):
    """Seconds without any work before a coding assistant counts as stuck.

    It waits for a model that may think for many minutes and send nothing, so the
    general entry for long tasks is used, not the three minutes of other programs.
    """
    value = (config or {}).get('long_task_timeout_seconds')
    try:
        seconds = float(value) if not isinstance(value, bool) else 0.0
    except (TypeError, ValueError):
        seconds = 0.0
    return min(seconds, 604800.0) if 0 < seconds < float('inf') else 1800.0


def wait_for(process, limit, quiet, cancelled=None):
    """Wait until ``process`` ends, and return ``(stdout, stderr, how)``.

    ``how`` is ``'ended'``, ``'silent'`` (the limit has passed and it did nothing for
    ``quiet`` seconds) or ``'cancelled'``. The caller stops the program.
    """
    watch = _WorkWatch(process, float(limit), float(quiet))
    while True:
        pause = watch.wait_seconds()
        try:
            out, err = process.communicate(timeout=min(pause, 0.5) if cancelled else pause)
            return out or '', err or '', 'ended'
        except subprocess.TimeoutExpired:
            if cancelled and cancelled():
                return '', '', 'cancelled'
            if watch.over():
                return '', '', 'silent'
