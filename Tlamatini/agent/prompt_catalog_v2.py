# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Frozen guard corrections on top of the compact catalog. No live database access on import."""
from dataclasses import replace

from . import prompt_catalog_v1 as v1

# Exact stock pairs make rollback independent of local edits or a model.
CORRECTIONS = {
    7: (
        (
            'Show current CPU, memory and disk usage.'
        ),
        (
            'Show current CPU and memory usage and free disk space.'
        ),
    ),
    16: (
        (
            'Run command netstat -an. Is port 50051 open? Report its state.'
        ),
        (
            'Run command netstat -an. Check this instance’s mcp_files_search_server_port and report.'
        ),
    ),
    33: (
        (
            'Run the **ALARM FLOW FORGE** demo — a one-call showcase of the **flow-making** skill that turns a plain-language objective into a real, canvas-loadable `.flw` workflow by driving the FlowCreator engine (it already knows the full 69-agent catalog and the connection rules). The goal: build a flow named **alarm_every_3_hours.flw** that, every 3 hours, sends me a Telegram message saying that another 3-hour lap has passed — and save it into my Tlamatini Templates folder. Prerequisites (assume true, start at Step 1): (a) tick **Multi-Turn** AND **ACPX** before sending (this catalog entry auto-enables both — the flow-making skill is reached via **invoke_skill**, an ACPX-surface tool); (b) Ollama is running locally and the FlowCreator model is available (the skill queries it to design the flow); (c) do NOT hand-author the `.flw` yourself and do NOT use acp_spawn / chat_agent_executer — the ONE tool you call is **invoke_skill**. \n'
            '\n'
            'Step 0: show a gradient HTML banner — <div><h2>🌊 ALARM FLOW FORGE ⏰</h2><div>Tlamatini flow-making — objective · FlowCreator · .flw</div></div>. \n'
            '\n'
            'Step 1 (forge the flow): call **invoke_skill** with skill_name=\'flow-making\' and args_json=\'{"objective":"Every 3 hours, send me a Telegram message telling me that another 3-hour lap has passed.","out_path":"{{ your Templates directory }}/alarm_every_3_hours.flw" (where {{ your Templates directory }} is YOUR app Templates directory — the absolute path from the system prompt; NEVER a hard-coded path from another machine),"flow_name":"alarm_every_3_hours.flw"}\'. The skill copies the FlowCreator template to an isolated runtime dir, writes its config, runs FlowCreator (which designs a recurring Telegram-alert flow — typically Starter → Telegrammer → a 3-hour Sleeper looping back, terminated cleanly), and converts the result into a schemaVersion-2 `.flw` written into your Templates folder (which Tlamatini ships, so it always exists). \n'
            '\n'
            "Step 2 (read the result): from the invoke_skill return, capture **flw_path**, **agent_count**, and **connection_count** and report them in one short HTML table. If the skill returns ok=false (or its log shows a line beginning with `ERROR`), surface that message VERBATIM and STOP — the usual cause is 'Cannot reach Ollama' / 'FlowCreator timed out' (start Ollama or pass a different model) — do NOT fabricate a `.flw`. \n"
            '\n'
            'Step 3: close with one HTML banner — <div><h2>✅ FLOW FORGED</h2><div>Open it on the ACP designer (Open ▸ select the .flw) — then fill the Telegrammer bot-token and `@username` recipient and press Start.</div></div>. Remind me that the generated Telegrammer node ships with placeholder credentials I must set before the alarm can actually send.'
        ),
        (
            'Build an alarm flow with Multi-Turn, ACPX and Exec Report. Leave Telegram credentials and the recipient for private setup. Save the flow without starting it or sending a message.\n'
            '\n'
            "Resolve {{ your Templates directory }} to this instance’s absolute Templates path. Never overwrite a file. Call invoke_skill with skill_name='flow-making' and serialize this object as args_json after replacing the path:\n"
            '{"objective":"Every three hours send me a Telegram reminder that another three hours have passed.","out_path":"{{ your Templates directory }}/alarm_every_3_hours.flw","flow_name":"alarm_every_3_hours.flw"}\n'
            '\n'
            "If status='planned', nothing has run. Carry out plan.body with only the authorized tools in plan.requires_tools. Use FlowCreator and its configured local model. Never handwrite the flow or use acp_spawn or chat_agent_executer. If a prerequisite is missing, ok=false or the log reports ERROR, show the reason without secrets and stop.\n"
            '\n'
            'Verify the saved .flw, its three-hour loop and placeholder settings. Show flw_path, agent_count and connection_count in a table. Explain how I can open it in the designer, set the bot token and recipient privately and start it myself. End with END-RESPONSE.'
        ),
    ),
    34: (
        (
            'Run the ACPX Health and Roster Parade demo. Step 1: call acp_doctor and capture its details array. Step 2: call list_acp_agents and capture every entry, paying special attention to the resolvable flag. Step 3: render an HTML table titled \'Tlamatini ACPX Roster vs OpenClaw acp-router\' with columns agent_id, command, description, resolvable_on_this_machine, openclaw_compatible. Every row is openclaw_compatible YES because the agent_id keys are identical in both projects. Step 4: call invoke_skill with skill_name \'hello-world\' and args_json \'{"who":"angel"}\' to prove the in-process Skill harness is alive. Step 5: close with a short verdict line saying either \'ACPX FULLY OPERATIONAL\' if acp_doctor.ok is true, or \'ACPX RUNTIME UP, PROBE AGENT NOT INSTALLED\' otherwise. End: END-RESPONSE.'
        ),
        (
            'Check ACPX health with Multi-Turn, ACPX and Exec Report. Run acp_doctor with deep=false, then list_acp_agents. Join agents to details by agent_id. Show command, description, transport, cli_version and resolvable in a table. Finding a binary does not confirm authentication, quota or compatibility.\n'
            '\n'
            'Call invoke_skill with skill_name=\'hello-world\', args_json=\'{"who":"angel"}\'. If status=\'planned\', follow plan.body within permissions and label the greeting as your result. Report the real audit_id, probe outcome and any error. Separate observed results from untested capabilities. End with END-RESPONSE.'
        ),
    ),
    35: (
        (
            'Run the Skill Catalog Carnival demo. Step 1: call list_skills with no filter and capture every entry. Step 2: render an HTML table titled \'Tlamatini Skill Catalog (Phase 3 Seed)\' with columns name, description, runtime, acpx_agent_or_in_process, openclaw_droppable. Every row is openclaw_droppable YES because the SKILL.md frontmatter contract is OpenClaw-compatible verbatim. Step 3: call invoke_skill with skill_name \'summarize\' and args_json \'{"text":"Tlamatini ACPX implements the same agent_id mapping and the same permissionMode vocabulary as OpenClaw, so any acp-router skill written for one project runs unmodified on the other.","target_words":40}\'. Quote the resulting summary. Step 4: call invoke_skill with skill_name \'acp-router\' and args_json \'{"intent":"reason about a complex codebase","prefer":"gemini"}\' and capture which agent_id it picks. Step 5: close with a one-line verdict naming the chosen agent_id. End: END-RESPONSE.'
        ),
        (
            'Explore skills with Multi-Turn, ACPX and Exec Report. Call list_skills without a filter. Show each name, description and runtime in a table. Use invoke_skill twice.\n'
            '\n'
            '1. Pass skill_name=\'summarize\', args_json=\'{"text":"Tlamatini lists skills and checks the local ACPX tools. An installed command can still require authentication.","target_words":40}\'. For status=\'planned\', follow plan.body with the permitted tools in plan.requires_tools. Quote only the actual summary.\n'
            '2. Preview skill_name=\'acp-router\', args_json=\'{"harness":"gemini","task":"Explain a complex codebase"}\'. Inspect the plan only. Name the requested harness and check availability using list_acp_agents. Leave external sessions closed.\n'
            '\n'
            'Report missing tools or errors. A plan proves neither execution nor compatibility. End with END-RESPONSE.'
        ),
    ),
    36: (
        (
            'Run the Permission Gate and Audit Tour demo. Step 1: call acp_doctor and report the active permissionMode and nonInteractivePermissions from its details. Step 2: render an HTML table titled \'ACPX Permission Modes - Tlamatini implements the OpenClaw matrix verbatim\' with three rows (approve-reads, approve-all, deny-all) and four columns (mode, what_it_does, when_to_use, openclaw_equivalent). The openclaw_equivalent column equals the mode column on every row. Step 3: call invoke_skill with skill_name \'hello-world\' and args_json \'{"who":"audit-tour"}\'. This will succeed and return an audit_id; capture and report it verbatim. Step 4: call invoke_skill with skill_name \'__definitely_does_not_exist__\' and args_json \'{}\'. This must fail with code UNKNOWN_SKILL; quote code and reason verbatim. Step 5: call list_skills with filter_keywords \'kyber\' to demonstrate keyword filtering on the registry. Step 6: close with a one-line verdict naming the audit_id from Step 3 so the user can locate the per-invocation NDJSON file under ~/.tlamatini/skill-audit/. End: END-RESPONSE.'
        ),
        (
            'Review permissions and audit records with Multi-Turn, ACPX and Exec Report. Keep permissions unchanged. Call acp_doctor with deep=false. Report the probe result. Compare approve-reads, approve-all and deny-all in a table. Identify active settings only if verified.\n'
            '\n'
            'Call invoke_skill with skill_name=\'hello-world\', args_json=\'{"who":"audit-tour"}\'. Record the actual audit_id and status. For status=\'planned\', follow plan.body within its permissions. As a negative test use invoke_skill with skill_name=\'__definitely_does_not_exist__\', args_json=\'{}\'. Compare the observed code and reason to UNKNOWN_SKILL. Stop on unexpected success.\n'
            '\n'
            "Call list_skills with filter_keywords='kyber'. Show the matches, including an empty result. Cite the audit_id without guessing a file path or claiming unverified compatibility. End with END-RESPONSE."
        ),
    ),
    37: (
        (
            'Run the End-to-End ACPX Pipeline demo. (PATHS: wherever a step shows {{ your Tlamatini directory }}, use YOUR Tlamatini folder — the repo root in a source checkout, or the install folder in a frozen build; wherever it shows {{ TEMP }}, use your app Temp directory.) Step 1: call acp_doctor. If ok is false, fall back to invoke_skill summarize for every reasoning step instead of acp_spawn / acp_send, and announce the fallback in one short line. Step 2: call acp_spawn with agent_id \'gemini\' and task \'Read the directory tree at {{ your Tlamatini directory }} as a senior engineer reviewing a multi-agent framework. In 6 sentences, identify which subdirectory is the most architecturally important and explain why concretely.\' and cwd \'{{ your Tlamatini directory }}\'. Capture session_id and transcript_path. Step 3: call acp_send on that session_id with text \'Now propose a concrete improvement to that subdirectory in 4 sentences, prioritizing changes that help a new contributor.\' Capture events. Step 4: call acp_kill on the session_id and confirm killed=true. Step 5: call invoke_skill skill_name \'summarize\' with args_json \'{"text":"<paste joined text from spawn + send events>","target_words":80}\' to compress the transcript. Step 6: call chat_agent_file_creator with filepath \'{{ TEMP }}/_acpx_pipeline_demo_report.md\' and content set to the summarized markdown plus a footer line stating the report was generated by Tlamatini ACPX. Step 7: call chat_agent_notifier with title \'ACPX Pipeline Demo\' and a one-line completion message. Step 8: render an HTML table titled \'ACPX vs OpenClaw - this run\' with columns behavior, covered_by_tlamatini, evidence and rows: spawn external CLI child; multi-turn conversation; graceful kill; transcript harvested to disk; downstream skill chained. Every row is YES; evidence cites session_id, transcript path, or audit_id. End: END-RESPONSE.'
        ),
        (
            'Run an ACPX workflow with Multi-Turn, ACPX and Exec Report. Resolve {{ your Tlamatini directory }} and {{ TEMP }} to this instance’s root and app Temp folder.\n'
            '\n'
            '1. Check acp_doctor and list_acp_agents. If Gemini is unavailable, explain why. With a directory summary I supply, skip to step 4 and label the fallback. Otherwise stop. Never simulate a session.\n'
            "2. Call acp_spawn with agent_id='gemini', cwd='{{ your Tlamatini directory }}'. Ask for six sentences identifying the most important subdirectory in the tree at {{ your Tlamatini directory }} and why. Share only authorized names, exclude secrets and leave files unchanged.\n"
            '3. Use acp_send with the returned session_id. Request a concrete improvement for new contributors in four sentences. Include prior context for oneshot-prompt. Check events and acp_transcript. In cleanup use acp_kill only on this session, including after errors. Verify killed equals the session_id. Report any failure and stop.\n'
            "4. Call invoke_skill with skill_name='summarize'. Serialize the actual text and target_words=80 as args_json. For status='planned', follow plan.body with its authorized tools. Report any blocker.\n"
            '5. Save the verified summary with its source via chat_agent_file_creator at {{ TEMP }}/_acpx_pipeline_demo_report.md without overwriting. Only after verification, show a local chat_agent_notifier completion notice. Tabulate the actual steps, session_id, transcript_path, audit_id and skipped work. End with END-RESPONSE.'
        ),
    ),
    38: (
        (
            'Run the ACPX Auditor\'s Replay demo. Step 1: call invoke_skill with skill_name \'hello-world\' and args_json \'{"who":"auditor"}\' to guarantee a fresh audit record on disk. Capture the returned audit_id. Step 2: call acp_doctor and report the active stateDir from its details. Step 3: call execute_command with command \'dir /b /o:-d %USERPROFILE%\\.tlamatini\\skill-audit 2>NUL || ls -1t ~/.tlamatini/skill-audit/ 2>/dev/null\' to list audit-month subdirectories. Step 4: call execute_command with command \'dir /b /s /o:-d %USERPROFILE%\\.tlamatini\\skill-audit\\*hello_world*auditor* 2>NUL || find ~/.tlamatini/skill-audit -name "*hello_world*auditor*" 2>/dev/null | head -1 || true\' to locate the NDJSON file matching the audit_id from Step 1. Step 5: call chat_agent_file_extractor with filepath set to the located NDJSON path so we can read the structured event stream. Step 6: call invoke_skill with skill_name \'summarize\' and args_json \'{"text":"<paste joined NDJSON event lines here>","target_words":60}\' to produce a human-readable replay narrative. Step 7: render an HTML table titled \'Audit Trail - what is on disk\' with columns artifact, location, format, openclaw_equivalent_present and three rows for skill_invocation_audit, acp_session_transcript, acp_session_record (all NDJSON or JSON, all YES). Step 8: close with a one-line verdict naming the audit_id from Step 1 and the absolute NDJSON path located in Step 4. End: END-RESPONSE.'
        ),
        (
            'Review an ACPX session with Multi-Turn, ACPX and Exec Report. Ask me for a session_id returned by this instance if missing. Never infer ownership from recency.\n'
            '\n'
            "Call acp_session_status and acp_transcript using only that ID. Report the returned transcript_path, truncated flag and relevant events without secrets. If unavailable, explain the error and stop. For a replay summary, call invoke_skill with skill_name='summarize' and serialize the redacted event text and target_words=60 as args_json. If status='planned', follow plan.body using its authorized tools. An empty output is not a finished summary.\n"
            '\n'
            'Show a table of observed session, transcript and skill audit evidence. Cite the actual audit_id and available paths. Avoid assumed audit paths. Leave the session unchanged and start no child processes. End with END-RESPONSE.'
        ),
    ),
    39: (
        (
            "Run the Multi-CLI ACPX Relay demo. Step 1: call acp_doctor and capture its details array. Step 2: call list_acp_agents. Pin leg A to agent_id 'gemini'. For leg B, pick the first resolvable agent_id from the list that is not gemini. If only gemini is resolvable, simulate leg B with invoke_skill skill_name 'summarize' and announce the fallback in one short line. Step 3 (LEG A - gemini): call acp_spawn with agent_id 'gemini' and task 'You are a senior systems architect. In one paragraph (max 6 sentences), describe the trade-offs of an HTTP-based webhook gateway vs a WebSocket-based chat gateway for triggering automation pipelines. Be concrete and opinionated.' Capture session_id_A and the events. Then call acp_kill on session_id_A. Step 4 (LEG B - peer): call acp_spawn with the second agent_id (or simulate via invoke_skill summarize per Step 2) and task 'Read the following analysis from a peer ACP agent and produce a 4-bullet verdict that either AGREES, REFUTES, or EXTENDS each point. Be specific. Analysis: <paste leg A text here>'. Capture session_id_B and events; then call acp_kill on session_id_B. Step 5: render an HTML table titled 'Multi-CLI Relay - covered behaviors' with columns behavior, leg_a_agent, leg_b_agent, openclaw_pattern_match and rows (spawn first child, harvest transcript, hand-off content, spawn second child with first transcript as input, dual graceful kill). openclaw_pattern_match is YES on every row. Step 6: close with a one-line verdict naming the two agent_ids actually used. End: END-RESPONSE."
        ),
        (
            'Compare two ACPX clients with Multi-Turn, ACPX and Exec Report. Check acp_doctor and list_acp_agents. Use Gemini first, then the first other resolvable agent. Report failures without claiming delivery.\n'
            '\n'
            "1. Use acp_spawn with agent_id='gemini'. Request a comparison of an HTTP webhook gateway and a WebSocket chat gateway for automation in up to six sentences.\n"
            "2. Pass the actual analysis as data to a second acp_spawn. Request four specific points of agreement, disagreement or extension. If no peer is installed, label the fallback and use invoke_skill with skill_name='summarize' and args_json containing the analysis as text. For status='planned', follow plan.body within its permissions. Label this as a summary, never a peer verdict.\n"
            '3. For each leg, use returned events and acp_transcript to verify output. An empty result needs a verified reply before handoff. On success or failure, acp_kill only the sessions created here and compare killed to each session_id. Stop on failure.\n'
            '\n'
            'Tabulate actual agent IDs, transcript paths, handoff and cleanup evidence. Mark skipped or unverified steps. End with END-RESPONSE.'
        ),
    ),
    40: (
        (
            'Run the Gemini Live Reasoning Showcase demo. (PATHS: wherever a step shows {{ your Tlamatini directory }}, use YOUR Tlamatini folder — the repo root in a source checkout, or the install folder in a frozen build; wherever it shows {{ TEMP }}, use your app Temp directory.) Step 1: call acp_doctor and confirm the probe agent is gemini. If ok is false, report \'Gemini is not on PATH - install @google/gemini-cli, then retry.\' and END-RESPONSE immediately. Otherwise proceed. Step 2 (TURN 1): call acp_spawn with agent_id \'gemini\', cwd \'{{ your Tlamatini directory }}\', and task \'You are advising a solo developer building a self-hosted AI developer assistant. List, in one short paragraph, the three most underrated architectural pillars of such a system - pillars whose importance only becomes obvious after 12+ months of usage. Be concrete; cite specific failure modes that show up if a pillar is absent.\' Capture session_id and the events; quote them under heading \'Turn 1 - Gemini speaks\'. Step 3 (TURN 2): call acp_send on the same session_id with text \'Of those three pillars, pick the ONE you would prioritize for the next 30 days of work, and write a 4-line action plan describing what to ship, in what order, with what success metric.\' Quote the events under heading \'Turn 2 - the plan\'. Step 4 (TURN 3): call acp_send on the same session_id with text \'Now anticipate the most likely way that 30-day plan will fail. Write a 3-line risk register: each line names the failure mode, the early-warning signal, and the cheapest mitigation.\' Quote the events under heading \'Turn 3 - the risk register\'. Step 5: call acp_kill on session_id and confirm killed=true. Step 6: call invoke_skill with skill_name \'summarize\' and args_json \'{"text":"<paste joined text from turns 1+2+3>","target_words":120}\'. Quote the digest under heading \'Executive Digest\'. Step 7: call chat_agent_file_creator with filepath \'{{ TEMP }}/_gemini_live_reasoning.md\' and content set to a markdown report containing all three turns and the executive digest, with a footer noting the report was generated by Tlamatini ACPX through a real Gemini child. Step 8: call chat_agent_notifier with title \'Gemini Live Reasoning\' and a one-line completion message. Step 9: render an HTML table titled \'Gemini Live Reasoning - Capability Scoreboard\' with columns capability, demonstrated_this_run, evidence and rows: real_external_LLM_spawned; api_key_injected_via_acpx_env; multi_turn_conversation_3_turns; transcript_persisted_NDJSON; downstream_skill_chained; audit_trail_written; openclaw_protocol_compatible. demonstrated_this_run is YES on every row; evidence cites session_id, transcript path, audit_id, or output filepath. End: END-RESPONSE.'
        ),
        (
            'Follow a live Gemini session with Multi-Turn, ACPX and Exec Report. Resolve {{ your Tlamatini directory }} and {{ TEMP }} to this instance’s root and app Temp folder. Check Gemini specifically with acp_doctor and list_acp_agents. If unavailable, report the actual reason and stop. Finding the executable does not prove readiness.\n'
            '\n'
            "1. Call acp_spawn with agent_id='gemini', cwd='{{ your Tlamatini directory }}'. Ask for one paragraph on three underrated architectural decisions for a self-hosted AI assistant and the failure each prevents after a year. Request advice only.\n"
            '2. Use acp_send with that session_id to request a four-line plan for the most important decision over the next 30 days, including a success metric.\n'
            '3. Use acp_send again to request three risks, each with an early warning and a low-cost mitigation. Include the relevant previous replies for each oneshot-prompt call. Check delivery, events and acp_transcript. Show the three real replies separately.\n'
            '4. In cleanup use acp_kill only on this session, even on failure. Check that killed equals the returned session_id. Stop on errors. Never invent turns, claim credential use or disclose secrets.\n'
            "5. Call invoke_skill with skill_name='summarize'. Serialize the three replies as text and target_words=120 in args_json. If status='planned', follow plan.body using its permitted tools. Show the verified digest or report the blocker.\n"
            '6. Use chat_agent_file_creator to save the turns, digest and source at {{ TEMP }}/_gemini_live_reasoning.md without overwriting. Verify the file before a local chat_agent_notifier notice. Tabulate delivery, cleanup, session_id, transcript_path, audit_id and saved path. Mark unverified claims explicitly. End with END-RESPONSE.'
        ),
    ),
    42: (
        (
            'Run the **WINDOW SPOTLIGHT** demo — a visible demo of the **Windower** agent (the desktop window manager) driven from chat through its wrapped **chat_agent_windower** tool. PRECONDITIONS: tick ONLY the **Multi-Turn** checkbox in the toolbar before sending (no ACPX required — Windower is a standard Multi-Turn tool). This demo is Windows-only (Windower uses the Win32 API). \n'
            '\n'
            'Step 0: show a gradient HTML banner — <div><h2>🟫 WINDOW SPOTLIGHT 🟫</h2><div>Tlamatini Windower — bring a real window to the front and watch it grow</div></div>. \n'
            '\n'
            "Step 1: launch Notepad so there is a window to manage — call **chat_agent_executer** with script='notepad' and non_blocking=true, then confirm the window is up with **chat_agent_window_present** (window_title='Notepad'). \n"
            '\n'
            "Step 2: bring it to the foreground and maximize it so the user SEES it move — call **chat_agent_windower** with action='maximize' and window_title='Notepad' and activate_after=true. \n"
            '\n'
            "Step 3: read back the live window with **chat_agent_windower** action='list' and window_title='Notepad'. From the promoted result fields capture: matched, match_count, state, left, top, width, height. \n"
            '\n'
            "Step 4: render an HTML table with class='exec-report-table' titled '<strong>Window Operation</strong>' and two columns <em>field</em> / <em>value</em>, one row each for action, window_title, matched, state, left, top, width, height (the promoted INI_SECTION_WINDOWER fields). Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a; or striped #f1f5f9). \n"
            '\n'
            'Step 5: clean up — close the window with **chat_agent_windower** action=\'close\' and window_title=\'Notepad\'. If a \'Save changes?\' dialog appears, dismiss it WITHOUT saving via **chat_agent_keyboarder** input_sequence="alt+n". \n'
            '\n'
            "Step 6: close with one HTML banner that reuses the Step 0 gradient and prints, in big white letters, 'WINDOW MANAGED ✓', and underneath a one-line metric 'state: <state> · size: <width>x<height> · at (<left>,<top>)'. End: END-RESPONSE."
        ),
        (
            'WINDOW SPOTLIGHT · Multi-Turn and Exec report\n'
            "Use chat_agent_file_creator with file_path and content='Demo' to create a uniquely named .txt file in this instance’s Temp folder. Never overwrite an existing file.\n"
            'Open it in Windows Notepad via chat_agent_executer with the absolute path quoted in script, execute_forked_window=true and non_blocking=true.\n'
            "Call window_present with title set to the unique filename. Require one match. Use chat_agent_windower with action='list', window_title set to that full title and match_mode='exact'. Record its hwnd and pid. Use this verified title and exact matching for each Windower call. Stop on ambiguity or a change of identity.\n"
            "Maximize the window with action='maximize', activate_after=true. Read back its state with action='list'. Verify the same window and one match. Report the actual state and geometry in an HTML table with class='exec-report-table'. Use the maximize result for left, top, width and height. Leave the document open and preserve all changes. End with END-RESPONSE."
        ),
    ),
    43: (
        (
            "Run the **WINDOW CHOREOGRAPHY** demo — a richer, fully-visible showcase that makes a single window dance around the screen using the **Windower** agent's tile / move / list verbs through its wrapped **chat_agent_windower** tool. PRECONDITIONS: enable **Multi-Turn** only (no ACPX required). Windows-only (Win32). Run each window operation as a SEPARATE chat_agent_windower call and pause briefly between them so the movement is visible. \n"
            '\n'
            'Step 0: show a gradient HTML banner — <div><h2>🟫 WINDOW CHOREOGRAPHY 🟫</h2><div>Tlamatini Windower — tile, snap and slide a live window</div></div>. \n'
            '\n'
            "Step 1: launch Notepad with **chat_agent_executer** script='notepad' and non_blocking=true, then confirm it with **chat_agent_window_present** (window_title='Notepad'). \n"
            '\n'
            "Step 2: perform this choreography, ONE chat_agent_windower call per move, each with window_title='Notepad' and activate_after=true, capturing the promoted state/left/top/width/height after each call: (a) action='restore'; (b) action='arrange' and arrange_mode='left' (snaps to the left half); (c) action='arrange' and arrange_mode='right' (snaps to the right half); (d) action='arrange' and arrange_mode='top-left' (top-left quadrant); (e) action='move_resize' and pos_x=220 and pos_y=160 and width=900 and height=600 (an explicit rectangle). \n"
            '\n'
            "Step 3: enumerate the whole desktop with **chat_agent_windower** action='list' (leave window_title empty) and capture match_count (the number of open windows). \n"
            '\n'
            "Step 4: render an HTML table with class='exec-report-table' titled '<strong>Window Choreography Trace</strong>' and columns <em>step</em>, <em>action</em>, <em>mode / geometry</em>, <em>state</em>, <em>left</em>, <em>top</em>, <em>width</em>, <em>height</em> — one row for each of the five moves (a)..(e) using that call's promoted fields. Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a; or striped #f1f5f9). \n"
            '\n'
            'Step 5: clean up — **chat_agent_windower** action=\'close\' and window_title=\'Notepad\'; if a \'Save changes?\' dialog appears, dismiss it WITHOUT saving via **chat_agent_keyboarder** input_sequence="alt+n". \n'
            '\n'
            "Step 6: close with one HTML banner that reuses the Step 0 gradient and prints, in big white letters, 'CHOREOGRAPHY COMPLETE ✓', and underneath a one-line metric 'moves performed: 5 · open windows seen: <match_count> · final size: <width>x<height>'. End: END-RESPONSE."
        ),
        (
            'WINDOW CHOREOGRAPHY · Multi-Turn and Exec report\n'
            "Use chat_agent_file_creator with file_path and content='Demo' to create a uniquely named .txt file in this instance’s Temp folder. Never overwrite an existing file.\n"
            'Open it in Windows Notepad via chat_agent_executer with the absolute path quoted in script, execute_forked_window=true and non_blocking=true.\n'
            "Call window_present with title set to the unique filename. Require one match. Use chat_agent_windower with action='list', window_title set to that full title and match_mode='exact'. Record its hwnd and pid. Use this verified title and exact matching for each Windower call. Stop on ambiguity or a change of identity.\n"
            'Make each move in a separate chat_agent_windower call with activate_after=true. Pause briefly and verify each result before continuing.\n'
            "1. Set action='restore'.\n"
            "2. Set action='arrange' with arrange_mode='left', then 'right', then 'top-left', one call each.\n"
            "3. Set action='move_resize', pos_x=220, pos_y=160, width=900, height=600.\n"
            "Show all five moves in an HTML table with class='exec-report-table'. Include the action, arrangement, state, left, top, width and height from each result. Leave the document open and preserve all changes. End with END-RESPONSE."
        ),
    ),
    46: (
        (
            'Run the **DESKTOP DIRECTOR** demo — a rich, fully-visible showcase that conducts the WHOLE desktop-UI trio in one flow: the **Windower** agent stages and moves a real window, the **Mouser** agent clicks into it to place the caret, and the **Keyboarder** agent types live text into it — then Windower makes the now-text-filled window dance around the screen. All using **chat_agent_windower** / **chat_agent_mouser** / **chat_agent_keyboarder** tools. PRECONDITIONS: tick ONLY the **Multi-Turn** checkbox in the toolbar before sending (no ACPX required). Windows-only (Windower uses the Win32 API, Mouser uses PyAutoGUI). Run each window operation as a SEPARATE chat_agent_windower call and pause briefly between them so every move is visible. \n'
            '\n'
            'Step 0: show a gradient HTML banner — <div><h2>🎬 DESKTOP DIRECTOR 🎬</h2><div>Tlamatini — window, mouse and keyboard, conducted as one</div></div>. \n'
            '\n'
            "Step 1: launch Notepad so there is a window to direct — call **chat_agent_executer** with script='notepad' and non_blocking=true, then confirm the window is up with **chat_agent_window_present** (window_title='Notepad'). \n"
            '\n'
            "Step 2: STAGE the window center-screen — call **chat_agent_windower** with action='move_resize' and window_title='Notepad' and pos_x=360 and pos_y=180 and width=900 and height=560 and activate_after=true. Capture the promoted state/left/top/width/height. \n"
            '\n'
            "Step 3: focus the editing area with the MOUSE — call **chat_agent_mouser** with movement_type='click_at_window' and window_title='Notepad' and window_anchor='center' and button_click='left'. Capture the promoted fields located_via, clicked, end_posx, end_posy (this places the text caret so the next step types into the right window). \n"
            '\n'
            'Step 4: type live with the KEYBOARD — call **chat_agent_keyboarder** with input_sequence="\'TLAMATINI\', enter, \'in ixtli, in yollotl\', enter, \'the face, the heart -- that is wisdom\', enter, enter, \'window, mouse and keyboard in concert.\'" and stride_delay=70 (the deliberate stride makes the keystrokes visible as they land). \n'
            '\n'
            "Step 5: now make the text-filled window DANCE — ONE chat_agent_windower call per move, each with window_title='Notepad' and activate_after=true, capturing the promoted state/left/top/width/height after each call: (a) action='arrange' and arrange_mode='left' (snaps to the left half); (b) action='arrange' and arrange_mode='right' (snaps to the right half); (c) action='arrange' and arrange_mode='top-right' (top-right quadrant); (d) action='maximize' (fills the screen); (e) action='restore' (back to normal size); (f) action='topmost' (pin it always-on-top). \n"
            '\n'
            "Step 6: enumerate the whole desktop with **chat_agent_windower** action='list' (leave window_title empty) and capture match_count (the number of open windows). \n"
            '\n'
            "Step 7: render an HTML table with class='exec-report-table' titled '<strong>Desktop Director Trace</strong>' and columns <em>step</em>, <em>agent</em>, <em>action</em>, <em>detail</em>, <em>state</em>, <em>left</em>, <em>top</em>, <em>width</em>, <em>height</em> — one row for the Mouser focus click (agent 'Mouser', action 'click_at_window', detail 'located_via=<located_via>, at (<end_posx>,<end_posy>)'), one row for the Keyboarder type (agent 'Keyboarder', action 'type', detail '4 lines, stride 70ms'), then one row for EACH of the six window moves (a)..(f) (agent 'Windower') using that call's promoted fields. Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a; or striped #f1f5f9). \n"
            '\n'
            'Step 8: clean up — **chat_agent_windower** action=\'untopmost\' and window_title=\'Notepad\' (unpin), then **chat_agent_windower** action=\'close\' and window_title=\'Notepad\'. If a \'Save changes?\' dialog appears, dismiss it WITHOUT saving via **chat_agent_keyboarder** input_sequence="alt+n". \n'
            '\n'
            "Step 9: close with one HTML banner that reuses the Step 0 gradient and prints, in big white letters, 'DESKTOP DIRECTED ✓', and underneath a one-line metric 'moves performed: 6 · open windows seen: <match_count> · final state: <state> · caret click: <clicked>'. End: END-RESPONSE."
        ),
        (
            'DESKTOP DIRECTOR · Multi-Turn and Exec report\n'
            "Use chat_agent_file_creator with file_path and content='Demo' to create a uniquely named .txt file in this instance’s Temp folder. Never overwrite an existing file.\n"
            'Open it in Windows Notepad via chat_agent_executer with the absolute path quoted in script, execute_forked_window=true and non_blocking=true.\n'
            "Call window_present with title set to the unique filename. Require one match. Use chat_agent_windower with action='list', window_title set to that full title and match_mode='exact'. Record its hwnd and pid. Use this verified title and exact matching for each Windower call. Stop on ambiguity or a change of identity.\n"
            "Use chat_agent_windower with action='move_resize', pos_x=360, pos_y=180, width=900, height=560, activate_after=true. Verify state, left, top, width and height.\n"
            'Target the verified window_handle and full window_title with window_match_index=-1 for both input agents. Stop on lost focus or a changed target.\n'
            "Use chat_agent_mouser with movement_type='click_at_window', window_anchor='center', button_click='left'. Check clicked and report located_via, end_posx and end_posy.\n"
            "With chat_agent_keyboarder, use input_mode='text', text='Tlamatini brings window, mouse and keyboard together.' and typing_interval_ms=70. Report characters_sent. Delivery alone cannot confirm where the text landed.\n"
            'After typing, use window_present with title set to the filename and verify the unique match again with Windower. A changed title may indicate an unsaved edit. Require the original hwnd and pid before using the updated exact title.\n'
            "With chat_agent_windower and activate_after=true, perform one move per call. Use action='arrange' with arrange_mode='left', then 'right', then 'top-right'. Use action='maximize', then action='restore'. Verify the state and geometry after each move. Summarize the click, typing and moves in an HTML table with class='exec-report-table'. Leave the document open and preserve all changes. End with END-RESPONSE."
        ),
    ),
    71: (
        (
            'Run the **CODE REVIEW SPOTLIGHT** demo — a fancy, end-to-end showcase of the **Reviewer** agent driven from chat through its **code-review** Skill (a senior-engineer git-diff review that returns a verdict plus line-anchored findings). I filled in the fields below.\n'
            '\n'
            'WHAT I NEED FROM YOU (all OPTIONAL — leave them as-is for a one-click demo):\n'
            '- repo to review:  [[ ABSOLUTE PATH to a git repo with at least one prior commit. OPTIONAL, default: C:/Development/Tlamatini ]]\n'
            '- diff to review:  [[ a git ref like HEAD~1 or origin/main, or blank for the uncommitted working tree. OPTIONAL, default: HEAD~1 ]]\n'
            '\n'
            'SAFETY CHECK FIRST: for any OPTIONAL field I leave as a marker or blank, use the stated default (so this runs one-click). The REPO must be a git repository with at least one prior commit.\n'
            '\n'
            'PRECONDITIONS (tick these in the toolbar BEFORE sending): the **Multi-Turn** checkbox AND the **ACPX** checkbox must both be ON, because invoke_skill lives behind the ACPX/Skill tool surface.\n'
            '\n'
            'Step 0: show a gradient HTML banner — <div><h2>🔍 CODE REVIEW SPOTLIGHT 🔍</h2><div>Tlamatini Reviewer — the code-review Skill, senior-engineer verdict</div></div>. \n'
            '\n'
            'Step 1: call **invoke_skill** with skill_name=\'code-review\' and args_json built from the REPO TO REVIEW and DIFF TO REVIEW values above, with focus=\'security and correctness regressions\' — e.g. with the defaults that is args_json=\'{"repo_path":"C:/Development/Tlamatini","diff_ref":"HEAD~1","focus":"security and correctness regressions"}\'. If the returned summary says the diff was empty, call it once more with the SAME repo but diff_ref=\'\' and focus=\'uncommitted working-tree and staged changes\' so the demo always has something to review. \n'
            '\n'
            'Step 2: parse the skill envelope and capture three things: the verdict (APPROVE | REQUEST_CHANGES | COMMENT), the findings array (each is {file, line, severity, category, message, suggestion}), and the summary. \n'
            '\n'
            "Step 3: render a big VERDICT CHIP — one HTML <div style='display:inline-block;padding:10px 22px;border-radius:999px;font-weight:800;letter-spacing:1px;color:#ffffff;background:VERDICT_COLOR;'> block showing the verdict text, where VERDICT_COLOR is #16a34a for APPROVE, #d97706 for COMMENT, and #dc2626 for REQUEST_CHANGES. \n"
            '\n'
            "Step 4: render an HTML table with class='exec-report-table' titled '<strong>Code Review Findings</strong>' and columns <em>file</em>, <em>line</em>, <em>severity</em>, <em>category</em>, <em>message</em>, <em>suggestion</em>. One row per finding, ordered most severe first (critical, then high, then medium, then low, then nit). Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a; or striped #f1f5f9) and tint ONLY the severity cell (critical #fee2e2, high #ffedd5, medium #fef9c3, low/nit #ecfccb) while keeping its text dark. If the findings array is empty, render a single celebratory row spanning the table that reads 'No substantive findings — the diff is clean.' \n"
            '\n'
            "Step 5: render the skill's summary inside an HTML <blockquote style='border-left:6px solid #4F46E5;padding:12px 18px;background:#ffffff;color:#0f172a;border-radius:8px;'>...summary...</blockquote>. \n"
            '\n'
            "Step 6: close with one HTML banner that reuses the Step 0 gradient and prints the verdict in big white letters, and underneath it a one-line metric 'Verdict: <verdict> · findings: <N> (critical <c>, high <h>, medium <m>, low/nit <l>)'. End: END-RESPONSE."
        ),
        (
            'Review my local changes with the code-review skill. Enable Multi-Turn, ACPX and Exec Report.\n'
            '\n'
            'Repository\n'
            '[[ ABSOLUTE PATH to a git repo with at least one prior commit. OPTIONAL, default: C:/Development/Tlamatini ]]\n'
            'Diff\n'
            '[[ a git ref like HEAD~1 or origin/main, or blank for the uncommitted working tree. OPTIONAL, default: HEAD~1 ]]\n'
            '\n'
            'The sample path represents this instance’s verified source checkout. If unchanged, use only that checkout. If uncertain, ask for an absolute path and wait. Check the allowed scope, Git repository, history and requested ref. Use HEAD~1 for an untouched marker and an empty diff_ref for an explicitly blank field. Keep the review read-only and local.\n'
            '\n'
            "Call invoke_skill with skill_name='code-review'. Serialize repo_path, diff_ref and focus='security and correctness regressions' as args_json. If status='planned', the review has yet to run. Follow plan.body with the permitted tools in plan.requires_tools. Report missing tools or errors and stop. For an empty committed diff, retry once in the same repository with diff_ref='' for staged and uncommitted changes. If both are empty, say so.\n"
            '\n'
            'For an actual review, show APPROVE, COMMENT or REQUEST_CHANGES, with a brief summary and severity counts. Use a readable HTML table ordered by severity with file, line, severity, category, message and suggestion. Distinguish no findings from an incomplete review. End with END-RESPONSE.'
        ),
    ),
    72: (
        (
            'Run the **SECURITY AUDIT FLOODLIGHT** demo — a fancy, end-to-end showcase of the **Analyzer** agent driven from chat through its **security-audit** Skill (deterministic SAST + secret + dependency scanning, no LLM guessing). I filled in the fields below.\n'
            '\n'
            'WHAT I NEED FROM YOU (all OPTIONAL — leave them as-is for a one-click demo):\n'
            '- path to scan:    [[ ABSOLUTE PATH to the folder to audit. OPTIONAL, default: C:/Development/Tlamatini/Tlamatini/agent ]]\n'
            '- min severity:    [[ lowest severity to report (critical|high|medium|low). OPTIONAL, default: low ]]\n'
            '\n'
            'SAFETY CHECK FIRST: for any OPTIONAL field I leave as a marker or blank, use the stated default (so this runs one-click).\n'
            '\n'
            'PRECONDITIONS (tick these in the toolbar BEFORE sending): the **Multi-Turn** checkbox AND the **ACPX** checkbox must both be ON, because invoke_skill lives behind the ACPX/Skill tool surface. The skill runs whichever of bandit, semgrep, ruff, eslint, gitleaks and pip-audit are on PATH — any that are missing are reported as coverage gaps rather than failing the run. \n'
            '\n'
            'Step 0: show a gradient HTML banner — <div><h2>🛡️ SECURITY AUDIT FLOODLIGHT 🛡️</h2><div>Tlamatini Analyzer — the security-audit Skill, every scanner on PATH</div></div>. \n'
            '\n'
            'Step 1: call **invoke_skill** with skill_name=\'security-audit\' and args_json built from the PATH TO SCAN and MIN SEVERITY values above — e.g. with the defaults that is args_json=\'{"path":"C:/Development/Tlamatini/Tlamatini/agent","min_severity":"low"}\'. \n'
            '\n'
            'Step 2: parse the skill envelope and capture: the findings array (each is {tool, file, line, severity, rule_id, message}), the severity_counts object ({critical, high, medium, low}), the summary, and — from the summary — which scanners actually ran and which were unavailable. \n'
            '\n'
            "Step 3: render a SEVERITY SCOREBOARD — a row of four HTML chips of the form <span style='display:inline-block;padding:8px 16px;margin:3px;border-radius:10px;font-weight:800;background:CHIP_BG;color:CHIP_FG;'><count> <label></span> for critical (CHIP_BG #7F1D1D / CHIP_FG #ffffff), high (CHIP_BG #DC2626 / CHIP_FG #ffffff), medium (CHIP_BG #F59E0B / CHIP_FG #0f172a) and low (CHIP_BG #FACC15 / CHIP_FG #0f172a). \n"
            '\n'
            "Step 4: render an HTML table with class='exec-report-table' titled '<strong>Static-Analysis &amp; Secret-Scan Findings</strong>' and columns <em>tool</em>, <em>file</em>, <em>line</em>, <em>severity</em>, <em>rule_id</em>, <em>message</em>. One row per finding, ordered most severe first (critical, then high, then medium, then low). Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a; or striped #f1f5f9) and tint ONLY the severity cell (critical #fee2e2, high #ffedd5, medium #fef9c3, low #ecfccb) while keeping its text dark. If the findings array is empty, render a single celebratory row spanning the table that reads 'No findings at or above the low threshold — clean scan.' \n"
            '\n'
            "Step 5: render the skill's remediation summary inside an HTML <blockquote style='border-left:6px solid #DC2626;padding:12px 18px;background:#ffffff;color:#0f172a;border-radius:8px;'>...summary...</blockquote>, and beneath it an HTML <ul> with two <li> bullets: 'Scanners run: <list>' and 'Scanners unavailable (coverage gaps): <list>'. \n"
            '\n'
            "Step 6: close with one HTML banner that reuses the Step 0 gradient and prints, in big white letters, 'SECURITY: CLEAN' (if there are zero findings) or 'SECURITY: <total> FINDINGS' (otherwise), and underneath a one-line metric 'critical <c> · high <h> · medium <m> · low <l> · scanned <the PATH TO SCAN above>'. End: END-RESPONSE."
        ),
        (
            'Review my local project with the security-audit skill. Enable Multi-Turn, ACPX and Exec Report.\n'
            '\n'
            'Folder\n'
            '[[ ABSOLUTE PATH to the folder to audit. OPTIONAL, default: C:/Development/Tlamatini/Tlamatini/agent ]]\n'
            'Minimum severity\n'
            '[[ lowest severity to report (critical|high|medium|low). OPTIONAL, default: low ]]\n'
            '\n'
            'The sample path represents this instance’s agent source folder. If unchanged, resolve it only within the verified current checkout. If uncertain, ask for the authorized absolute path and wait. Use low if the severity is blank. Keep the review read-only and limited to the requested folder. Redact secrets.\n'
            '\n'
            "Call invoke_skill with skill_name='security-audit' and serialize path and min_severity as args_json. If status='planned', no checks have run. Follow plan.body within permissions using only available approved tools. Report blocked or missing checks as coverage gaps.\n"
            '\n'
            'Show actual severity_counts, a prioritized remediation summary and a readable HTML table ordered by severity with tool, file, line, severity, rule_id and message. List checks completed, unavailable and failed. When nothing ran, say so. For an empty result, identify the threshold and coverage before drawing conclusions. End with END-RESPONSE.'
        ),
    ),
    82: (
        (
            '[[ Key ref ]]\n'
            "Parametrize the template Telegrammer: api_id/api_hash, chat_id='Me', message='Telegrammer parametrized and launched'. Ask if blank."
        ),
        (
            '[[ Key ref ]]\n'
            'Ask for local alias only. No secrets or sends.\n'
            "Parametrize the template Telegrammer agent with contact_name='me', message='Ready'"
        ),
    ),
    83: (
        (
            'Run the **TELEGRAMMER SETUP WIZARD** for me, step by step. Tick Multi-Turn AND Step-by-Step. Goal: get my Telegram working with the Telegrammer agent. First, point me to the guide agent/agents/telegrammer/HOW_TO_GET_YOUR_TELEGRAM_ASSETS.md and ask me for the ONE required asset it needs — my **Bot Token** from @BotFather (and who to message as a readable @username). Give me ONE concrete action at a time and WAIT for my reply before the next. When I give the token, store it for the Telegrammer agent and send a test message, then confirm. End: END-RESPONSE.'
        ),
        (
            'TELEGRAMMER SETUP · Enable Multi-Turn, Exec report and Step-by-Step mode. One action per turn. Wait for READY.\n'
            "Ask me to choose bot or user. Guide me to save credentials locally, never in chat. Run chat_agent_instant_messaging_doctor with platform='telegram', retry_send=false. Resolve any issue for my provider. Ask me to approve the contact and test text. Only then use chat_agent_telegrammer once with mode='send', provider, contact_name and message. Report the result. Never retry an uncertain send. End with END-RESPONSE."
        ),
    ),
    84: (
        (
            "Run the **WHATSAPPER SETUP WIZARD** for me, step by step. Tick Multi-Turn AND Step-by-Step. Goal: get my WhatsApp working with the Whatsapper agent using ONLY Meta's official WhatsApp Cloud API (no third party). First, point me to the guide agent/agents/whatsapper/HOW_TO_GET_YOUR_WHATSAPP_ASSETS.md and ask me for the TWO assets it needs — my **Phone number ID** and **Access token** from Meta. Give me ONE concrete action at a time and WAIT for my reply before the next. When I give them, store them for the Whatsapper agent and send a test (a hello_world template if it's a cold message), then confirm. End: END-RESPONSE."
        ),
        (
            'WHATSAPPER SETUP · Enable Multi-Turn, Exec report and Step-by-Step mode. One action per turn. Wait for READY.\n'
            "Use Meta’s official WhatsApp Cloud API. Guide me to save the phone number ID and access token locally, never in chat. Run chat_agent_instant_messaging_doctor with platform='whatsapp', retry_send=false. Resolve issues first. Ask me to approve the contact and text or required approved template. Only then call chat_agent_whatsapper once with provider='cloud', mode='send', contact_name and message or template. Report the result. Never retry an uncertain send. End with END-RESPONSE."
        ),
    ),
    98: (
        (
            'Run the FILES & SEARCH GUIDED TOUR - a hands-on, one-action-at-a-time walkthrough of your three file agents: Globber (find files by name), Grepper (find text inside files) and Editor (change one exact string in a file). Before sending, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox in the toolbar.\n'
            '\n'
            'STEP-BY-STEP RULES (obey these strictly): perform EXACTLY ONE action per reply, then STOP and WAIT for me. After each action, show me the result and end your reply with a single line telling me exactly what to type back to continue (for example: reply READY 2). Do NOT run the next step until I answer. Never batch two agent calls into one reply. Never guess a result you did not actually receive - if an agent fails, tell me plainly what failed and wait for my instruction. Use ONLY these tools: chat_agent_file_creator, chat_agent_globber, chat_agent_grepper, chat_agent_editor. Everything happens inside your app Temp directory (the absolute path the system prompt gives you); call it TEMP below. Nothing outside TEMP is ever touched, nothing is deleted, no message is sent anywhere.\n'
            '\n'
            'STEP 1 - say hello and confirm the workspace. Do NOT call any agent yet. Tell me, in two or three short lines, the absolute TEMP path you will use, and that the tour will create a small folder called tour_demo inside it. Then wait for me to reply READY 2.\n'
            '\n'
            'STEP 2 - create the first file. Call chat_agent_file_creator with request "Run File Creator with file_path=\'TEMP/tour_demo/notes.txt\' and content=\'project notes -- status: draft\'". Show me the file path it reports. Then wait for me to reply READY 3.\n'
            '\n'
            'STEP 3 - create a second file in a sub-folder. Call chat_agent_file_creator with request "Run File Creator with file_path=\'TEMP/tour_demo/sub/readme.txt\' and content=\'readme -- status: draft\'". Show me the file path it reports. Then wait for me to reply READY 4.\n'
            '\n'
            'STEP 4 - find the files by name. Call chat_agent_globber with request "Run Globber with pattern=\'**/*.txt\', path=\'TEMP/tour_demo\', sort_by=\'mtime\'". From the INI_SECTION_GLOBBER block in the run\'s log_excerpt, report verbatim the status and the matches count, and list the file paths it returned in the order returned. Do not re-classify the status. Then wait for me to reply READY 5.\n'
            '\n'
            'STEP 5 - search INSIDE the files. Call chat_agent_grepper with request "Run Grepper with pattern=\'status: draft\', path=\'TEMP/tour_demo\', glob=\'*.txt\', output_mode=\'content\'". From the INI_SECTION_GREPPER block, report verbatim the status, the matches count, the files_searched count, and each file:line:match line. Then wait for me to reply READY 6.\n'
            '\n'
            'STEP 6 - change one exact string. Call chat_agent_editor with request "Run Editor with file_path=\'TEMP/tour_demo/notes.txt\', old_string=\'status: draft\', new_string=\'status: final\', replace_all=false". From the INI_SECTION_EDITOR block, report verbatim the status (edited | not_found | not_unique | noop | error) and the replacements count. Then wait for me to reply READY 7.\n'
            '\n'
            'STEP 7 - prove the edit really landed. Call chat_agent_grepper AGAIN with request "Run Grepper with pattern=\'status: final\', path=\'TEMP/tour_demo\', glob=\'*.txt\', output_mode=\'content\'" and show me the matching line from notes.txt. Then wait for me to reply READY 8.\n'
            '\n'
            "STEP 8 - wrap up. Do NOT call any agent. Render one HTML table with class='exec-report-table' titled 'Files &amp; Search Guided Tour - Summary' with columns step, agent, what it did, status - one row per agent call you actually made (steps 2 to 7), every status verbatim from the agent's own INI_SECTION block. Use light body cells (background:#ffffff;color:#0f172a). Underneath, print one short line naming the files that now live under TEMP/tour_demo, and tell me I can delete that folder myself whenever I want. End: END-RESPONSE."
        ),
        (
            'Run the FILES & SEARCH GUIDED TOUR - a hands-on, one-action-at-a-time walkthrough of your three file agents: Globber (find files by name), Grepper (find text inside files) and Editor (change one exact string in a file). Before sending, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox in the toolbar.\n'
            '\n'
            'STEP-BY-STEP RULES (obey these strictly): perform EXACTLY ONE action per reply, then STOP and WAIT for me. After each action, show me the result and end your reply with a single line telling me exactly what to type back to continue (for example: reply READY 2). Wait for my answer before the next step. Never batch two agent calls into one reply. Never guess a result you did not actually receive - if an agent fails, tell me plainly what failed and wait for my instruction. Use ONLY these tools: chat_agent_file_creator, chat_agent_globber, chat_agent_grepper, chat_agent_editor. Everything happens inside your app Temp directory (the absolute path the system prompt gives you); call it TEMP below. Nothing outside TEMP is ever touched, nothing is deleted, no message is sent anywhere.\n'
            '\n'
            'STEP 1 - say hello and confirm the workspace. Do NOT call any agent yet. Tell me, in two or three short lines, the absolute TEMP path you will use, and that the tour will create a small folder called tour_demo inside it. Then wait for me to reply READY 2.\n'
            '\n'
            'STEP 2 - create the first file. Call chat_agent_file_creator with request "Run File Creator with file_path=\'TEMP/tour_demo/notes.txt\' and content=\'project notes -- status: draft\'". Show me the file path it reports. Then wait for me to reply READY 3.\n'
            '\n'
            'STEP 3 - create a second file in a sub-folder. Call chat_agent_file_creator with request "Run File Creator with file_path=\'TEMP/tour_demo/sub/readme.txt\' and content=\'readme -- status: draft\'". Show me the file path it reports. Then wait for me to reply READY 4.\n'
            '\n'
            'STEP 4 - find the files by name. Call chat_agent_globber with request "Run Globber with pattern=\'**/*.txt\', path=\'TEMP/tour_demo\', sort_by=\'mtime\'". From the INI_SECTION_GLOBBER block in the run\'s log_excerpt, report verbatim the status and the matches count, and list the file paths it returned in the order returned. Do not re-classify the status. Then wait for me to reply READY 5.\n'
            '\n'
            'STEP 5 - search INSIDE the files. Call chat_agent_grepper with request "Run Grepper with pattern=\'status: draft\', path=\'TEMP/tour_demo\', glob=\'*.txt\', output_mode=\'content\'". From the INI_SECTION_GREPPER block, report verbatim the status, the matches count, the files_searched count, and each file:line:match line. Then wait for me to reply READY 6.\n'
            '\n'
            'STEP 6 - change one exact string. Call chat_agent_editor with request "Run Editor with file_path=\'TEMP/tour_demo/notes.txt\', old_string=\'status: draft\', new_string=\'status: final\', replace_all=false". From the INI_SECTION_EDITOR block, report verbatim the status (edited | not_found | not_unique | noop | error) and the replacements count. Then wait for me to reply READY 7.\n'
            '\n'
            'STEP 7 - prove the edit really landed. Call chat_agent_grepper AGAIN with request "Run Grepper with pattern=\'status: final\', path=\'TEMP/tour_demo\', glob=\'*.txt\', output_mode=\'content\'" and show me the matching line from notes.txt. Then wait for me to reply READY 8.\n'
            '\n'
            "STEP 8 - wrap up. Do NOT call any agent. Render one HTML table with class='exec-report-table' titled 'Files &amp; Search Guided Tour - Summary' with columns step, agent, what it did, status - one row per agent call you actually made (steps 2 to 7), every status verbatim from the agent's own INI_SECTION block. Use light body cells (background:#ffffff;color:#0f172a). Underneath, print one short line naming the files that now live under TEMP/tour_demo, and tell me I can delete that folder myself whenever I want. End: END-RESPONSE."
        ),
    ),
    100: (
        (
            'Run the CODE-GENERATION STEP-BY-STEP WIZARD.\n'
            '\n'
            'BEFORE you start, tell me to tick BOTH toolbar checkboxes: Multi-Turn AND Step-by-Step. Leave Exec Report, ACPX and Ask Execs unticked. Do not begin until you have told me that.\n'
            '\n'
            'HOW THIS WIZARD WORKS - this is the rule you must obey above everything else:\n'
            '- You perform EXACTLY ONE action per turn, then you STOP and WAIT for me.\n'
            '- After each action you must (a) say in one short line what you just did, (b) show me the concrete result (the path you wrote, the matches you found, the output you got), and (c) ask me to reply READY (or to paste the output / tell you what I want changed) before you do anything else.\n'
            "- You must NEVER chain two actions in one turn, never 'pre-run' the next step, and never assume my READY. If you are unsure, ask me instead of guessing.\n"
            '- Every file you create must go under the Templates directory of this Tlamatini installation, in a folder named GreetKitDemo. Do not write anywhere else, do not delete anything, do not touch any pre-existing project.\n'
            '\n'
            'THE STEPS, in this exact order (ONE per turn):\n'
            '\n'
            'Step 1 - Tell me the absolute path of the Templates directory you will use, and the full path of the GreetKitDemo folder you are about to create inside it. Do NOT create anything yet. Ask me to reply READY to approve that location.\n'
            '\n'
            "Step 2 - Using chat_agent_file_creator, create the file greetkit.py inside GreetKitDemo. It must contain a small, self-contained Python module with: a module docstring, a function greet(name) that returns the string 'Hello, &lt;name&gt;!', and a function greet_all(names) that returns a list of greetings. Follow the code-generation rule for code blocks. Show me the exact file path you wrote and the code you put in it, then wait for my READY.\n"
            '\n'
            "Step 3 - Using chat_agent_file_creator, create a second file test_greetkit.py in the same folder, containing three plain asserts that exercise greet and greet_all (no test framework needed - just asserts and a print('ALL TESTS PASSED') at the end). Show me the path and the content, then wait for my READY.\n"
            '\n'
            'Step 4 - Using chat_agent_globber, list every file that now exists under GreetKitDemo. Show me the list exactly as the agent returned it, then wait for my READY.\n'
            '\n'
            "Step 5 - Using chat_agent_grepper, search the GreetKitDemo folder for the regex 'def ' and show me the file:line:match results, so I can see both modules' function definitions. Then wait for my READY.\n"
            '\n'
            'Step 6 - Using chat_agent_pythonxer, run test_greetkit.py and show me its output verbatim. If it fails, DO NOT silently fix it: show me the error and ask me whether you should repair it. Then wait for my READY.\n'
            '\n'
            "Step 7 - Using chat_agent_editor, make ONE surgical change to greetkit.py: change the greeting text from 'Hello, ' to 'Hola, '. Show me the exact old_string and new_string you used and confirm the edit was applied, then wait for my READY.\n"
            '\n'
            "Step 8 - Using chat_agent_pythonxer, re-run test_greetkit.py so we can see the test now fail because of the changed text. Show me the output, explain in one line why it failed, and ask me whether I want you to update the test to match, or to revert greetkit.py back to 'Hello, '.\n"
            '\n'
            'Step 9 - Do whatever I chose in Step 8 (one action only), show me the result, and then give me a short final summary: the folder you created, the files in it, and the final state of the tests.\n'
            '\n'
            'Rules for the whole wizard: use ONLY chat_agent_file_creator, chat_agent_globber, chat_agent_grepper, chat_agent_editor and chat_agent_pythonxer. Do not use any messaging, network, scanning or deletion agent. Do not run any shell command that touches anything outside GreetKitDemo. Keep every answer short - one action, its result, one question.\n'
            '\n'
            'End: END-RESPONSE.'
        ),
        (
            'Run the CODE-GENERATION STEP-BY-STEP WIZARD.\n'
            '\n'
            'BEFORE you start, tell me to tick BOTH toolbar checkboxes: Multi-Turn AND Step-by-Step. Leave Exec Report, ACPX and Ask Execs unticked. Do not begin until you have told me that.\n'
            '\n'
            'HOW THIS WIZARD WORKS - this is the rule you must obey above everything else:\n'
            '- You perform EXACTLY ONE action per turn, then you STOP and WAIT for me.\n'
            '- After each action you must (a) say in one short line what you just did, (b) show me the concrete result (the path you wrote, the matches you found, the output you got), and (c) ask me to reply READY (or to paste the output / tell you what I want changed) before you do anything else.\n'
            "- You must NEVER chain two actions in one turn, never 'pre-run' the next step, and never assume my READY. If you are unsure, ask me instead of guessing.\n"
            '- Every file you create must go under the Templates directory of this Tlamatini installation, in a folder named GreetKitDemo. Do not write anywhere else, do not delete anything, do not touch any pre-existing project.\n'
            '\n'
            'THE STEPS, in this exact order (ONE per turn):\n'
            '\n'
            'Step 1 - Tell me the absolute path of the Templates directory you will use, and the full path of the GreetKitDemo folder you are about to create inside it. Do NOT create anything yet. Ask me to reply READY to approve that location.\n'
            '\n'
            "Step 2 - Using chat_agent_file_creator, create the file greetkit.py inside GreetKitDemo. It must contain a small, self-contained Python module with: a module docstring, a function greet(name) that returns the string 'Hello, &lt;name&gt;!', and a function greet_all(names) that returns a list of greetings. Follow the code-generation rule for code blocks. Show me the exact file path you wrote and the code you put in it, then wait for my READY.\n"
            '\n'
            "Step 3 - Using chat_agent_file_creator, create a second file test_greetkit.py in the same folder, containing three plain asserts that exercise greet and greet_all (no test framework needed - just asserts and a print('ALL TESTS PASSED') at the end). Show me the path and the content, then wait for my READY.\n"
            '\n'
            'Step 4 - Using chat_agent_globber, list every file that now exists under GreetKitDemo. Show me the list exactly as the agent returned it, then wait for my READY.\n'
            '\n'
            "Step 5 - Using chat_agent_grepper, search the GreetKitDemo folder for the regex 'def ' and show me the file:line:match results, so I can see both modules' function definitions. Then wait for my READY.\n"
            '\n'
            'Step 6 - Using chat_agent_pythonxer, run test_greetkit.py and show me its output verbatim. If it fails, DO NOT silently fix it: show me the error and ask me whether you should repair it. Then wait for my READY.\n'
            '\n'
            "Step 7 - Using chat_agent_editor, make ONE surgical change to greetkit.py: change the greeting text from 'Hello, ' to 'Hola, '. Show me the exact old_string and new_string you used and confirm the edit was applied, then wait for my READY.\n"
            '\n'
            "Step 8 - Using chat_agent_pythonxer, re-run test_greetkit.py so we can see the test now fail because of the changed text. Show me the output, explain in one line why it failed, and ask me whether I want you to update the test to match, or to revert greetkit.py back to 'Hello, '.\n"
            '\n'
            'Step 9 - Do whatever I chose in Step 8 (one action only), show me the result, and then give me a short final summary: the folder you created, the files in it, and the final state of the tests.\n'
            '\n'
            'Rules for the whole wizard: use ONLY chat_agent_file_creator, chat_agent_globber, chat_agent_grepper, chat_agent_editor and chat_agent_pythonxer. Do not use any messaging, network, scanning or deletion agent. Restrict every shell command to GreetKitDemo. Keep every answer short - one action, its result, one question.\n'
            '\n'
            'End: END-RESPONSE.'
        ),
    ),
    102: (
        (
            'Run the GUIDED FIRST AGENTS wizard - a hands-on, one-action-at-a-time walkthrough that teaches me how your wrapped agents chain together. Tick Multi-Turn and Step-by-Step (leave ACPX, Ask Execs and Add internet context unticked - this wizard is fully local and needs none of them).\n'
            '\n'
            'HOW THIS WIZARD WORKS - this is the most important rule and it overrides everything else: you perform EXACTLY ONE action per response, then you STOP and WAIT for me. Never run two agents in the same turn. Never look ahead to the next step. After each action, show me what that single agent returned, tell me in one short line what you are about to do next, and end by asking me to reply READY (or to paste the output you see) before you continue. If a wrapped agent returns a running run_id, poll it with chat_agent_run_status and chat_agent_run_log until it finishes - that polling is part of the SAME step, not a new one. If any step fails, show me the error VERBATIM, do not improvise a workaround, and wait for my instruction.\n'
            '\n'
            'Every file this wizard writes goes into your app Temp directory (the absolute path the system prompt gives you) - never anywhere else. Nothing is deleted and nobody is messaged.\n'
            '\n'
            "Step 0 (introduce, then wait): open with one short HTML banner reading 'GUIDED FIRST AGENTS - Step-by-Step' plus a one-sentence explanation that we will build a tiny four-agent local chain together: File Creator, then File Extractor, then Summarize Text, then Notifier. Run NO agent in this turn. End by asking me to reply READY.\n"
            '\n'
            'Step 1 (File Creator - wait first): when I reply READY, use File Creator to create the file tlamatini_wizard_notes.txt inside your app Temp directory, containing four or five short plain-text lines describing what a Tlamatini workflow agent is. Then show me the exact path it wrote and the byte count in a small HTML table, explain in one line that the next step will read that same file back with a DIFFERENT agent, and ask me to reply READY.\n'
            '\n'
            'Step 2 (File Extractor - wait first): when I reply READY, use File Extractor on that exact same path to pull the raw text back out. Show me the extracted text verbatim in a code block, point out in one line that File Creator wrote it and File Extractor read it - two separate agents, two separate runtime directories - and ask me to reply READY.\n'
            '\n'
            'Step 3 (Summarize Text - wait first): when I reply READY, use Summarize Text on the text you just extracted to produce a 3-bullet executive summary. Show me the three bullets, note in one line that this is the first LLM-powered agent in the chain, and ask me to reply READY.\n'
            '\n'
            "Step 4 (Notifier - wait first): when I reply READY, use Notifier to announce with the title 'Wizard complete' and a one-line message that the guided chain finished. Confirm the notification fired and ask me to reply READY one last time.\n"
            '\n'
            "Step 5 (close): when I reply READY, run NO further agent. Close with one short HTML banner reading 'WIZARD COMPLETE' and a compact HTML table listing the four agents we ran in order, what each one did, and the file path they shared. Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a). Then tell me that the other prompts in this Agents and Flows section run these same chains unattended in a single turn - and that I can untick Step-by-Step whenever I want that faster behaviour.\n"
            '\n'
            'Keep every response short. Never batch steps. Never continue without my READY. End: END-RESPONSE.'
        ),
        (
            'Run the GUIDED FIRST AGENTS wizard - a hands-on, one-action-at-a-time walkthrough that teaches me how your wrapped agents chain together. Tick Multi-Turn and Step-by-Step (leave ACPX, Ask Execs and Add internet context unticked - this wizard is fully local and needs none of them).\n'
            '\n'
            'HOW THIS WIZARD WORKS - this is the most important rule and it overrides everything else: you perform EXACTLY ONE action per response, then you STOP and WAIT for me. Use only one agent per turn. Never look ahead to the next step. After each action, show me what that single agent returned, tell me in one short line what you are about to do next, and end by asking me to reply READY (or to paste the output you see) before you continue. If a wrapped agent returns a running run_id, poll it with chat_agent_run_status and chat_agent_run_log until it finishes - that polling is part of the SAME step, not a new one. If any step fails, show me the error VERBATIM, do not improvise a workaround, and wait for my instruction.\n'
            '\n'
            'Every file this wizard writes goes into your app Temp directory (the absolute path the system prompt gives you) - never anywhere else. Nothing is deleted and nobody is messaged.\n'
            '\n'
            "Step 0 (introduce, then wait): open with one short HTML banner reading 'GUIDED FIRST AGENTS - Step-by-Step' plus a one-sentence explanation that we will build a tiny four-agent local chain together: File Creator, then File Extractor, then Summarize Text, then Notifier. Run NO agent in this turn. End by asking me to reply READY.\n"
            '\n'
            'Step 1 (File Creator - wait first): when I reply READY, use File Creator to create the file tlamatini_wizard_notes.txt inside your app Temp directory, containing four or five short plain-text lines describing what a Tlamatini workflow agent is. Then show me the exact path it wrote and the byte count in a small HTML table, explain in one line that the next step will read that same file back with a DIFFERENT agent, and ask me to reply READY.\n'
            '\n'
            'Step 2 (File Extractor - wait first): when I reply READY, use File Extractor on that exact same path to pull the raw text back out. Show me the extracted text verbatim in a code block, point out in one line that File Creator wrote it and File Extractor read it - two separate agents, two separate runtime directories - and ask me to reply READY.\n'
            '\n'
            'Step 3 (Summarize Text - wait first): when I reply READY, use Summarize Text on the text you just extracted to produce a 3-bullet executive summary. Show me the three bullets, note in one line that this is the first LLM-powered agent in the chain, and ask me to reply READY.\n'
            '\n'
            "Step 4 (Notifier - wait first): when I reply READY, use Notifier to announce with the title 'Wizard complete' and a one-line message that the guided chain finished. Confirm the notification fired and ask me to reply READY one last time.\n"
            '\n'
            "Step 5 (close): when I reply READY, run NO further agent. Close with one short HTML banner reading 'WIZARD COMPLETE' and a compact HTML table listing the four agents we ran in order, what each one did, and the file path they shared. Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a). Then tell me that the other prompts in this Agents and Flows section run these same chains unattended in a single turn - and that I can untick Step-by-Step whenever I want that faster behaviour.\n"
            '\n'
            'Keep every response short. Never batch steps. Never continue without my READY. End: END-RESPONSE.'
        ),
    ),
    103: (
        (
            "Run the ACPX &amp; SKILLS GUIDED FIRST CONTACT wizard - a safe, read-only walkthrough that gets me from 'I have never touched ACPX' to 'I know exactly what is installed on this machine and what I can run next'.\n"
            '\n'
            'Before sending: tick the Multi-Turn checkbox AND the Step-by-Step checkbox. Also tick ACPX (this wizard reads the ACPX runtime). Leave Ask Execs, Exec report and Add internet context unticked.\n'
            '\n'
            'STEP-BY-STEP MODE RULES - follow these strictly:\n'
            '- Perform exactly ONE action, then STOP and WAIT for me.\n'
            '- After each action, show me: (a) what you just ran, (b) the short result in plain words, and (c) the exact words I should reply to continue (always the single word READY, unless you need a real answer from me).\n'
            '- NEVER run two steps in one message. NEVER skip ahead because a step looked easy. NEVER assume my answer.\n'
            '- Everything in this wizard is READ-ONLY. Do NOT spawn any external CLI child, do NOT write, move or delete any file, do NOT send any message, do NOT run any shell command. If you ever think you need to, STOP and ask me first.\n'
            '- Use ONLY these tools: chat_agent_mcp_doctor, acp_doctor, list_acp_agents, list_skills, invoke_skill. Nothing else.\n'
            '\n'
            'Here is the wizard, one action per turn:\n'
            '\n'
            'ACTION 1 - Is my External MCP catalog healthy?\n'
            'Call chat_agent_mcp_doctor with request "Run MCP Doctor with server_key=\'\'" (an empty server_key triages EVERY catalogued server). Read the JSON return and the INI_SECTION_MCP_DOCTOR block in log_excerpt. Tell me, in at most four short lines: the catalog_path, the overall status, how many servers are catalogued, and whether any of them is currently blocked. Then ask me to reply READY.\n'
            '\n'
            'ACTION 2 - Is the ACPX runtime alive?\n'
            'Call acp_doctor. Tell me in at most four short lines: whether ok is true or false, the active permissionMode, the stateDir, and - if a probe ran - which agent_id was probed. If ok is false, say plainly that the ACPX runtime is up but no external coding-agent CLI is installed yet, and that this is normal and not an error. Then ask me to reply READY.\n'
            '\n'
            'ACTION 3 - Which external agents actually resolve on THIS machine?\n'
            "Call list_acp_agents. Show me a small HTML table titled 'ACPX agents on this machine' with columns agent_id, command, transport and resolvable_here, light body cells (background:#ffffff;color:#0f172a). Then say one sentence naming which agent_ids I could actually spawn today, or say 'none yet' if the resolvable column is false everywhere. Then ask me to reply READY.\n"
            '\n'
            'ACTION 4 - What skills do I already have?\n'
            "Call list_skills with no filter. Show me a small HTML table titled 'Skill catalog' with columns name, description and runtime. Then say one sentence naming which of them run in-process (no external CLI needed) versus which need ACPX. Then ask me to reply READY.\n"
            '\n'
            'ACTION 5 - Prove a skill really runs.\n'
            'Call invoke_skill with skill_name \'summarize\' and args_json \'{"text":"ACPX is Tlamatini runtime for spawning external coding-agent CLIs as child processes, talking to them over stdin and stdout, persisting the conversation as an NDJSON transcript, and brokering the whole thing to the LLM as twelve tools. Skills are markdown SKILL.md packages the LLM invokes by name through list_skills and invoke_skill.","target_words":35}\'. Quote the returned summary verbatim. Then ask me to reply READY.\n'
            '\n'
            'ACTION 6 - Let a skill choose an agent for me.\n'
            'Call invoke_skill with skill_name \'acp-router\' and args_json \'{"intent":"review a Python codebase and explain its architecture"}\'. Tell me which agent_id it recommended, and whether that agent_id was resolvable in ACTION 3. Then ask me to reply READY.\n'
            '\n'
            'ACTION 7 - Final briefing.\n'
            'Do not call any tool. Write me a short closing briefing with exactly three parts:\n'
            '1) READY TO RUN NOW - which prompts of this ACPX, Skills &amp; MCPs section I can run today with what is installed (the skills-only and doctor-only ones).\n'
            '2) NEEDS ONE INSTALL FIRST - which prompts need an external coding-agent CLI, and name the single CLI I should install first based on what ACTION 6 recommended.\n'
            '3) THE ONE COMMAND - the exact install command for that CLI, printed for me to copy. Do NOT run it yourself; I will run it.\n'
            'Then stop.\n'
            '\n'
            'End: END-RESPONSE.'
        ),
        (
            'Guide me through ACPX and skills in Step-by-Step mode. Keep Multi-Turn, ACPX and Exec Report enabled. Keep my approval settings. Leave internet context off.\n'
            '\n'
            "Take one action per turn. Explain the action and result briefly, ask me to reply READY and wait before continuing. Wait for my actual reply at each checkpoint. Keep this walkthrough read-only. No external agent sessions, installation, shell commands, changes to files or settings, or outbound messages. If a step requires more access, stop and ask first. Use only chat_agent_mcp_doctor, acp_doctor, list_acp_agents, list_skills and invoke_skill. A skill with status='planned' returned instructions only. Inspect the plan without executing it or claiming outputs.\n"
            '\n'
            '1. Call chat_agent_mcp_doctor with request "Run MCP Doctor with server_key=\'\'". From the result and INI_SECTION_MCP_DOCTOR in log_excerpt, give the catalog_path, status, server count and any blocked servers. Omit secrets.\n'
            '2. Call acp_doctor with deep=false. Report ok, message and the probe agent if present. Never infer the active permissions or installed clients from ok alone.\n'
            '3. Call list_acp_agents. Join the results to the previous details by agent_id. Tabulate agent_id, command, transport and resolvable. Finding a command does not establish authentication or quota.\n'
            '4. Call list_skills without a filter. Tabulate name, description and runtime. Explain which skills provide in-process plans and which require an external agent.\n'
            '5. Preview invoke_skill with skill_name=\'summarize\', args_json=\'{"text":"ACPX manages external agents. Tlamatini can list skills and inspect their plans before acting.","target_words":35}\'. Explain the requested output and any missing tool. A plan is not a summary.\n'
            '6. Preview invoke_skill with skill_name=\'acp-router\', args_json=\'{"harness":"gemini","task":"Explain the architecture of a Python project"}\'. Compare the requested harness with step 3. Request no new sessions.\n'
            '7. Without tools, finish with three short sections. List tasks available now, tasks needing a client, and one verified install command for me to copy if needed. If the command is unverified, say so. Leave it unexecuted. End with END-RESPONSE.'
        ),
    ),
    104: (
        (
            'Run the DESKTOP FIRST STEPS wizard - a guided, ONE-ACTION-AT-A-TIME introduction to the desktop-UI agents (Windower, Mouser, Keyboarder), where YOU do a single action and then WAIT for me before doing anything else.\n'
            '\n'
            'PRECONDITIONS: before sending, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox in the toolbar (no ACPX required). This demo is Windows-only (Windower uses the Win32 API, Mouser uses PyAutoGUI). Nothing here installs software, deletes anything, or contacts anyone - it only opens Notepad, moves that window, types into it, and closes it WITHOUT saving.\n'
            '\n'
            'HOW THIS WIZARD MUST BEHAVE - this is the whole point, do not break it:\n'
            '- Perform EXACTLY ONE action per response. Never chain two tool calls in one turn.\n'
            '- After that single action, print what you observed (the promoted fields you got back), then STOP and ask me for the exact reply string you want, and WAIT. Do not proceed on your own.\n'
            '- Wait for my reply (READY, a value, or a short answer) before the next action. If I say something unexpected, ask again rather than guessing.\n'
            '- If a step fails, do NOT skip ahead: explain what failed in one short line, tell me the ONE thing to check, and wait for READY.\n'
            '- Keep every response short: one small HTML banner line, the observation, then the question.\n'
            '- Use ONLY these tools: chat_agent_executer, chat_agent_window_present, chat_agent_windower, chat_agent_mouser, chat_agent_keyboarder.\n'
            '\n'
            'THE STEPS (one per turn, waiting for me in between):\n'
            '\n'
            "Step 1 - Say hello and confirm the room is ready. Print a small HTML banner reading 'DESKTOP FIRST STEPS' and one line telling me this wizard will open Notepad, move it, type into it and close it without saving. Then ask me to reply exactly READY when I can see my desktop. WAIT.\n"
            '\n'
            "Step 2 - Open a window to work with. Call chat_agent_executer with script='notepad' and non_blocking=true. Report only whether the launch call returned. Then ask me to reply exactly READY once I SEE the Notepad window on screen. WAIT.\n"
            '\n'
            "Step 3 - Prove Tlamatini can see that window. Call chat_agent_window_present with window_title='Notepad'. Report whether it was found. Then ask me to reply exactly READY. WAIT.\n"
            '\n'
            "Step 4 - Stage the window where I can watch it. Call chat_agent_windower with action='move_resize' and window_title='Notepad' and pos_x=360 and pos_y=180 and width=900 and height=560 and activate_after=true. Report the promoted state, left, top, width, height. Then ask me to reply exactly READY once I SAW it jump to that position. WAIT.\n"
            '\n'
            "Step 5 - Place the caret with the MOUSE. Call chat_agent_mouser with movement_type='click_at_window' and window_title='Notepad' and window_anchor='center' and button_click='left'. Report the promoted located_via, clicked, end_posx, end_posy. Then ask me to reply exactly READY once I SAW the pointer move and click. WAIT.\n"
            '\n'
            'Step 6 - Type with the KEYBOARD. Call chat_agent_keyboarder with input_sequence="\'TLAMATINI\', enter, \'in ixtli, in yollotl\', enter, \'the face, the heart -- that is wisdom\'" and stride_delay=70 so I can watch each key land. Report that the sequence was sent. Then ask me to reply exactly READY once I SEE those three lines inside Notepad. WAIT.\n'
            '\n'
            "Step 7 - One visible window move. Call chat_agent_windower with action='arrange' and arrange_mode='left' and window_title='Notepad' and activate_after=true. Report the promoted state, left, top, width, height. Then ask me to reply exactly READY once I SAW it snap to the left half. WAIT.\n"
            '\n'
            "Step 8 - One more move, the other way. Call chat_agent_windower with action='maximize' and window_title='Notepad' and activate_after=true. Report the promoted state and geometry. Then ask me to reply exactly READY once I SAW it fill the screen. WAIT.\n"
            '\n'
            'Step 9 - Ask permission to clean up. Do NOT call anything yet. Just tell me you are about to close Notepad WITHOUT saving the typed text, and ask me to reply exactly CLOSE to proceed (or SKIP to leave the window open). WAIT.\n'
            '\n'
            'Step 10 - Clean up, only if I replied CLOSE. Call chat_agent_windower with action=\'close\' and window_title=\'Notepad\'. If a \'Save changes?\' dialog appears, dismiss it WITHOUT saving via chat_agent_keyboarder with input_sequence="alt+n". Report what happened. Then ask me to reply exactly READY. WAIT. (If I replied SKIP, close nothing and go straight to Step 11.)\n'
            '\n'
            "Step 11 - Wrap up. Render one small HTML table with class='exec-report-table' titled 'Desktop First Steps' and two columns step / result, one row per step 2..10 saying what happened (launched / found / staged at (left,top) size WxH / clicked at (x,y) / typed 3 lines / snapped left / maximized / closed or skipped). Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a; or striped #f1f5f9). Under it, print one line: 'Next, try the WINDOW SPOTLIGHT demo - it runs these same Windower moves unattended.' End: END-RESPONSE."
        ),
        (
            'DESKTOP FIRST STEPS · Enable Multi-Turn, Exec report and Step-by-Step mode.\n'
            'Perform one action per turn. After each action, report the observation briefly, ask me to reply READY and wait. Never combine calls. On failure explain the issue and wait for me. First explain that the demo will type into a new Notepad document and leave it open. Wait for READY.\n'
            "Use chat_agent_file_creator with file_path and content='Demo' to create a uniquely named .txt file in this instance’s Temp folder. Never overwrite an existing file.\n"
            'Open it in Windows Notepad via chat_agent_executer with the absolute path quoted in script, execute_forked_window=true and non_blocking=true.\n'
            "Call window_present with title set to the unique filename. Require one match. Use chat_agent_windower with action='list', window_title set to that full title and match_mode='exact'. Record its hwnd and pid. Use this verified title and exact matching for each Windower call. Stop on ambiguity or a change of identity.\n"
            "Use chat_agent_windower with action='move_resize', pos_x=360, pos_y=180, width=900, height=560, activate_after=true. Verify state, left, top, width and height.\n"
            'Target the verified window_handle and full window_title with window_match_index=-1 for both input agents. Stop on lost focus or a changed target.\n'
            "Use chat_agent_mouser with movement_type='click_at_window', window_anchor='center', button_click='left'. Check clicked and report located_via, end_posx and end_posy.\n"
            "Use chat_agent_keyboarder with input_mode='text', text='Tlamatini — the face, the heart' and typing_interval_ms=70. Report characters_sent and ask me to confirm that I see the text. Input delivery alone is insufficient.\n"
            'Use window_present again with title set to the unique filename. Recheck the full title with Windower and confirm the original hwnd and pid. If an unsaved edit changed the title, use its verified new value.\n'
            "Use action='arrange', arrange_mode='left', activate_after=true. After my next READY, use action='maximize', activate_after=true. Report the state and geometry from each.\n"
            "Leave the file open. Never discard edits. Show the actual results in a short HTML table with class='exec-report-table'. End with END-RESPONSE."
        ),
    ),
    105: (
        (
            'Run the 3D BRIDGES - GUIDED FIRST CONTACT wizard with me. Before you send anything, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox. This is a guided, hands-on wizard: you perform exactly ONE action, then you STOP and WAIT for me to reply before you do anything else. Do NOT run ahead, do NOT batch two actions into one turn, do NOT plan the whole run and execute it unattended. If I do not reply, you wait.\n'
            '\n'
            'RULES FOR THE WHOLE WIZARD (read once, obey every turn):\n'
            '- ONE action per turn. After each action, print (a) what you just did, (b) the raw status you got back, (c) exactly what I should type back, then STOP and wait for me.\n'
            '- The only tools you may use are chat_agent_blenderer (Blender MCP add-on socket) and chat_agent_unrealer (Unreal MCP at 127.0.0.1:55557). Do NOT use chat_agent_executer, chat_agent_pythonxer, execute_command or acp_spawn anywhere in this wizard.\n'
            '- Everything here is SAFE and additive: we read, we add ONE probe object, we take a screenshot. We never delete, never overwrite, never save over my level, never touch a remote host.\n'
            "- If a step comes back with status='error', do NOT abort the wizard and do NOT retry in a loop. Report the error verbatim, tell me the one-line fix, and ask me whether to SKIP that engine and continue.\n"
            "- Never claim a step succeeded unless you actually read an ok status out of the INI_SECTION_BLENDERER / INI_SECTION_UNREALER block in the run's log_excerpt.\n"
            '\n'
            'STEP 1 - Ask me first, run nothing.\n'
            'Ask me which 3D app I have open right now and wait for my answer: I will reply exactly one of BLENDER, UNREAL, BOTH, or NEITHER. If I answer NEITHER, tell me to open Blender (with the Blender MCP add-on enabled, Online access on, server started) or an Unreal Engine 5 project (its UnrealMCP plugin auto-binds 127.0.0.1:55557 when the editor starts), then wait for me to reply READY. Do not call any tool in this step.\n'
            '\n'
            'STEP 2 - Probe Blender (only if I said BLENDER or BOTH; otherwise say you are skipping it and go to Step 3).\n'
            'Make ONE call: chat_agent_blenderer with request "Run Blender command with command=\'ping\'". Report the status and, on ok, the Blender version string and the scene name, both verbatim. Then STOP and wait for me to reply READY.\n'
            '\n'
            'STEP 3 - Probe Unreal (only if I said UNREAL or BOTH; otherwise say you are skipping it and go to Step 6).\n'
            'Make ONE call: chat_agent_unrealer with request "Run Unreal command with command=\'get_current_level\'". Report the level name and the actor count verbatim - this is our BEFORE baseline. If it errors, tell me the listener is probably not bound and that I should check the UE Output Log for \'UnrealMCP listening on 127.0.0.1:55557\'. Then STOP and wait for me to reply READY.\n'
            '\n'
            'STEP 4 - Add one harmless probe object to the Unreal level.\n'
            'Make ONE call: chat_agent_unrealer with request "Run Unreal command with command=\'spawn_actor\' and params.name=\'HelloTlamatini_Cube\' and params.type=\'StaticMeshActor\' and params.location=[0,0,250] and params.rotation=[0,0,0]". Report the status verbatim. Tell me a freshly spawned StaticMeshActor has no mesh yet, so in the viewport it appears as a bare actor - that is expected and NOT an error. Then ask me to look at my Unreal World Outliner and reply READY once I can see HelloTlamatini_Cube in the list. WAIT for that.\n'
            '\n'
            'STEP 5 - Look at what we changed.\n'
            "Make ONE call: chat_agent_unrealer with command='take_screenshot', passing as params.filepath an absolute path INSIDE Tlamatini's own Temp directory (the Temp folder at the application root - the system prompt gives you its absolute path; never write to C:/Temp or the system temp), with the filename hello_tlamatini_first_contact.png. Report the saved path the plugin returns. Then ask me to open that .png and reply with one line describing what I see. WAIT for my reply.\n"
            '\n'
            'STEP 6 - Close the wizard.\n'
            "Emit a compact HTML table with class='exec-report-table' titled 'First Contact - Run Report', one row per tool call actually made, columns: step, engine (blender|unreal), command, status (verbatim, never re-classified), headline. Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a). Under it print one line summarising: blender ok|error|skipped, unreal ok|error|skipped, the level name, the actor count before, and the screenshot path. Finally tell me, in one sentence each, which prompt in this section to run next: the Blender Forge demo if only Blender answered, the Unreal Snapshot demo if only Unreal answered, and - if I have no Unreal project at all - the Unreal 5.8 project scaffolder prompt first.\n"
            '\n'
            'Cleanup note (informational, NOT a step): this wizard leaves exactly one artifact behind, the actor HelloTlamatini_Cube, and it deliberately does NOT save the level, so simply closing without saving discards it; otherwise right-click it in the World Outliner and delete it yourself.\n'
            '\n'
            'End: END-RESPONSE.'
        ),
        (
            'Run the 3D BRIDGES - GUIDED FIRST CONTACT wizard with me. Before you send anything, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox. This is a guided, hands-on wizard: you perform exactly ONE action, then you STOP and WAIT for me to reply before you do anything else. Wait for my reply, do NOT batch two actions into one turn, do NOT plan the whole run and execute it unattended. If I do not reply, you wait.\n'
            '\n'
            'RULES FOR THE WHOLE WIZARD (read once, obey every turn):\n'
            '- ONE action per turn. After each action, print (a) what you just did, (b) the raw status you got back, (c) exactly what I should type back, then STOP and wait for me.\n'
            '- The only tools you may use are chat_agent_blenderer (Blender MCP add-on socket) and chat_agent_unrealer (Unreal MCP at 127.0.0.1:55557). Do NOT use chat_agent_executer, chat_agent_pythonxer, execute_command or acp_spawn anywhere in this wizard.\n'
            '- Everything here is SAFE and additive: we read, we add ONE probe object, we take a screenshot. We never delete, never overwrite, never save over my level, never touch a remote host.\n'
            "- If a step comes back with status='error', do NOT abort the wizard and do NOT retry in a loop. Report the error verbatim, tell me the one-line fix, and ask me whether to SKIP that engine and continue.\n"
            "- Never claim a step succeeded unless you actually read an ok status out of the INI_SECTION_BLENDERER / INI_SECTION_UNREALER block in the run's log_excerpt.\n"
            '\n'
            'STEP 1 - Ask me first, run nothing.\n'
            'Ask me which 3D app I have open right now and wait for my answer: I will reply exactly one of BLENDER, UNREAL, BOTH, or NEITHER. If I answer NEITHER, tell me to open Blender (with the Blender MCP add-on enabled, Online access on, server started) or an Unreal Engine 5 project (its UnrealMCP plugin auto-binds 127.0.0.1:55557 when the editor starts), then wait for me to reply READY. Do not call any tool in this step.\n'
            '\n'
            'STEP 2 - Probe Blender (only if I said BLENDER or BOTH; otherwise say you are skipping it and go to Step 3).\n'
            'Make ONE call: chat_agent_blenderer with request "Run Blender command with command=\'ping\'". Report the status and, on ok, the Blender version string and the scene name, both verbatim. Then STOP and wait for me to reply READY.\n'
            '\n'
            'STEP 3 - Probe Unreal (only if I said UNREAL or BOTH; otherwise say you are skipping it and go to Step 6).\n'
            'Make ONE call: chat_agent_unrealer with request "Run Unreal command with command=\'get_current_level\'". Report the level name and the actor count verbatim - this is our BEFORE baseline. If it errors, tell me the listener is probably not bound and that I should check the UE Output Log for \'UnrealMCP listening on 127.0.0.1:55557\'. Then STOP and wait for me to reply READY.\n'
            '\n'
            'STEP 4 - Add one harmless probe object to the Unreal level.\n'
            'Make ONE call: chat_agent_unrealer with request "Run Unreal command with command=\'spawn_actor\' and params.name=\'HelloTlamatini_Cube\' and params.type=\'StaticMeshActor\' and params.location=[0,0,250] and params.rotation=[0,0,0]". Report the status verbatim. Tell me a freshly spawned StaticMeshActor has no mesh yet, so in the viewport it appears as a bare actor - that is expected and NOT an error. Then ask me to look at my Unreal World Outliner and reply READY once I can see HelloTlamatini_Cube in the list. WAIT for that.\n'
            '\n'
            'STEP 5 - Look at what we changed.\n'
            "Make ONE call: chat_agent_unrealer with command='take_screenshot', passing as params.filepath an absolute path INSIDE Tlamatini's own Temp directory (the Temp folder at the application root - the system prompt gives you its absolute path; never write to C:/Temp or the system temp), with the filename hello_tlamatini_first_contact.png. Report the saved path the plugin returns. Then ask me to open that .png and reply with one line describing what I see. WAIT for my reply.\n"
            '\n'
            'STEP 6 - Close the wizard.\n'
            "Emit a compact HTML table with class='exec-report-table' titled 'First Contact - Run Report', one row per tool call actually made, columns: step, engine (blender|unreal), command, status (verbatim, never re-classified), headline. Keep every body cell light-background with dark text (background:#ffffff;color:#0f172a). Under it print one line summarising: blender ok|error|skipped, unreal ok|error|skipped, the level name, the actor count before, and the screenshot path. Finally tell me, in one sentence each, which prompt in this section to run next: the Blender Forge demo if only Blender answered, the Unreal Snapshot demo if only Unreal answered, and - if I have no Unreal project at all - the Unreal 5.8 project scaffolder prompt first.\n"
            '\n'
            'Cleanup note (informational, NOT a step): this wizard leaves exactly one artifact behind, the actor HelloTlamatini_Cube, and it deliberately does NOT save the level, so simply closing without saving discards it; otherwise right-click it in the World Outliner and delete it yourself.\n'
            '\n'
            'End: END-RESPONSE.'
        ),
    ),
    106: (
        (
            'Run the MEDIA &amp; VOICE GUIDED FIRST STEPS wizard - this one is INTERACTIVE. Before sending, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox (leave ACPX, Ask Execs and Add-internet-context unticked).\n'
            '\n'
            "HOW THIS WIZARD WORKS (non-negotiable): you perform EXACTLY ONE action per turn, then you STOP and WAIT for me. After every single action you must end your turn with a short line telling me exactly what to reply - 'Reply READY to continue', or 'Reply the transcript you saw', or 'Reply SKIP if you have no microphone'. Do NOT chain two actions in one turn. Do NOT run ahead. Do NOT assume my answer. If I reply SKIP, acknowledge it, mark that step as skipped, and move on to the next step on my NEXT reply.\n"
            '\n'
            'You may use ONLY these three wrapped tools, one per step: chat_agent_talker, chat_agent_whisperer, chat_agent_camcorder. Do NOT use chat_agent_executer, chat_agent_pythonxer, acp_spawn or any other tool. Everything here is SAFE: it plays a short sound, records a few seconds of my own mic, and takes one photo with my own webcam. Nothing is deleted, nothing is sent to anyone.\n'
            '\n'
            'VOICE RULE (by design, non-negotiable): you are FEMALE and you speak ONLY with a female voice - tara (preferred), leah, jess, mia or zoe.\n'
            '\n'
            "TURN 0 (no tool call): print one short HTML banner titled 'MEDIA &amp; VOICE - GUIDED FIRST STEPS', list the four steps you are about to walk me through in one line each (1 hear your voice, 2 check my speakers, 3 record my microphone, 4 take one webcam photo), and tell me: 'Reply READY when you want to start with Step 1.' Then STOP.\n"
            '\n'
            'TURN 1 - after I reply READY: call chat_agent_talker EXACTLY ONCE with request "Speak with input_text=\'Hello Angela, this is my voice. Can you hear me?\' and voice=\'tara\'". Then, from the INI_SECTION_TALKER block in the run\'s log_excerpt, report verbatim: voice, gender, status (spoken | saved | tokens_only | error), audio_seconds and output_path. If status is tokens_only, say plainly that this is a documented degraded mode (no vocoder or no reachable Ollama), NOT a failure. Then ask: \'Did you HEAR me? Reply YES or NO.\' Then STOP.\n'
            '\n'
            "TURN 2 - after I answer YES or NO: do NOT call any tool. If I said YES, confirm the speaker path works and name the saved WAV. If I said NO, give me exactly ONE thing to check first (speaker volume / default output device / whether status was tokens_only), and nothing more. Either way finish with: 'Reply READY to move to Step 3 - your microphone.' Then STOP.\n"
            '\n'
            'TURN 3 - after I reply READY: tell me in ONE sentence that you are about to record 10 seconds of my microphone and that I should speak a short sentence out loud while it runs. Then call chat_agent_whisperer EXACTLY ONCE with request "Transcribe with input_source=\'mic\' and record_seconds=10 and engine=\'faster-whisper\' and model=\'base\' and device=\'auto\'". From the INI_SECTION_WHISPERER block report verbatim: engine, model, device (cuda/cpu), language, status (transcribed | empty | engine_unavailable | error), word_count and transcript_path, and quote the recognized text in a blockquote (or \'(no speech detected)\'). If status is engine_unavailable, say plainly that faster-whisper is not installed and no cloud key is set - give the one-line fix \'pip install faster-whisper\' - and treat it as a documented degraded mode, NOT a failure. Then ask: \'Did I transcribe you correctly? Reply YES, or paste what you actually said.\' Then STOP.\n'
            '\n'
            "TURN 4 - after I answer: do NOT call any tool. In two lines at most, compare what I said with what you heard and say whether the microphone path is working. Then finish with: 'Reply READY for the last step - one webcam photo.' Then STOP.\n"
            '\n'
            'TURN 5 - after I reply READY: call chat_agent_camcorder EXACTLY ONCE with request "Capture with capture_mode=\'photo\' and camera_index=0 and warmup_seconds=1". From the INI_SECTION_CAMCORDER block report verbatim: media_type, camera_index, resolution, output_path. Then ask: \'Open that file and tell me - do you see yourself? Reply YES or NO.\' Then STOP.\n'
            '\n'
            "TURN 6 - after I answer: do NOT call any tool. Render ONE final HTML table with class='exec-report-table' titled 'Media &amp; Voice - Readiness Report' with columns step, agent, status, evidence - one row per step actually attempted (Talker, Whisperer, Camcorder), every value verbatim from the INI_SECTION_* blocks, plus any step I marked SKIP shown as skipped. Light body cells (background:#ffffff;color:#0f172a), green tint for a working path, amber tint for a documented degraded mode (tokens_only / engine_unavailable), and NEVER re-classify a value. Underneath, print one closing line naming which of my three media paths (speakers / microphone / webcam) are ready, and point me at the next prompts in this section: 'Tlamatini Speaks' for the full voice demo, 'Tlamatini Listens' for the full transcription demo. End: END-RESPONSE."
        ),
        (
            'Run the MEDIA &amp; VOICE GUIDED FIRST STEPS wizard - this one is INTERACTIVE. Before sending, tick BOTH the Multi-Turn checkbox AND the Step-by-Step checkbox (leave ACPX, Ask Execs and Add-internet-context unticked).\n'
            '\n'
            "HOW THIS WIZARD WORKS (non-negotiable): you perform EXACTLY ONE action per turn, then you STOP and WAIT for me. After every single action you must end your turn with a short line telling me exactly what to reply - 'Reply READY to continue', or 'Reply the transcript you saw', or 'Reply SKIP if you have no microphone'. Do NOT chain two actions in one turn. Wait for my reply. Do NOT assume my answer. If I reply SKIP, acknowledge it, mark that step as skipped, and move on to the next step on my NEXT reply.\n"
            '\n'
            'You may use ONLY these three wrapped tools, one per step: chat_agent_talker, chat_agent_whisperer, chat_agent_camcorder. Do NOT use chat_agent_executer, chat_agent_pythonxer, acp_spawn or any other tool. Everything here is SAFE: it plays a short sound, records a few seconds of my own mic, and takes one photo with my own webcam. Nothing is deleted, nothing is sent to anyone.\n'
            '\n'
            'VOICE RULE (by design, non-negotiable): you are FEMALE and you speak ONLY with a female voice - tara (preferred), leah, jess, mia or zoe.\n'
            '\n'
            "TURN 0 (no tool call): print one short HTML banner titled 'MEDIA &amp; VOICE - GUIDED FIRST STEPS', list the four steps you are about to walk me through in one line each (1 hear your voice, 2 check my speakers, 3 record my microphone, 4 take one webcam photo), and tell me: 'Reply READY when you want to start with Step 1.' Then STOP.\n"
            '\n'
            'TURN 1 - after I reply READY: call chat_agent_talker EXACTLY ONCE with request "Speak with input_text=\'Hello Angela, this is my voice. Can you hear me?\' and voice=\'tara\'". Then, from the INI_SECTION_TALKER block in the run\'s log_excerpt, report verbatim: voice, gender, status (spoken | saved | tokens_only | error), audio_seconds and output_path. If status is tokens_only, say plainly that this is a documented degraded mode (no vocoder or no reachable Ollama), NOT a failure. Then ask: \'Did you HEAR me? Reply YES or NO.\' Then STOP.\n'
            '\n'
            "TURN 2 - after I answer YES or NO: do NOT call any tool. If I said YES, confirm the speaker path works and name the saved WAV. If I said NO, give me exactly ONE thing to check first (speaker volume / default output device / whether status was tokens_only), and nothing more. Either way finish with: 'Reply READY to move to Step 3 - your microphone.' Then STOP.\n"
            '\n'
            'TURN 3 - after I reply READY: tell me in ONE sentence that you are about to record 10 seconds of my microphone and that I should speak a short sentence out loud while it runs. Then call chat_agent_whisperer EXACTLY ONCE with request "Transcribe with input_source=\'mic\' and record_seconds=10 and engine=\'faster-whisper\' and model=\'base\' and device=\'auto\'". From the INI_SECTION_WHISPERER block report verbatim: engine, model, device (cuda/cpu), language, status (transcribed | empty | engine_unavailable | error), word_count and transcript_path, and quote the recognized text in a blockquote (or \'(no speech detected)\'). If status is engine_unavailable, say plainly that faster-whisper is not installed and no cloud key is set - give the one-line fix \'pip install faster-whisper\' - and treat it as a documented degraded mode, NOT a failure. Then ask: \'Did I transcribe you correctly? Reply YES, or paste what you actually said.\' Then STOP.\n'
            '\n'
            "TURN 4 - after I answer: do NOT call any tool. In two lines at most, compare what I said with what you heard and say whether the microphone path is working. Then finish with: 'Reply READY for the last step - one webcam photo.' Then STOP.\n"
            '\n'
            'TURN 5 - after I reply READY: call chat_agent_camcorder EXACTLY ONCE with request "Capture with capture_mode=\'photo\' and camera_index=0 and warmup_seconds=1". From the INI_SECTION_CAMCORDER block report verbatim: media_type, camera_index, resolution, output_path. Then ask: \'Open that file and tell me - do you see yourself? Reply YES or NO.\' Then STOP.\n'
            '\n'
            "TURN 6 - after I answer: do NOT call any tool. Render ONE final HTML table with class='exec-report-table' titled 'Media &amp; Voice - Readiness Report' with columns step, agent, status, evidence - one row per step actually attempted (Talker, Whisperer, Camcorder), every value verbatim from the INI_SECTION_* blocks, plus any step I marked SKIP shown as skipped. Light body cells (background:#ffffff;color:#0f172a), green tint for a working path, amber tint for a documented degraded mode (tokens_only / engine_unavailable), and NEVER re-classify a value. Underneath, print one closing line naming which of my three media paths (speakers / microphone / webcam) are ready, and point me at the next prompts in this section: 'Tlamatini Speaks' for the full voice demo, 'Tlamatini Listens' for the full transcription demo. End: END-RESPONSE."
        ),
    ),
}


