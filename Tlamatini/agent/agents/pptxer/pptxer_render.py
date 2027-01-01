# ══════════════════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ══════════════════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
#
# pptxer_render.py — PPTXer LOOKS AT ITS OWN SLIDES.
#
# Angela's requirement, verbatim: *"THE AGENT MUST BE ABLE TO VISUALIZE ITS OWN
# SLIDES, SO IT MUST [BE] SOMETHING SIMILAR TO SHOTER BUT IN THE POWER POINT
# FILE CONTEXT TO VERIFY THAT [IT] DOES NOT OVERLAP CONTENT OR WRITE TEXT
# OUTSIDE ITS MARGINS AND SPACE DESIGNATED."*
#
# ⚠️ This module is SELF-CONTAINED by design. It does NOT call the Shoter agent
# and does NOT import it. Angela: *"THIS NEW AGENT MUST BE INDEPENDENT FROM
# OTHER AGENTS, SO IF YOU NEED TO USE A CAPACITY SIMILAR TO OTHER AGENTS LIKE
# SHOTER GENERATE THE CODE AND EMBED [IT] INTO THE SAME pptxer.py."* The
# screen-capture idea is borrowed; the code is PPTXer's own.
#
# Sibling module of pptxer.py. Stdlib + Pillow; PyMuPDF and pywin32 are used
# LAZILY when present. Imports nothing from agent.*.
#
# ═════════════════════════════════════════════════════════════════════════════
#  THE FOUR-TIER LADDER  (best evidence first, always something at the bottom)
# ═════════════════════════════════════════════════════════════════════════════
#
#   TIER 1 · POWERPOINT COM          ← TRUE PIXELS. What the audience will see.
#            Drives the installed PowerPoint through `Presentation.Export`.
#            Requires PowerPoint + pywin32. This is ground truth: it is
#            PowerPoint's own renderer, PowerPoint's own line-breaking, and
#            PowerPoint's own font substitution.
#
#   TIER 2 · LIBREOFFICE HEADLESS    ← real rendering, no Microsoft Office.
#            `soffice --convert-to pdf` then rasterise with PyMuPDF. Not
#            identical to PowerPoint (different text engine) but a genuine
#            independent layout, which makes it a useful second opinion.
#
#   TIER 3 · GEOMETRIC PREVIEW       ← ALWAYS AVAILABLE, zero dependencies.
#            Paints the slide from the shape tree with Pillow: real fonts, real
#            EMU positions, real colours. Not pixel-identical to PowerPoint, but
#            it shows composition, balance and collisions truthfully — and it
#            works on a machine with no Office at all.
#
#   TIER 0 · THE GEOMETRIC AUDIT     ← runs regardless, needs no image.
#            Lives in pptxer_audit; listed here because it is what makes the
#            other three OPTIONAL rather than load-bearing.
#
# ═════════════════════════════════════════════════════════════════════════════
#  CONTRACTS (do NOT weaken)
# ═════════════════════════════════════════════════════════════════════════════
#  1. ⚠️ A TIER THAT IS UNAVAILABLE IS REPORTED AS UNAVAILABLE — NEVER AS
#     "no problems found". This is the ACPX `--version` lie in a new costume:
#     a probe that cannot run has NO opinion, and reporting `ready: null`
#     rather than `ready: true` is the whole difference between an honest
#     agent and a plausible one.
#  2. COM IS DRIVEN INVISIBLY AND ALWAYS TORN DOWN. PowerPoint is opened with
#     no window, the presentation is closed in a `finally`, and the app is quit
#     even when the export raised — a leaked POWERPNT.EXE holding a file handle
#     is a genuinely destructive failure mode.
#  3. COM NEVER TOUCHES THE USER'S ORIGINAL. The deck is copied into <app>/Temp
#     first and PowerPoint opens the COPY read-only, so an automation glitch
#     cannot modify or lock the deliverable.
#  4. FAIL-OPEN EVERYWHERE. Every tier returns a result object; none raises
#     into the caller. Rendering is diagnostics — it must never cost the deck.

import os
import shutil
import subprocess
import sys
import time


# >>> SHARED TIME LIMIT HELPERS (keep byte-identical in every agent that runs programs) >>>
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


def _start_program(cmd, **options):
    """``subprocess.Popen`` with a mark that lets ``_stop_tree`` find all its programs.

    Windows links a program to its parent only while that parent is open. The mark
    stays in the environment of every program of this run, whoever started it.
    """
    import time
    import uuid
    mark = uuid.uuid4().hex
    env = dict(os.environ if options.get('env') is None else options['env'])
    env['TLAMATINI_RUN_MARKS'] = (env.get('TLAMATINI_RUN_MARKS', '') + ' ' + mark).strip()
    options['env'] = env
    started = time.time()
    process = subprocess.Popen(cmd, **options)
    process._tlm_started, process._tlm_mark = started, mark
    return process


