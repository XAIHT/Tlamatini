# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler to prevent "forrtl: error (200)"
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import time
import yaml
import logging
import subprocess

# -- conhost.exe orphan guard ------------------------------------------
# When Tlamatini's runtime launches us with DETACHED_PROCESS we have no
# console attached. Any child we Popen WITHOUT CREATE_NO_WINDOW makes
# Windows allocate a fresh console (and a companion conhost.exe) for the
# child -- which lingers as an orphan bearing the Tlamatini icon if we
# exit before the child detaches. Default every Popen to
# CREATE_NO_WINDOW unless the caller explicitly asked for a console
# (CREATE_NEW_CONSOLE) or detached the child themselves.
if os.name == 'nt' and not getattr(subprocess, '_conhost_guard_applied', False):
    _CHG_NO_WINDOW = subprocess.CREATE_NO_WINDOW
    _CHG_RESPECT = (
        _CHG_NO_WINDOW
        | getattr(subprocess, 'CREATE_NEW_CONSOLE', 0)
        | getattr(subprocess, 'DETACHED_PROCESS', 0)
    )
    _chg_orig_init = subprocess.Popen.__init__
    def _chg_guarded_init(self, *args, **kwargs):
        cf = kwargs.get('creationflags', 0) or 0
        if not (cf & _CHG_RESPECT):
            kwargs['creationflags'] = cf | _CHG_NO_WINDOW
        return _chg_orig_init(self, *args, **kwargs)
    subprocess.Popen.__init__ = _chg_guarded_init
    subprocess._conhost_guard_applied = True
import shlex
from typing import TypedDict, Literal, List, Any
from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, START, END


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

try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
except Exception as e:
    sys.stderr.write(f"Critical Error: Failed to set working directory to {os.path.dirname(os.path.abspath(__file__))}: {e}\n")

# Use directory name for log file (e.g., monitor_netstat_1 -> monitor_netstat_1.log)
CURRENT_DIR_NAME = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE_PATH = f"{CURRENT_DIR_NAME}.log"

# Reanimation detection: AGENT_REANIMATED=1 means resume from pause
_IS_REANIMATED = os.environ.get('AGENT_REANIMATED') == '1'
if not _IS_REANIMATED:
    open(LOG_FILE_PATH, 'w').close()