def _index():
    revisions = dict(v1.REVISIONS)
    for key, rev in v1.REVISIONS.items():
        if rev.seed_id in CORRECTIONS:
            old, new = CORRECTIONS[rev.seed_id]
            if v1._digest(old) != rev.after:
                raise ValueError(f"Wrong starting text for prompt {rev.seed_id}")
            revisions[key] = replace(rev, after=v1._digest(new))
    return revisions


REVISIONS = _index()


def revised(content, revision, reverse=False):
    """Round-trip a pre-compact card through both shipped text revisions."""
    if revision.seed_id not in CORRECTIONS:
        return v1.revised(content, revision, reverse)
    old, new = CORRECTIONS[revision.seed_id]
    base = next(r for r in v1.REVISIONS.values() if r.seed_id == revision.seed_id)
    if reverse:
        return v1.revised(old, base, True) if content == new else content
    return new if v1._digest(content) == base.before else content


def title_for(category, rank, content):
    rev = REVISIONS.get((category, rank))
    if rev and content and v1._digest(content) == rev.after:
        return rev.title
    return v1.title_for(category, rank, content)


def apply_corrections(apps, schema_editor, reverse=False):
    rows = apps.get_model("agent", "Prompt").objects.using(schema_editor.connection.alias)
    # All affected cards were seeded by fixed ID. Never select a renamed,
    # hidden, moved, duplicated or locally edited card by content alone.
    for (category, rank), rev in REVISIONS.items():
        if rev.seed_id not in CORRECTIONS:
            continue
        old, new = CORRECTIONS[rev.seed_id]
        if reverse:
            old, new = new, old
        rows.filter(pk=rev.seed_id, promptName=rev.legacy_name or f"prompt-{rev.seed_id}",
                    hidden=False, category=category, sort_rank=rank,
                    promptContent=old).update(promptContent=new)