def _stop_tree(process):
    """Stop a program and every program it started. Never raises."""
    import time
    known, older = {}, {}
    mark = getattr(process, '_tlm_mark', None)
    try:
        import psutil

        def parents():
            try:
                return psutil._ppid_map()
            except Exception:
                return {item.pid: item.info['ppid'] for item in psutil.process_iter(['ppid'])}

        try:
            born = psutil.Process(process.pid).create_time()
        except Exception:
            born = (getattr(process, '_tlm_started', 0) or 0) - 2
        for attempt in range(5):
            children, running = {}, parents()
            for pid, parent in running.items():
                children.setdefault(parent, []).append(pid)
            known.setdefault(process.pid, born)
            pending, found = list(known), []
            while pending:
                parent = pending.pop(0)
                for pid in children.get(parent, []):
                    if pid in known or pid == os.getpid():
                        continue
                    try:
                        child = psutil.Process(pid)
                        child_born = child.create_time()
                    except Exception:
                        continue
                    # Windows uses process numbers again: a program older than its
                    # "parent" belongs to somebody else.
                    if child_born < known[parent] - 0.1:
                        continue
                    known[pid] = child_born
                    pending.append(pid)
                    found.append(child)
            # Parents first: a stopped script must not leave its wrapper running.
            for victim in ([] if attempt else [process]) + found:
                try:
                    victim.kill()
                except Exception:
                    pass
            # A helper that closed at once left no link to its programs: read the mark.
            for pid in (running if mark else ()):
                if pid in known or older.get(pid, 0) > 2 or pid == os.getpid():
                    continue
                older[pid] = older.get(pid, 0) + 1
                try:
                    child = psutil.Process(pid)
                    if mark in child.environ().get('TLAMATINI_RUN_MARKS', ''):
                        known[pid] = child.create_time()
                        found.append(child)
                        child.kill()
                    else:
                        older[pid] = 3
                except Exception:
                    pass
            time.sleep(0.02)
            if attempt and not found:
                break
    except Exception:
        pass
    if not known and os.name == 'nt':
        try:
            if process.poll() is None:
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(process.pid)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=15,
                               creationflags=0x08000000)
        except Exception:
            pass
    try:
        process.kill()
    except Exception:
        pass
    try:
        process.wait(timeout=5)
    except Exception:
        pass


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


def _run_bounded(cmd, timeout=None, input=None, capture_output=False, check=False, quiet=None,
                 **options):
    """``subprocess.run`` whose limit never stops a program that is still working.

    When the time is really over (see ``_WorkWatch``) the whole program is stopped.
    """
    if input is not None:
        options['stdin'] = subprocess.PIPE
    if capture_output:
        options['stdout'] = subprocess.PIPE
        options['stderr'] = subprocess.PIPE
    process = _start_program(cmd, **options)
    try:
        watch = _WorkWatch(process, timeout, quiet)
        while True:
            try:
                output, errors = process.communicate(input, timeout=watch.wait_seconds())
                break
            except subprocess.TimeoutExpired as expired:
                input = None
                if not watch.over():
                    continue
                _stop_tree(process)
                output, errors = expired.output, expired.stderr
                try:
                    output, errors = process.communicate(timeout=5)
                except Exception:
                    pass
                raise subprocess.TimeoutExpired(cmd, timeout, output=output, stderr=errors) from None
    except subprocess.TimeoutExpired:
        raise
    except BaseException:
        _stop_tree(process)
        raise
    finished = subprocess.CompletedProcess(cmd, process.returncode, output, errors)
    if check:
        finished.check_returncode()
    return finished


def _partial_output(expired):
    """The text a stopped program had written, or an empty string."""
    parts = []
    for part in (expired.output, expired.stderr):
        if isinstance(part, bytes):
            part = part.decode('utf-8', 'replace')
        if part and part.strip():
            parts.append(part.strip())
    return '\n'.join(parts)
# <<< SHARED TIME LIMIT HELPERS <<<

__all__ = [
    "RenderResult", "render_slides", "probe_renderers",
    "TIER_POWERPOINT", "TIER_LIBREOFFICE", "TIER_PREVIEW",
]

TIER_POWERPOINT = "powerpoint_com"
TIER_LIBREOFFICE = "libreoffice"
TIER_PREVIEW = "geometric_preview"


class RenderResult:
    """The outcome of a render attempt — including 'it could not run'."""

    __slots__ = ("tier", "images", "ok", "error", "seconds", "available",
                 "note", "width", "height", "text_bounds")

    def __init__(self, tier="", images=None, ok=False, error="", seconds=0.0,
                 available=None, note="", width=0, height=0, text_bounds=None):
        self.tier = tier
        self.images = list(images or [])
        self.ok = bool(ok)
        self.error = error
        self.seconds = float(seconds)
        # None = "we never got to find out", which is NOT the same as False.
        self.available = available
        self.note = note
        self.width = int(width)
        self.height = int(height)
        self.text_bounds = text_bounds

    @property
    def count(self) -> int:
        return len(self.images)

    @property
    def is_ground_truth(self) -> bool:
        """Only PowerPoint's own renderer settles what PowerPoint will draw."""
        return self.ok and self.tier == TIER_POWERPOINT

    def as_dict(self) -> dict:
        return {
            "tier": self.tier, "ok": self.ok, "images": self.count,
            "error": self.error, "seconds": round(self.seconds, 2),
            "available": self.available, "note": self.note,
            "width": self.width, "height": self.height,
            "text_bounds": self.text_bounds,
        }

    def __repr__(self) -> str:
        if self.ok:
            return (f"RenderResult({self.tier}: {self.count} slides "
                    f"in {self.seconds:.1f}s)")
        return f"RenderResult({self.tier}: FAILED {self.error[:60]})"


