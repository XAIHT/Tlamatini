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
def _shared_limit(own_value, entry, default):
    """Seconds a program may run.

    The agent's own setting wins. Without one, the general entry in Tlamatini's
    main config.json decides. ``default`` is used when neither holds a number.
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
    for value in values:
        if value is None or isinstance(value, bool):
            continue
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(seconds) and seconds > 0:
            return min(seconds, 604800.0)
    return float(default)


def _stop_tree(process):
    """Stop a program and every program it started. Never raises."""
    import time
    known = {}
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
            children = {}
            for pid, parent in parents().items():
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
            if attempt and not found:
                break
            # Parents first: a stopped script must not leave its wrapper running.
            for victim in ([] if attempt else [process]) + found:
                try:
                    victim.kill()
                except Exception:
                    pass
            time.sleep(0.02)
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


def _run_bounded(cmd, timeout=None, input=None, capture_output=False, check=False, **options):
    """``subprocess.run`` that really stops the whole program at the time limit."""
    if input is not None:
        options['stdin'] = subprocess.PIPE
    if capture_output:
        options['stdout'] = subprocess.PIPE
        options['stderr'] = subprocess.PIPE
    started = __import__('time').time()
    process = subprocess.Popen(cmd, **options)
    process._tlm_started = started
    try:
        output, errors = process.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired as expired:
        _stop_tree(process)
        output, errors = expired.output, expired.stderr
        try:
            output, errors = process.communicate(timeout=5)
        except Exception:
            pass
        raise subprocess.TimeoutExpired(cmd, timeout, output=output, stderr=errors) from None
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