logging.basicConfig(
    filename=LOG_FILE_PATH,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def _load_config_file(path="config.yaml"):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logging.error("❌ Error: config.yaml not found.")
        sys.exit(1)


def load_config(*args, **kwargs):
    """Apply Config -> Models choices while retaining explicit agent overrides."""
    import importlib.util as _model_import
    from pathlib import Path as _ModelPath
    config = _load_config_file(*args, **kwargs)
    here = _ModelPath(__file__).resolve()
    candidates = [here.parent / 'model_settings.py']
    candidates += [p / 'model_settings.py' for p in here.parents if p.name == 'agents']
    for shared in candidates:
        if shared.is_file():
            spec = _model_import.spec_from_file_location('tlamatini_model_settings', shared)
            module = _model_import.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module.resolve_agent_models('monitor_netstat', config, agent_file=__file__)
    return config

CONFIG = load_config()

def run_netstat_command() -> str:
    """
    Executes 'netstat -an' and returns the output.
    """
    command = "netstat -an"
    try:
        # Simple execution for windows/linux generic
        # Utilizing shell=False with split command is safer but netstat is simple
        if sys.platform == "win32":
            # On Windows, netstat is straightforward
            result = _run_bounded(command, capture_output=True, text=True, shell=False,
                                  timeout=_shared_limit(None, 'quick_task_timeout_seconds', 300))
        else:
            # On Unix-like
            result = _run_bounded(shlex.split(command), capture_output=True, text=True,
                                  timeout=_shared_limit(None, 'quick_task_timeout_seconds', 300))
            
        if result.returncode != 0:
            return f"Error: Command '{command}' failed with return code {result.returncode}. Output: {result.stderr}"
        else:
            return result.stdout
    except Exception as e:
        return f"Error executing command '{command}': {e}"

@tool
def execute_netstat() -> str:
    """
    Execute a 'netstat -an' command to check active ports and connections.
    """
    return "run_netstat"

class NetstatMonitorState(TypedDict):
    messages: List[Any]
    loop_count: int

def agent_node(state: NetstatMonitorState):
    """
    The Brain: Analyzes netstat content.
    """
    loop_n = state.get('loop_count', 1)
    
    logging.info(f"\n\n--- 🤖 AGENT THINKING (Loop {loop_n}) ---")
    
    llm = ChatOllama(
        base_url=CONFIG['llm']['base_url'],
        model=CONFIG['llm']['model'],
        temperature=CONFIG['llm']['temperature']
    )
    llm_with_tools = llm.bind_tools([execute_netstat])
    
    # Format system prompt
    sys_msg = SystemMessage(content=CONFIG['system_prompt'].format(
        port=CONFIG['target']['port'],
        keywords=CONFIG['target'].get('keywords', 'ESTABLISHED'),
        outcome_word=CONFIG['target'].get('outcome_word', 'PORT_FOUND')
    ))
    
    incoming_messages = state.get('messages', [])
    last_msg = incoming_messages[-1] if incoming_messages else None
    messages_to_send = [sys_msg]
    if last_msg:
        messages_to_send.append(last_msg)

    response = llm_with_tools.invoke(messages_to_send)
    logging.info(f"\n[AGENT RESPONSE]: {response.content}")
    return {
        "messages": [response], 
        "loop_count": loop_n + 1
    }

def tool_node(state: NetstatMonitorState):
    """
    The Executor: Handles netstat execution.
    """
    last_message = state['messages'][-1]
    
    if last_message.tool_calls:
        logging.info("\n--- 🛠️ EXECUTING NETSTAT ---")
        tool_call = last_message.tool_calls[0]
        
        # Execute actual logic
        full_output = run_netstat_command()
        
        # Filter output to prevent context overflow (fix for blocking issue)
        target_port = str(CONFIG['target']['port'])
        lines = full_output.splitlines()
        
        # Keep headers (usually first 4 lines in Windows/Linux netstat) and matching lines
        filtered_lines = [line for line in lines if target_port in line]
        
        if not filtered_lines:
            netstat_output = f"No active connections found for port {target_port}."
        else:
            # Add a header for context if matches found
            netstat_output = f"Netstat entries for port {target_port}:\n" + "\n".join(filtered_lines)
            
        logging.info(f"📄 Netstat executed. Filtered Output length: {len(netstat_output)} chars (Original: {len(full_output)}).")

        tool_message = ToolMessage(
            tool_call_id=tool_call['id'],
            name=tool_call['name'],
            content=netstat_output
        )
        
        interval = CONFIG['target']['poll_interval']
        logging.info(f"⏳ Sleeping {interval}s ...")
        time.sleep(interval)
        
        return {
            "messages": [tool_message]
        }
    
    return {"messages": []}

def refresh_loop_node(state: NetstatMonitorState):
    """
    Injects a trigger to keep the loop going if no target found yet.
    """
    logging.info("\n--- 🔄 REFRESHING LOOP ---")
    return {"messages": [HumanMessage(content="Check netstat again for the target port.")]}

def router(state: NetstatMonitorState) -> Literal["tools", "evaluate", "__end__"]:
    last_message = state['messages'][-1]
    
    if last_message.tool_calls:
        return "tools"
    
    content = last_message.content.strip().upper()
    outcome_word = CONFIG['target'].get('outcome_word', 'PORT_FOUND').upper()
    
    if outcome_word in content:
        logging.critical("\n🚨🚨🚨 PORT EVENT DETECTED 🚨🚨🚨")
        logging.info(f"Analysis: {last_message.content}")
        return "__end__"
    
    return "evaluate"

workflow = StateGraph(NetstatMonitorState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", tool_node)
workflow.add_node("refresh", refresh_loop_node)
workflow.add_edge(START, "agent")
workflow.add_conditional_edges(
    "agent",
    router,
    {
        "tools": "tools",
        "evaluate": "refresh", 
        "__end__": END
    }
)
workflow.add_edge("tools", "agent")
workflow.add_edge("refresh", "agent")
app = workflow.compile()

PID_FILE = "agent.pid"

def write_pid_file():
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except Exception as e:
        logging.error(f"❌ Failed to write PID file: {e}")

def remove_pid_file():
    for attempt in range(5):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
            return
        except PermissionError:
            time.sleep(0.1)
        except Exception as e:
            logging.error(f"❌ Failed to remove PID file: {e}")
            return

if __name__ == "__main__":
    logging.info("🔥 NETSTAT MONITOR STARTED")
    logging.info("----------------------------------------------------------------")
    
    # Write PID file immediately
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)
    
    port = CONFIG['target']['port']
    initial_state = {
        "messages": [HumanMessage(content=f"Start monitoring for port {port}.")],
        "loop_count": 1
    }
    rec_limit = CONFIG['target'].get('recursion_limit', 1000)
    run_config = {"recursion_limit": rec_limit}
    
    try:
        app.invoke(initial_state, config=run_config)
    except Exception as e:
        logging.error(f"\n❌ PROGRAM STOPPED: {e}")
    finally:
        # Keep LED green for 400ms for visual feedback
        time.sleep(0.4)
        remove_pid_file()