def _temp_dir(subdir="render") -> str:
    root = (os.environ.get("TLAMATINI_TEMP") or "").strip() or os.getcwd()
    target = os.path.join(root, "PPTXer", subdir)
    try:
        os.makedirs(target, exist_ok=True)
        return target
    except Exception:                                             # noqa: BLE001
        return root


# ─────────────────────────────────────────────────────────────────────────────
# Availability probes — honest about what they do and do not know
# ─────────────────────────────────────────────────────────────────────────────

def _powerpoint_available() -> tuple:
    """(available, detail). Checks pywin32 AND that PowerPoint is registered."""
    if not sys.platform.startswith("win"):
        return (False, "PowerPoint automation is Windows-only")
    try:
        import win32com.client  # noqa: F401
    except Exception as exc:                                      # noqa: BLE001
        return (False, f"pywin32 is not installed ({exc})")

    # Registration is the real question: pywin32 can be present on a machine
    # with no Office at all.
    try:
        import winreg
        for hive in (winreg.HKEY_CLASSES_ROOT,):
            try:
                with winreg.OpenKey(hive, r"PowerPoint.Application\CurVer"):
                    return (True, "PowerPoint is registered for automation")
            except FileNotFoundError:
                continue
    except Exception:                                             # noqa: BLE001
        pass

    for candidate in (
        r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
        r"C:\Program Files (x86)\Microsoft Office\root\Office16\POWERPNT.EXE",
        r"C:\Program Files\Microsoft Office\Office16\POWERPNT.EXE",
        r"C:\Program Files (x86)\Microsoft Office\Office15\POWERPNT.EXE",
    ):
        if os.path.isfile(candidate):
            return (True, f"found {candidate}")

    return (False, "PowerPoint does not appear to be installed")


def _powerpoint_pids():
    """Running POWERPNT.EXE PIDs; None when ownership cannot be established."""
    try:
        import psutil
    except Exception:                                             # noqa: BLE001
        return None
    found = set()
    try:
        for proc in psutil.process_iter(["pid", "name"]):
            name = (proc.info.get("name") or "").upper()
            if name == "POWERPNT.EXE":
                found.add(int(proc.info["pid"]))
    except Exception:                                             # noqa: BLE001
        return None
    return found


def _reap_orphan_powerpoint(pre_existing, grace=6.0, owned_pids=None) -> list:
    """Terminate ONLY the PowerPoint this render started, and only if it hung.

    ⚠️ THE SAFETY RULE THAT MAKES THIS ACCEPTABLE: a PID present BEFORE the
    render is never touched. Angela may have PowerPoint open with unsaved work;
    an agent that kills by process NAME would destroy it. Only a process that
    (a) did not exist before we began and (b) is still alive after Quit() plus
    a grace period is considered ours and orphaned.

    Returns the PIDs actually terminated, so the caller can report them rather
    than silently killing things.
    """
    if not sys.platform.startswith("win"):
        return []
    if pre_existing is None or not owned_pids:
        return []
    try:
        import psutil
    except Exception:                                             # noqa: BLE001
        return []

    before = set(pre_existing or ())
    deadline = time.time() + float(grace)
    killed = []

    # Give PowerPoint a fair chance to exit on its own first. It usually does,
    # a second or two after the last COM reference is released.
    while time.time() < deadline:
        strays = (_powerpoint_pids() or set()) - before
        if owned_pids is not None:
            strays &= set(owned_pids)
        if not strays:
            return []
        time.sleep(0.4)

    strays = (_powerpoint_pids() or set()) - before
    if owned_pids is not None:
        strays &= set(owned_pids)
    for pid in strays:
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:                                     # noqa: BLE001
                proc.kill()
            killed.append(pid)
        except Exception:                                         # noqa: BLE001
            continue
    return killed


def _libreoffice_binary():
    """Path to soffice, or ''."""
    found = shutil.which("soffice") or shutil.which("soffice.exe")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/usr/bin/soffice", "/usr/local/bin/soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if os.path.isfile(candidate):
            return candidate
    return ""


def _pymupdf_available() -> bool:
    try:
        import fitz  # noqa: F401
        return True
    except Exception:                                             # noqa: BLE001
        return False


def probe_renderers() -> dict:
    """What can this machine actually do? Reported verbatim by the agent."""
    ppt_ok, ppt_detail = _powerpoint_available()
    lo = _libreoffice_binary()
    try:
        from PIL import Image  # noqa: F401
        pillow = True
    except Exception:                                             # noqa: BLE001
        pillow = False

    return {
        TIER_POWERPOINT: {
            "available": ppt_ok, "detail": ppt_detail,
            "quality": "ground truth — PowerPoint's own renderer",
        },
        TIER_LIBREOFFICE: {
            "available": bool(lo) and _pymupdf_available(),
            "detail": (f"soffice at {lo}" if lo else "soffice not found")
                      + ("" if _pymupdf_available() else "; PyMuPDF missing"),
            "quality": "independent real rendering (not PowerPoint's engine)",
        },
        TIER_PREVIEW: {
            "available": pillow, "detail": "Pillow" if pillow else "Pillow missing",
            "quality": "geometric preview — composition is truthful, "
                       "pixels are approximate",
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# TIER 1 — PowerPoint COM
# ─────────────────────────────────────────────────────────────────────────────

def _powerpoint_text_bounds(slide, slide_index, tolerance_pt=1.0):
    """Measure Office's laid-out glyph bounds, including every table cell.

    This is independent of the Pillow fit estimate. Export alone says nothing
    about text visibility: PowerPoint happily exports overflowing text.
    """
    result = {"frames": [], "overflows": [], "errors": []}

    def visit(shape, name, is_cell=False):
        try:
            if not is_cell and shape.Type == 6:  # msoGroup
                for i in range(1, shape.GroupItems.Count + 1):
                    child = shape.GroupItems.Item(i)
                    visit(child, f"{name}/{child.Name}")
            if shape.HasTable:
                table = shape.Table
                for r in range(1, table.Rows.Count + 1):
                    for c in range(1, table.Columns.Count + 1):
                        visit(table.Cell(r, c).Shape, f"{name}[{r},{c}]", is_cell=True)
                return
            if not shape.HasTextFrame or not shape.TextFrame.HasText:
                return
            frame = shape.TextFrame
            text_range = frame.TextRange
            text = str(text_range.Text)
            if not text.strip():
                return
            x, y = float(shape.Left), float(shape.Top)
            w, h = float(shape.Width), float(shape.Height)
            # The whole range includes Office's invisible paragraph mark.
            # Measure selected visible characters of each line instead: the
            # implicit mark can add 5pt to a perfectly right-aligned footer.
            import re
            bounds = []
            start = 1
            for segment in re.split(r"([\r\n\v])", text):
                visible = segment.rstrip()
                if visible:
                    selected = text_range.Characters(start, len(visible.encode("utf-16-le")) // 2)
                    bounds.append((float(selected.BoundLeft), float(selected.BoundTop),
                                   float(selected.BoundWidth), float(selected.BoundHeight)))
                start += len(segment.encode("utf-16-le")) // 2
            left = min(b[0] for b in bounds)
            top = min(b[1] for b in bounds)
            width = max(b[0] + b[2] for b in bounds) - left
            height = max(b[1] + b[3] for b in bounds) - top
            if is_cell:
                # Cell.Shape exposes a cell-local range with an origin at
                # (marginLeft, 0), even though Shape.Left/Top are slide-local.
                # Compare its measured extents to the cell's content area.
                left, top = x + frame.MarginLeft, y + frame.MarginTop
            box = {"left": x, "top": y, "width": w, "height": h}
            excess = max(x + frame.MarginLeft - left,
                         y + frame.MarginTop - top,
                         left + width - (x + w - frame.MarginRight),
                         top + height - (y + h - frame.MarginBottom))
            entry = {"slide": slide_index, "name": name, "text": text,
                     "measurement": "cell-local extents" if is_cell else "slide-local character bounds",
                     "box_pt": box, "ink_pt": {"left": left, "top": top, "width": width, "height": height},
                     "overflow_pt": max(0.0, excess)}
            result["frames"].append(entry)
            if excess > tolerance_pt:
                result["overflows"].append(entry)
        except Exception as exc:
            result["errors"].append(f"slide {slide_index}, {name}: {exc}")

    for i in range(1, slide.Shapes.Count + 1):
        shape = slide.Shapes.Item(i)
        visit(shape, str(shape.Name))
    return result


class _OfficeWatch(_WorkWatch):
    """The worker only waits while PowerPoint draws, so PowerPoint's work counts too.

    Its plain operations do not count: a PowerPoint parked on a dialog makes some.
    """

    def _measure(self):
        import psutil
        found = super()._measure()
        for program in psutil.process_iter(['name']):
            try:
                if str(program.info['name'] or '').upper() != 'POWERPNT.EXE':
                    continue
                times, io = program.cpu_times(), program.io_counters()
                found[(program.pid, program.create_time())] = (
                    float(times.user) + float(times.system), 0,
                    int(io.read_bytes) + int(io.write_bytes))
            except Exception:
                continue
        return found


def _run_office(command, timeout, folder):
    """Wait for the Office worker as long as it, or PowerPoint, is working."""
    process = _start_program(
        command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    watch = _OfficeWatch(process, timeout)
    try:
        while True:
            try:
                output, errors = process.communicate(timeout=watch.wait_seconds())
                return subprocess.CompletedProcess(command, process.returncode, output, errors)
            except subprocess.TimeoutExpired:
                if watch.over():
                    raise subprocess.TimeoutExpired(command[:1], float(timeout)) from None
    except BaseException:
        _stop_tree(process)
        raise


def render_with_powerpoint(pptx_path, out_dir=None, width=1600,
                           timeout=180) -> RenderResult:
    """Run Office in a disposable worker that is stopped only when it hangs.

    COM calls can hang, and Office can disconnect a proxy while it is being
    released. Neither belongs in the application process. An export that is still
    drawing is never stopped; an ``_OwnLimit`` is kept exactly. Paths and results
    cross the boundary as JSON.
    """
    available, detail = _powerpoint_available()
    if not available:
        return RenderResult(tier=TIER_POWERPOINT, available=False, error=detail)
    import json
    import tempfile
    started = time.time()
    dest = os.path.abspath(out_dir or _temp_dir("shots"))
    with tempfile.TemporaryDirectory(prefix="office_worker_", dir=_temp_dir("work")) as work:
        request = os.path.join(work, "request.json")
        response = os.path.join(work, "response.json")
        ownership = os.path.join(work, "ownership.json")
        with open(request, "w", encoding="utf-8") as file:
            json.dump({"path": os.path.abspath(pptx_path), "dest": dest,
                       "width": width, "timeout": timeout, "response": response,
                       "ownership": ownership}, file)
        worker = (
            "import json,sys; from pptxer_render import _render_with_powerpoint_in_process; "
            "a=json.load(open(sys.argv[1],encoding='utf-8')); "
            "r=_render_with_powerpoint_in_process(a['path'],a['dest'],a['width'],a['timeout'],a['ownership']); "
            "d=r.as_dict(); d['image_paths']=r.images; "
            "json.dump(d,open(a['response'],'w',encoding='utf-8'))"
        )
        try:
            process = _run_office([sys.executable, "-c", worker, request], timeout,
                                  os.path.dirname(os.path.abspath(__file__)))
            if process.returncode or not os.path.isfile(response):
                raise RuntimeError(f"Office worker exited {process.returncode}: {process.stderr[-1200:]}")
            with open(response, encoding="utf-8") as file:
                data = json.load(file)
            return RenderResult(
                tier=TIER_POWERPOINT, images=data["image_paths"], ok=data["ok"],
                available=data["available"], error=data["error"], note=data["note"],
                width=data["width"], height=data["height"],
                seconds=time.time() - started, text_bounds=data.get("text_bounds"))
        except Exception as exc:
            # Only the HWND-identified Office process belongs to this worker.
            # A concurrently opened presentation is never a cleanup candidate.
            try:
                with open(ownership, encoding="utf-8") as file:
                    owned = json.load(file)
                import psutil
                for entry in owned:
                    proc = psutil.Process(entry["pid"])
                    if (proc.name().upper() == "POWERPNT.EXE"
                            and abs(proc.create_time() - entry["created"]) < 0.1):
                        proc.terminate()
            except Exception:
                pass
            return RenderResult(tier=TIER_POWERPOINT, available=True,
                                error=f"PowerPoint worker failed or timed out: {exc}",
                                seconds=time.time() - started)


def _render_with_powerpoint_in_process(pptx_path, out_dir=None, width=1600,
                                       timeout=180, ownership_path=None) -> RenderResult:
    """Export every slide as a PNG using the installed PowerPoint.

    This is the only tier that answers "what will the audience actually see?",
    because it is PowerPoint doing the drawing: its own text layout, its own
    font substitution, its own autofit.
    """
    available, detail = _powerpoint_available()
    if not available:
        # Contract 1 — an unavailable tier has NO opinion.
        return RenderResult(tier=TIER_POWERPOINT, ok=False, available=False,
                            error=detail,
                            note="this tier was not run, so it reports nothing "
                                 "about the deck's correctness")

    started = time.time()
    dest = out_dir or _temp_dir("shots")
    try:
        os.makedirs(dest, exist_ok=True)
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_POWERPOINT, ok=False, available=True,
                            error=f"could not create the output directory: {exc}")

    # Contract 3 — never open the deliverable itself.
    work = os.path.join(_temp_dir("work"),
                        f"render_{os.getpid()}_{int(time.time())}.pptx")
    try:
        shutil.copy2(pptx_path, work)
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_POWERPOINT, ok=False, available=True,
                            error=f"could not copy the deck for rendering: {exc}")

    app = None
    presentation = None
    images = []
    error = ""
    text_bounds = {"frames": [], "overflows": [], "errors": []}
    # ⚠️ Record the PowerPoint processes that existed BEFORE we start, so the
    # teardown can tell OUR child from a presentation Angela has open herself.
    # Killing by name would close her unsaved work — never acceptable.
    pre_existing = _powerpoint_pids()
    owned_pids = set()
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        app = win32com.client.DispatchEx("PowerPoint.Application")
        try:
            import win32process
            pid = win32process.GetWindowThreadProcessId(int(app.HWND))[1]
            if pre_existing is not None and pid not in pre_existing:
                owned_pids.add(pid)
                if ownership_path:
                    import json
                    import psutil
                    with open(ownership_path, "w", encoding="utf-8") as file:
                        json.dump([{"pid": pid, "created": psutil.Process(pid).create_time()}], file)
        except Exception:
            # PowerPoint can reuse a user's existing process even for
            # DispatchEx. Never quit or reap an instance we cannot identify.
            pass

        # Application properties affect every open presentation. Only change
        # them when this worker owns the instance; WithWindow=False below
        # keeps our copy hidden even if Office reuses the user's instance.
        if owned_pids:
            try:
                app.Visible = False
            except Exception:                                     # noqa: BLE001
                try:
                    app.WindowState = 2       # ppWindowMinimized
                except Exception:                                 # noqa: BLE001
                    pass
            try:
                app.DisplayAlerts = 0         # ppAlertsNone
            except Exception:                                     # noqa: BLE001
                pass

        presentation = app.Presentations.Open(
            work, ReadOnly=True, Untitled=False, WithWindow=False)

        slide_w = float(presentation.PageSetup.SlideWidth or 960.0)
        slide_h = float(presentation.PageSetup.SlideHeight or 540.0)
        px_w = int(width)
        px_h = int(round(px_w * slide_h / slide_w)) if slide_w else int(width * 0.5625)

        count = int(presentation.Slides.Count)
        for i in range(1, count + 1):
            target = os.path.join(dest, f"slide_{i:03d}.png")
            try:
                presentation.Slides(i).Export(target, "PNG", px_w, px_h)
                if os.path.isfile(target):
                    images.append(target)
                measured = _powerpoint_text_bounds(presentation.Slides(i), i)
                for key in text_bounds:
                    text_bounds[key].extend(measured[key])
            except Exception as exc:                              # noqa: BLE001
                error = f"slide {i} failed to export: {exc}"
                break

        return RenderResult(
            tier=TIER_POWERPOINT, images=images, ok=bool(images) and not error,
            error=error, seconds=time.time() - started, available=True,
            width=px_w, height=px_h,
            text_bounds=text_bounds,
            note=(f"exported {len(images)} of {count} slides with the installed "
                  f"PowerPoint at {px_w}x{px_h}px"),
        )

    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_POWERPOINT, ok=False, available=True,
                            images=images, seconds=time.time() - started,
                            error=f"PowerPoint automation failed: {exc}")
    finally:
        # Contract 2 — ALWAYS tear down, in this exact order.
        #
        # ⚠️ MEASURED 2026-09-14: `app.Quit()` alone is NOT enough. A live
        # POWERPNT.EXE (pid 10316) survived a clean Quit() in testing, because
        # the COM proxies still held references and PowerPoint will not exit
        # while an automation client is attached. The fix is three-part:
        # drop the references, collect them, and only THEN verify.
        try:
            if presentation is not None:
                presentation.Close()
        except Exception:                                         # noqa: BLE001
            pass
        try:
            if app is not None and owned_pids:
                app.Quit()
        except Exception:                                         # noqa: BLE001
            pass

        # Release the COM proxies BEFORE CoUninitialize, then force a collect:
        # CPython may otherwise hold the last reference until the next GC, and
        # PowerPoint stays alive exactly that long.
        presentation = None
        app = None
        try:
            import gc
            gc.collect()
        except Exception:                                         # noqa: BLE001
            pass

        try:
            import pythoncom
            pythoncom.CoUninitialize()
        except Exception:                                         # noqa: BLE001
            pass

        _reap_orphan_powerpoint(pre_existing, owned_pids=owned_pids)

        try:
            if os.path.isfile(work):
                os.remove(work)
        except Exception:                                         # noqa: BLE001
            pass


# ─────────────────────────────────────────────────────────────────────────────
# TIER 2 — LibreOffice headless → PDF → PyMuPDF
# ─────────────────────────────────────────────────────────────────────────────

def render_with_libreoffice(pptx_path, out_dir=None, width=1600,
                            timeout=180) -> RenderResult:
    """Convert to PDF with LibreOffice, then rasterise with PyMuPDF."""
    soffice = _libreoffice_binary()
    if not soffice:
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=False,
                            error="LibreOffice (soffice) is not installed",
                            note="this tier was not run, so it reports nothing "
                                 "about the deck's correctness")
    if not _pymupdf_available():
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=False,
                            error="PyMuPDF is not available to rasterise the PDF",
                            note="this tier was not run")

    started = time.time()
    dest = out_dir or _temp_dir("shots_lo")
    staging = _temp_dir("lo_pdf")
    try:
        os.makedirs(dest, exist_ok=True)
        os.makedirs(staging, exist_ok=True)
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=True,
                            error=f"could not create output directories: {exc}")

    try:
        # stdin=DEVNULL is not optional: a headless soffice that decides to ask
        # a question blocks for the FULL timeout otherwise (the watchdog's
        # zero-CPU-zero-IO hang class).
        proc = _run_bounded(
            [soffice, "--headless", "--norestore", "--invisible",
             "--convert-to", "pdf", "--outdir", staging, str(pptx_path)],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired:
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=True,
                            seconds=time.time() - started,
                            error=f"LibreOffice did not finish within {timeout}s")
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=True,
                            error=f"could not run LibreOffice: {exc}")

    base = os.path.splitext(os.path.basename(str(pptx_path)))[0]
    pdf_path = os.path.join(staging, base + ".pdf")
    if not os.path.isfile(pdf_path):
        tail = (proc.stderr or b"").decode("utf-8", errors="replace")[-240:]
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=True,
                            seconds=time.time() - started,
                            error=f"LibreOffice produced no PDF. {tail}".strip())

    images = []
    try:
        import fitz
        doc = fitz.open(pdf_path)
        try:
            for i, page in enumerate(doc, start=1):
                zoom = float(width) / max(1.0, page.rect.width)
                pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
                target = os.path.join(dest, f"slide_{i:03d}.png")
                pix.save(target)
                if os.path.isfile(target):
                    images.append(target)
        finally:
            doc.close()
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_LIBREOFFICE, ok=False, available=True,
                            images=images, seconds=time.time() - started,
                            error=f"the PDF could not be rasterised: {exc}")
    finally:
        try:
            os.remove(pdf_path)
        except Exception:                                         # noqa: BLE001
            pass

    return RenderResult(
        tier=TIER_LIBREOFFICE, images=images, ok=bool(images),
        seconds=time.time() - started, available=True, width=int(width),
        note=(f"rendered {len(images)} slides through LibreOffice — an "
              f"independent engine, so small differences from PowerPoint are "
              f"expected and are not necessarily defects"),
    )


# ─────────────────────────────────────────────────────────────────────────────
# TIER 3 — the geometric preview. ALWAYS available.
# ─────────────────────────────────────────────────────────────────────────────

def render_preview(slide_specs, out_dir=None, width=1600,
                   slide_w_emu=12192000, slide_h_emu=6858000) -> RenderResult:
    """Paint slides from PPTXer's OWN shape records, with Pillow.

    `slide_specs` is a list of dicts the builder produced while placing shapes:
        {"index": 1, "background": "<png path>|#RRGGBB",
         "shapes": [{"kind": "rect|text|image|line",
                     "box": {left, top, width, height},
                     "fill": "#RRGGBB", "line": "#RRGGBB",
                     "text": "...", "lines": [...], "size_pt": 24,
                     "font_path": "...", "color": "#RRGGBB",
                     "align": "left|center|right"}]}
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_PREVIEW, ok=False, available=False,
                            error=f"Pillow is not available: {exc}")

    started = time.time()
    dest = out_dir or _temp_dir("preview")
    try:
        os.makedirs(dest, exist_ok=True)
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_PREVIEW, ok=False, available=True,
                            error=f"could not create the output directory: {exc}")

    px_w = max(320, int(width))
    px_h = max(180, int(round(px_w * slide_h_emu / float(slide_w_emu or 1))))
    scale = px_w / float(slide_w_emu or 1)
    images = []
    font_cache = {}

    def _emu(v):
        return int(round(float(v) * scale))

    def _col(value, default=(0, 0, 0, 255)):
        try:
            s = str(value or "").strip().lstrip("#")
            if len(s) == 6:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
            if len(s) == 8:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16),
                        int(s[6:8], 16))
        except Exception:                                         # noqa: BLE001
            pass
        return default

    def _font(path, size_pt):
        px = max(6, int(round(float(size_pt) * scale * 12700)))
        key = (path, px)
        if key in font_cache:
            return font_cache[key]
        f = None
        if path and os.path.isfile(path):
            try:
                f = ImageFont.truetype(path, px)
            except Exception:                                     # noqa: BLE001
                f = None
        if f is None:
            try:
                f = ImageFont.load_default(px)
            except Exception:                                     # noqa: BLE001
                f = ImageFont.load_default()
        font_cache[key] = f
        return f

    try:
        for spec in (slide_specs or []):
            idx = int(spec.get("index", len(images) + 1))
            bg = spec.get("background")
            if bg and isinstance(bg, str) and os.path.isfile(bg):
                try:
                    img = Image.open(bg).convert("RGB").resize(
                        (px_w, px_h), Image.LANCZOS)
                except Exception:                                 # noqa: BLE001
                    img = Image.new("RGB", (px_w, px_h), _col(bg, (16, 16, 20))[:3])
            else:
                img = Image.new("RGB", (px_w, px_h), _col(bg, (16, 16, 20))[:3])

            draw = ImageDraw.Draw(img, "RGBA")

            for shape in spec.get("shapes", []):
                box = shape.get("box") or {}
                x0 = _emu(box.get("left", 0))
                y0 = _emu(box.get("top", 0))
                x1 = x0 + _emu(box.get("width", 0))
                y1 = y0 + _emu(box.get("height", 0))
                kind = (shape.get("kind") or "rect").lower()

                if kind == "image":
                    src = shape.get("path")
                    if src and os.path.isfile(src):
                        try:
                            pic = Image.open(src).convert("RGBA")
                            target_size = (max(1, x1 - x0), max(1, y1 - y0))
                            if shape.get("crop"):
                                from PIL import ImageOps
                                pic = ImageOps.fit(pic, target_size, method=Image.LANCZOS)
                            else:
                                pic = pic.resize(target_size, Image.LANCZOS)
                            img.paste(pic, (x0, y0), pic)
                            continue
                        except Exception:                         # noqa: BLE001
                            pass
                    draw.rectangle([x0, y0, x1, y1], outline=(150, 150, 150, 200),
                                   width=2)
                    continue

                if kind == "line":
                    draw.line([x0, y0, x1, y1],
                              fill=_col(shape.get("line"), (200, 200, 200, 255)),
                              width=max(1, _emu(shape.get("weight", 12700))))
                    continue

                if kind in ("rect", "panel", "shape"):
                    fill = shape.get("fill")
                    outline = shape.get("line")
                    draw.rectangle(
                        [x0, y0, x1, y1],
                        fill=_col(fill, None) if fill else None,
                        outline=_col(outline) if outline else None,
                        width=max(1, _emu(shape.get("weight", 12700))) if outline else 0,
                    )
                    continue

                if kind == "text":
                    inset = float(shape.get("inset_pt", 0)) * scale * 12700
                    x0, y0, x1, y1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
                    lines = shape.get("lines") or [shape.get("text", "")]
                    size_pt = float(shape.get("size_pt", 18))
                    fnt = _font(shape.get("font_path"), size_pt)
                    colour = _col(shape.get("color"), (245, 245, 245, 255))
                    spacing = float(shape.get("line_spacing", 1.18))
                    lh = (shape.get("line_height_pt") or size_pt * spacing) * scale * 12700
                    tracking = float(shape.get("tracking_em", 0)) * size_pt * scale * 12700
                    align = (shape.get("align") or "left").lower()
                    ty = y0
                    if shape.get("vertical_align") == "middle":
                        ty += max(0, ((y1 - y0) - len(lines) * lh) / 2)
                    for line in lines:
                        if not line:
                            ty += lh
                            continue
                        try:
                            bbox = draw.textbbox((0, 0), line, font=fnt)
                            tw = max(bbox[2] - bbox[0], draw.textlength(line, font=fnt)) + max(0, len(line) - 1) * tracking
                        except Exception:                         # noqa: BLE001
                            tw = 0
                        if align == "center":
                            tx = x0 + ((x1 - x0) - tw) // 2
                        elif align == "right":
                            tx = x1 - tw
                        else:
                            tx = x0
                        if tracking:
                            for i, char in enumerate(line):
                                offset = draw.textlength(line[:i], font=fnt) + i * tracking
                                draw.text((tx + offset, ty), char, font=fnt, fill=colour)
                        else:
                            draw.text((tx, ty), line, font=fnt, fill=colour)
                        ty += lh
                    continue

            target = os.path.join(dest, f"slide_{idx:03d}.png")
            img.save(target, "PNG")
            if os.path.isfile(target):
                images.append(target)

        return RenderResult(
            tier=TIER_PREVIEW, images=images, ok=bool(images),
            seconds=time.time() - started, available=True,
            width=px_w, height=px_h,
            note=("geometric preview drawn from PPTXer's own shape records — "
                  "composition and collisions are truthful; exact glyph "
                  "positions are approximate because PowerPoint's text engine "
                  "is not being used"),
        )
    except Exception as exc:                                      # noqa: BLE001
        return RenderResult(tier=TIER_PREVIEW, ok=False, available=True,
                            images=images, seconds=time.time() - started,
                            error=f"the preview render failed: {exc}")


# ─────────────────────────────────────────────────────────────────────────────
# The ladder
# ─────────────────────────────────────────────────────────────────────────────

def render_slides(pptx_path, out_dir=None, width=1600, prefer="auto",
                  slide_specs=None, slide_size=None, timeout=180) -> dict:
    """Render the deck with the best tier available. Returns the full story.

    `prefer` ∈ auto | powerpoint | libreoffice | preview | none.
    'auto' walks the ladder top-down and stops at the first tier that WORKS.

    The return value always carries `attempts`, so a caller can say exactly
    which tiers ran, which were unavailable, and which failed — and never has
    to pretend an unavailable tier was a clean bill of health.
    """
    pref = (prefer or "auto").strip().lower()
    attempts = []

    if pref == "none":
        return {"ok": False, "tier": "", "images": [], "attempts": [],
                "note": "rendering was disabled by configuration",
                "ground_truth": False}

    order = []
    if pref in ("auto", "powerpoint"):
        order.append(TIER_POWERPOINT)
    if pref in ("auto", "libreoffice"):
        order.append(TIER_LIBREOFFICE)
    if pref in ("auto", "preview"):
        order.append(TIER_PREVIEW)
    if not order:
        order = [TIER_PREVIEW]

    for tier in order:
        if tier == TIER_POWERPOINT:
            res = render_with_powerpoint(pptx_path, out_dir, width, timeout)
        elif tier == TIER_LIBREOFFICE:
            res = render_with_libreoffice(pptx_path, out_dir, width, timeout)
        else:
            sw, sh = (slide_size or (12192000, 6858000))
            res = render_preview(slide_specs or [], out_dir, width, sw, sh)

        attempts.append(res.as_dict())
        if res.ok:
            return {
                "ok": True, "tier": res.tier, "images": res.images,
                "count": res.count, "seconds": round(res.seconds, 2),
                "attempts": attempts, "note": res.note,
                "width": res.width, "height": res.height,
                # Only PowerPoint settles what PowerPoint draws. Everything else
                # is an informed second opinion, and the audit must know which
                # it is holding.
                "ground_truth": res.is_ground_truth,
                "text_bounds": res.text_bounds,
            }

    return {
        "ok": False, "tier": "", "images": [], "count": 0,
        "attempts": attempts, "ground_truth": False,
        "note": ("no renderer produced images — the geometric audit still ran "
                 "and is the authority on overlaps and off-slide content"),
    }
