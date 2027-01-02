# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Canvas, Interactor and configuration chapters shared by the PDF and deck."""


def editor_sections(section):
    return [
        *canvas_document_sections(section),
        section("torrent_workspace", "TORRENTER", "From a magnet to verified files",
                "Chat, the Agentic Control Panel and XT share the account’s Jobs queue.",
                body=["Inspect the metadata and select file IDs. A job receipt lets you reconnect. Enable Wait for complete download in a flow when downstream nodes need the files.",
                      "A fifth magnet can wait for a metadata slot. Reuse its inspection ID. The verified manifest identifies the delivered copy in Downloads or the edition’s fallback folder."], deck_points=[
                    ('Inspect', 'Keep the inspection ID while queued.'),
                    ('Select', 'Choose the file IDs from the resolved metadata.'),
                    ('Follow', 'Reconnect with the Jobs job ID.'),
                    ('Verify', 'Read the delivered path and SHA-256 from the manifest.'),
                ]),
        section("torrent_erasure", "TORRENTER", "Review the files before erasing them",
                "Tlachihuani 1.15.1 shows working and delivered copies separately in XT.",
                body=[
                    "Remove record keeps every file. To erase files instead, stop one job and wait for delivery to finish. Choose Erase files… and leave the workspace open.",
                    "Within two minutes, open Review erasure in XT. Check the job ID, each full path and the size in bytes. Choose Authorize erasure only if you want to delete the entire list.",
                    "Torrenter checks the recorded folder, even if it used content_generated. It skips pre-existing files and deliveries it cannot prove it created. A changed destination or file stops the request before deletion begins.",
                    "An interruption may leave some files erased. Check the result and refresh the list before another attempt.",
                ], deck_points=[
                    ('Keep files', 'Remove record takes the job off the list and leaves its files in place.'),
                    ('Request', 'Stop one job, wait for delivery and choose Erase files…'),
                    ('Review in XT', 'Within two minutes, check the job ID, full paths and byte sizes.'),
                    ('Approve', 'Authorize erasure covers every listed copy. Check the result afterwards.'),
                ]),
        section("interaction_settings", "CONFIGURATION · v1.91.0", "Choose how she types and teaches",
                "Config → Live Editor & Terminater opens one shared dialog on the chat and control panels.",
                body=[
                    "Live Editor controls 40–250 WPM, a 0–3 second pause after each segment, teaching detail, "
                    "field suggestions, ghost text versus choices, and following the typed cursor. Manual "
                    "scrolling suspends following for that segment. Font, line numbers and wrapping affect "
                    "the real editor. Teaching detail instructs the model; exact wording still varies.",
                    "Standard and Guided learning presets populate a draft. Preview types and speaks a harmless "
                    "sample without editing files or executing commands. Save applies behavior to the next action. "
                    "Cancel, Escape and Close discard the draft. Stop, mute and current-tab editor access are immediate.",
                ], points=[
                    ("Pace", "Separate speeds or a linked 40–250 WPM setting; no instant typing."),
                    ("Teaching", "Brief, balanced or detailed guidance with optional local suggestions."),
                    ("Appearance", "Editor and terminal presentation saved per account/browser."),
                    ("Account", "Behavior persists on the server; concurrent saves detect revision conflicts."),
                ]),
        section("terminal_settings", "TERMINATER SETTINGS", "A command follows the learner's controls",
                "One TerminalHub resolves account preferences across chat, ACP, Prompt Flow and browser actions.",
                body=[
                    "Choose 20–250 WPM, an available default shell, advisor for new terminals, a command wait "
                    "window, a no-output threshold and a user handoff wait. Shell and advisor defaults affect "
                    "new terminals. A wait timeout does not kill the process. Layout, font and cursor changes "
                    "apply to existing views; resized prompts retain honest screen-based read-back.",
                    "I always press Enter prevents automated submission, including aliases, encoded text and "
                    "control characters; the user's keyboard still works. New flows can use account defaults. "
                    "Older flow files retain explicit values. Manual Enter and narration remain account choices, "
                    "and typed chat preserves a shell explicitly requested by the task.",
                ], points=[
                    ("Type", "One key at a time, 20–250 WPM; no paste or instant mode."),
                    ("Submit", "Task-controlled execution or user-only Enter enforced by the hub."),
                    ("Wait", "Command, no-output and handoff windows have separate meanings."),
                    ("Inherit", "use_my_defaults applies account preferences without rewriting older flows."),
                ]),
        section("interaction_voice", "COMMAND AND LESSON VOICE", "Hear the step before the first key",
                "Narration uses the existing browser voice and a shared, cancellable speech queue.",
                body=[
                    "Enable narration independently for Terminater commands and Live Editor segments. Choose "
                    "an explanation, literal command/code or both, spoken before, during or after typing. When "
                    "waiting before typing is enabled, a real speech-completion receipt or explicit skip is "
                    "required. An unavailable voice offers Continue without voice or Stop.",
                    "A single focused account tab speaks each terminal event. Receipts belong to that exact "
                    "connection; disconnect, Stop and the bounded deadline can cancel before any key. A reconnect "
                    "never replays a command. Secret-marked text and user handoff values are excluded. Outcome "
                    "notices describe command-action status without reading terminal output aloud.",
                ], points=[
                    ("Shared voice", "Reuse voice choice, rate, volume and pitch from Config → Voice."),
                    ("Priority", "Global mute and microphone listening override narration."),
                    ("Timing", "Before/during/after; optional completion before typing."),
                    ("Control", "Escape stops speech; Ctrl+Shift+M toggles global mute."),
                ]),
        section("canvas_edit", "CANVAS EDITOR · v1.97.0", "Edit the document you are discussing",
                "A local CodeMirror 6 editor keeps text, code, JSON and Markdown Source editable in the chat canvas.",
                body=[
                    "Open or drop a file, make a change, and use the filename bar: Save, Save as, Undo, Redo, "
                    "Find/replace and Wrap. Copy and Use as context take the edited source. Ctrl/Cmd+S saves; "
                    "Ctrl/Cmd+Shift+S chooses a destination. Tab normally navigates; Ctrl+[ and Ctrl+] indent.",
                    "Markdown Preview is sanitized with the existing Marked/DOMPurify renderer. Source and Preview "
                    "share one buffer and undo history. HTML and SVG remain text, never an active web page. PDFs "
                    "remain read-only viewers and export their original bytes; flows and images keep their own routes.",
                    "Open and drop add documents without replacing other buffers. The dirty marker survives "
                    "failed or cancelled saves; closing or refreshing edited documents requires confirmation. "
                    "Unsaved text lives in memory, so save before closing. Automatic sizing "
                    "reserves 320 CSS pixels for the canvas and wraps controls; manual splits remain the user's choice.",
                ], points=[
                    ("Independent documents", "Each tab owns its buffer, undo history, revision and save target."),
                    ("Markdown", "Editable source and sanitized preview preserve undo history."),
                    ("Controls", "Save, Save as, Undo/Redo, Find/replace and Wrap."),
                    ("Layout", "A reserved canvas width and an editor that fills its available height."),
                ]),
        section("canvas_save", "NATIVE SAVING", "Save into the project folder you choose",
                "The local native Windows picker makes Downloads optional.",
                body=[
                    "Save uses a browser-granted writable handle or an already authorized native destination. "
                    "Without one, it asks. Save as and the navbar Save open a native Windows Save As dialog on "
                    "a local connection; subsequent toolbar Save writes there and Refresh reads it. PDF exports "
                    "stay copies. Remote browsers need their own supported File System Access picker.",
                    "A complete revision check refuses external changes. Writes stage on the destination volume, "
                    "flush and recheck before replacement. ReplaceFileW preserves existing Windows security, named "
                    "streams and creation time; partial failure retains a recoverable original. The protected "
                    "database backup/restore path is unchanged.",
                    "Unedited files keep exact bytes. Edited files retain encoding/BOM and existing line endings; "
                    "new lines use the original first terminator. UTF-8 and BOM-marked UTF-16 are decoded strictly. "
                    "Malformed/binary data is refused. Text editing and native saving are limited to 64 MiB.",
                ], points=[
                    ("Choose", "Native Save As to any writable local folder."),
                    ("Authorize", "Account/session-bound capability; 12 idle hours, lost on restart."),
                    ("Compare", "External disk changes refuse overwrite; Save As keeps a separate copy."),
                    ("Preserve", "Encoding, BOM, line endings and existing Windows metadata."),
                ]),
        section("interactor_tutor", "INTERACTOR · v1.90.0", "Teach inside the live, unsaved document",
                "Interactor is a module and a built-in tool, not a workflow agent or a terminal.",
                body=[
                    "Enable Multi-Turn, Interactor in Configure MCPs/Tools and Live editor above the canvas. "
                    "Ask: Help me create a Dockerfile for a Java servlet application using your text editor; "
                    "teach one step at a time. The English/Spanish editor aliases are taught in prompt.pmt.",
                    "First read the exact current buffer, selection, document ID and revision. With no requested "
                    "path, new creates an empty file under Temp/interactor/<account>/<random>/ using the requested "
                    "filename. Existing files are never overwritten. Tlamatini types a short known segment, then "
                    "guide hands the next field to the learner and prevents further mutations in that turn.",
                    "Continue and Another hint send normal tutoring requests. Explain selection uses a separate "
                    "read-only request: it captures unsaved ranges without depending on chat checkboxes or Live "
                    "editor, and preserves the draft. Typing does not save or execute code. The ordinary Use as "
                    "context snapshot remains separate from Interactor's fresh reads.",
                ], points=[
                    ("Read", "Exact unsaved text and selection, never a stale disk substitute."),
                    ("Type", "One small visible teaching segment; one undoable edit."),
                    ("Hand over", "Explain the learner's next field, then stop tool mutations."),
                    ("Review", "Continue starts a fresh read in a new chat turn."),
                ]),
        section("interactor_latency", "TUTOR COMPLETION", "Immediate help while the learner types",
                "The model plans the next field once; local matching avoids a model request on every keystroke.",
                body=[
                    "Ghost text appears only for a matching prefix among bounded choices prepared for the current "
                    "field. Tab accepts, Ctrl+Right accepts a word and Escape dismisses. Suggestions are optional; "
                    "the learner can write an alternative value. This is contextual teaching support, not a claim "
                    "of unrestricted predictive autocomplete or vendor benchmark latency.",
                    "User input, selection, Stop, Escape, chat cancellation and disconnect interrupt AI typing. "
                    "The typed prefix stays editable. A temporarily hidden or occluded browser tab pauses the same action "
                    "for up to two extra minutes and resumes at the exact next character when visible. Timeout "
                    "never replays a partial edit. Switching Markdown to Preview or hiding the canvas returns control.",
                    "Live tutoring accepts at most 262,144 UTF-16 units and checks document/revision before "
                    "mutations. A smaller configured tool-result/context budget can refuse the receipt. Oversized "
                    "content is refused explicitly, never truncated into misleading context.",
                ], points=[
                    ("Local matching", "Prepared field choices; no model call per key."),
                    ("Optional", "Accept a suggestion, take one word, dismiss it or type your own value."),
                    ("User priority", "Interruptions preserve the typed prefix and invalidate stale work."),
                    ("Honest latency", "New questions still wait on chat/model processing."),
                ]),
    ]


def canvas_document_sections(section):
    return [
        section("canvas_documents", "MULTI-DOCUMENT CANVAS · v1.97.0", "Keep the whole task beside the conversation",
                "Open up to 32 documents in one Canvas; switching tabs does not change the chat context.",
                body=[
                    "Open, drop and generated text add tabs. Each document keeps its own text, undo/redo, "
                    "selection, scroll, encoding, revision and authorized destination. Identical basenames "
                    "remain separate documents. Save applies to the active file; other dirty tabs keep their asterisk.",
                    "Markdown retains its Source/Preview state. Each PDF retains its viewer, page, zoom, "
                    "rotation and scroll state. PDFs remain read-only and Save as exports original bytes. "
                    "Opening a document is neither a disk save nor a request to include it in the conversation.",
                    "A late save cannot silently clear newer edits. Pending saves block document switches; "
                    "cancelled or failed writes preserve dirty buffers. Generated text starts unsaved. "
                    "Tabs and unsaved edits are memory state, not crash recovery or a restored browser session.",
                ], points=[
                    ("32 tabs", "Keep text, source and PDF documents together without replacing buffers."),
                    ("Per document", "Independent undo, selection, view state and save destination."),
                    ("Save", "Write the active document; retain every other dirty indicator."),
                    ("PDF", "Keep the viewer state and export the unchanged original bytes."),
                ]),
        section("canvas_context_set", "EXPLICIT CONTEXT", "Select the sources that guide the answer",
                "Use as context selects a confirmed snapshot, independently of the active document.",
                body=[
                    "Open A, B and C. Select Use as context on A, then B: the selected set contains A and B; "
                    "opening or activating C does not add it. Tab badges and the context strip identify the "
                    "selected documents. Closing an editor tab keeps its selected snapshot until explicitly removed.",
                    "Editing a selected file, renaming a text document through Save as or refreshing a PDF marks the "
                    "snapshot as older. Update context explicitly replaces that snapshot. Remove one entry "
                    "without discarding the rest. PDF preparation asks about images, unchecked by default, "
                    "and uses an account-bound prepared token; reading a PDF alone prepares no chat context.",
                    "The server accepts up to 32 selected snapshots atomically within a shared 32 MiB UTF-8 "
                    "budget, including document labels. "
                    "A rejected update preserves the last confirmed set. Disconnect clears confirmed tab "
                    "indicators and reports uncertainty while preserving buffers; a late reply cannot certify "
                    "a newer selection. Confirm the restored context before relying on it.",
                ], points=[
                    ("Select", "Only explicit selections enter the shared context package."),
                    ("Recognize", "Tab badges and the context strip show the confirmed documents."),
                    ("Update", "An older snapshot stays older until Update context succeeds."),
                    ("Remove", "Remove one snapshot; closing its editor is a separate action."),
                ]),
        section("canvas_context_example", "THREE DOCUMENTS, TWO SOURCES", "Open is not the same as selected context",
                "Keep notes.md, main.py and manual.pdf open; only notes.md and manual.pdf guide this chat.",
                body=[
                    "Use as context on notes.md, then prepare manual.pdf with images unchecked and confirm. "
                    "Wait for the server acknowledgement before treating the new set as active. Switching "
                    "to main.py leaves it available for editing without adding it to the selected context.",
                    "Editing notes.md marks its selected snapshot as older. The confirmed old snapshot stays "
                    "in use until Update context succeeds; removing manual.pdf removes only that source.",
                ], visual="steps", visual_data={"steps": [
                    ("Open three", "notes.md + main.py + manual.pdf retain independent tabs and view state."),
                    ("Select two", "notes.md + manual.pdf enter the confirmed context set after acknowledgement."),
                    ("Edit freely", "main.py stays open but unselected. Edits to notes.md mark its context snapshot older."),
                    ("Update explicitly", "Update notes.md to replace its snapshot, or remove manual.pdf without clearing notes.md."),
                ]}, deck="visual"),
        section("canvas_navigation", "NAVIGATION AND UNSAVED WORK", "Switch documents and keep a clear exit warning",
                "Canvas shortcuts act inside the Canvas; browser shortcuts remain controlled by the browser.",
                body=[
                    "Click a document tab, or use Alt+PageUp and Alt+PageDown while focus is inside the Canvas, "
                    "including its active PDF viewer. Ctrl+Tab and Ctrl+Shift+Tab work only if the browser "
                    "delivers them. Windows Chrome reserves physical Ctrl+Tab for browser tabs; use the Alt shortcut there.",
                    "An asterisk marks every unsaved document, including inactive tabs. Closing a dirty tab "
                    "asks before discarding it. Leaving or reloading the page requests the browser's standard "
                    "warning whenever any tab is dirty or a save is pending. The browser decides whether to "
                    "show that warning, and the user can still leave or force-close it.",
                    "Save each edited file to persistent storage before leaving. No page can guarantee recovery "
                    "after a crash, forced exit or discarded browser warning. Keyboard events outside the Canvas "
                    "and messages from hidden PDF viewers do not switch its documents.",
                ], points=[
                    ("Navigate", "Click tabs or use Alt+PageUp / Alt+PageDown inside Canvas."),
                    ("Browser limit", "Ctrl+Tab cannot be stolen from Chrome's own tab navigation."),
                    ("Dirty marker", "Every unsaved tab shows an asterisk, even in the background."),
                    ("Leave safely", "Save all edited files; the browser owns the final departure warning."),
                ]),
        section("interactor_documents", "LIVE EDITOR ACROSS DOCUMENTS", "Teach in one file, then continue in another",
                "Interactor keeps account connection identity separate from each Canvas document ID.",
                body=[
                    "documents lists IDs, names, revisions, active/dirty/context flags and document kinds; "
                    "it does not expose file contents, host paths or write capabilities. read obtains the "
                    "current document and revision. activate names an exact target_document_id and returns "
                    "a verified target snapshot before the next type action can edit that document.",
                    "Switching preserves the source's unsaved edits. Interactor can open or create a text "
                    "document while a PDF is active; the PDF and other tabs remain open. Tool-origin activation "
                    "continues the same lesson. A manual tab switch gives control back to the user and interrupts "
                    "ongoing typing; stale commands cannot cross document or revision boundaries.",
                    "Explain selection reads the active document's exact unsaved ranges independently of "
                    "the selected chat-context snapshots. Live Editor permission, Stop, cancellation, Ask Execs "
                    "and native file authorization retain their existing responsibilities.",
                ], points=[
                    ("Discover", "documents lists metadata; read captures the active source revision."),
                    ("Activate", "Choose the exact document ID and verify the returned target."),
                    ("Continue", "Type into that target while retaining the other buffers."),
                    ("Take over", "A manual switch interrupts typing and preserves the written prefix."),
                ]),
    ]


def bridge_section(section):
    return section("interactor_architecture", "LIVE EDITOR BRIDGE", "One connection, distinct document identities",
                   "An authenticated browser connection carries exact document IDs and revisions for every action.",
                   points=[
                       ("Browser", "Canvas tabs retain independent editors and PDF viewers; the active document supplies the receipt."),
                       ("Transport", "ws/interactor/ authenticates the session and exact Origin/Host; the server issues tab identity."),
                       ("Tool context", "ContextVar carries connection/account/session identity; documents/read/activate select exact buffers."),
                       ("Hub", "Bounded queues, command IDs, deadlines, revision checks and full-buffer verification."),
                       ("Persistence", "Ask Execs gates new/save; loopback host access uses the existing path and file-capability guards."),
                       ("Carriage", "Migration 0218, tool_gate_table, prompt rules, frozen modules and offline source/static inventories."),
                   ], deck="list")


def wizard_section(section):
    return section("wizard_intent", "ACCOUNT WIZARD", "Create the account in this running instance",
                   "The known catalog card uses a native console handler rather than a model-generated command.",
                   body=[
                       "The handler launches createuserconsole, a narrow subclass of Django createsuperuser, "
                       "with the current runtime and database using shell=False. Normal account, duplicate-name "
                       "and password validation remain. Customized cards are preserved.",
                       "Chat yields while the user enters username, optional email and password in the owned "
                       "console. Passwords are neither chat content nor command arguments. Authentication, "
                       "Ask Execs, cancellation and owned-process identity remain enforced.",
                       "DONE/HECHO checks the newly persisted administrative account before reporting completion. "
                       "Username and status followups belong only to that wizard conversation; successful "
                       "completion retires its state. An email field or completion reply is not notification consent.",
                       "On November 9, the final visible cohorts created and authenticated ten English and ten "
                       "Spanish accounts, passing all 260 acceptance assertions. These are source-run results, "
                       "separate from installed-package acceptance.",
                   ], points=[
                       ("Launch", "Use the exact known card, current runtime and database; no model-built command."),
                       ("Input", "Keep username, optional email and password in the owned console."),
                       ("Confirm", "Verify the new administrative account after DONE/HECHO."),
                       ("Authorize", "Keep Ask Execs and cancellation; notification needs a separate request."),
                   ])


def release_sections(section, facts):
    return [
        section("release253", f"RELEASED · v{facts['version']}", "Tlamatini knows Tlachihuani 1.15.1",
                "The guides for XT, HandGI and Flow Pills travel inside Tlamatini.",
                body=[
                    "Ask how to erase a download, connect your xaiht.org accounts or update Tlachihuani. "
                    "Tlachihuani-Controller answers with the current steps and the real button names, in the chat, "
                    "in Compact mode and in your flows.",
                    "Tlachihuani is installed separately. Update it to 1.15.1 to review the files in XT before "
                    "they are erased. Updating Tlamatini from 2.5.2 adds no agents, tools, settings or migrations.",
                ], deck_points=[
                    ("Erase a download", "Review each path and size in XT first."),
                    ("Accounts", "XT keeps up to eight connected on one PC."),
                    ("Update", "Check the ZIP, remove the old version, install the new one."),
                    ("Camera", "Pause hand control or turn the camera off."),
                ]),
        section("release252", f"RELEASED · v{facts['version']}", "Work that is still going on is never cut",
                "A copy, a build or a download can take hours or days.",
                body=[
                    "Tlamatini stops a program only when two things are true: its limit has passed, and for three "
                    "minutes the program and everything it started wrote nothing, used no processor and moved no "
                    "data. Work on another machine, such as SSH, Docker or kubectl, has 24 hours of silence.",
                    "A limit that you name in the chat or set on the agent is exact. A program without an end, such "
                    "as ping -t, stops only with Cancel or Stop. When a program is stopped, everything it started is "
                    "stopped too, and the text written before is kept.",
                ], deck_points=[
                    ("Still working", "It goes on, even for days."),
                    ("Really stuck", "Stopped after 3 quiet minutes."),
                    ("Your own limit", "Exact when you name it."),
                    ("No end", "Use Cancel or Stop."),
                ]),
        section("waitline", f"RELEASED · v{facts['version']}", "She shows what she is waiting for",
                "A long wait no longer looks like a hang.",
                body=[
                    "An agent can need many minutes. While Tlamatini waits for it, a line at the bottom of the chat "
                    "says about every 30 seconds which agent is working and for how long. When the agent's log says "
                    "how far it is, the line shows it too, for example image 1 of 2. After a quiet minute the line "
                    "says that the agent is quiet.",
                    "The line is not a message. It is never saved, the model does not read it, and it disappears when "
                    "the wait ends. The same text is in tlamatini.log, where each line about the size of a request "
                    "now carries the label of its own message.",
                ], deck_points=[
                    ("Who is working", "The agent's name and the time so far."),
                    ("How far it is", "For example, image 1 of 2."),
                    ("When it is quiet", "The line says so after a minute."),
                    ("Only a line", "Never saved and gone after the wait."),
                ]),
        section("release251", f"RELEASED · v{facts['version']}", "When the time is over, the program stops",
                "One limit for each kind of work, and it really ends the program.",
                body=[
                    "When an agent's program reaches its limit and shows no more work, Tlamatini stops that program and "
                    "everything it started, also in its own window. The stop comes within about two seconds, the text "
                    "written until then is kept, and the message names the limit. Three general entries in config.json "
                    "serve all the agents.",
                    "Long work is safe. A script that prints a line now and then counts as working, and a quiet step "
                    "inside it is left alone. A question in the chat does not close a running flow or the script of "
                    "another chat. In a flow, Undo right after Delete brings the agent back with its settings.",
                ], deck_points=[
                    ("It really stops", "The program and all it started."),
                    ("Three limits", "24 hours, 5 minutes or 30 minutes."),
                    ("One run", "Say another limit in the chat."),
                    ("Long scripts", "One printed line shows it works."),
                ]),
        section("release250", f"RELEASED · v{facts['version']}", "Tlachihuani-Controller knows and works Tlachihuani",
                "Ask Tlamatini about your phone, your hand signs or your flow pills.",
                body=[
                    "She answers from Tlachihuani's own guides, with the real button names, one instruction at a "
                    "time. She also does the steps that a program may do: she checks the phone connection, saves a "
                    "gesture, writes a flow pill or opens the right window.",
                    "A new gesture is saved switched off. She never reads or types a computer key, and what cannot be "
                    "undone is approved in Tlachihuani's own window. With Ask Execs off, she does not ask for "
                    "permission in the chat.",
                ], deck_points=[
                    ("Your phone", "She says what is missing and what to press."),
                    ("Your hands", "She makes and tests signs and gestures."),
                    ("Your flows", "She writes and runs flow pills."),
                    ("With Parametrizer", "It takes and hands over results."),
                ]),
        section("release241", f"RELEASED · v{facts['version']}", "She works her own page in every mode",
                "Talk or type, with every checkbox off: Tlamatini can still work her own chat page.",
                body=[
                    "In Voice Mode with Multi-Turn off, she now has Tlamatini-Controller. Say what you want on the "
                    "page, and she does it and tells you the result. In the typed chat, short orders such as "
                    "\"Tick ESPHomer again\" are understood too.",
                    "If she says that she cannot, or that something is done before it is, Tlamatini notices it and "
                    "makes her use the controller. For files, commands and other agents she offers to turn "
                    "Multi-Turn on.",
                ], deck_points=[
                    ("By voice", "She works her page while you talk to her."),
                    ("No box needed", "It works with every checkbox off."),
                    ("Honest", "She corrects a claim that is not true yet."),
                    ("Better hearing", "The Ear knows the names on the page."),
                ]),
        section("release240", f"RELEASED · v{facts['version']}", "Tlamatini-Controller works the chat page",
                "Ask Tlamatini in your own words, and she works her own page for you.",
                body=[
                    "Ask her to tick a box, open a menu, read your Usage or choose a model. Tlamatini-Controller "
                    "clicks the real control and then reads the page. A step counts as done only when the page "
                    "shows it.",
                    "It works with Multi-Turn on or off, in Compact mode and in your agent flows. It runs only "
                    "inside Tlamatini, one step at a time. It never answers an Ask Execs prompt, and it never "
                    "reads or writes a password.",
                ], deck_points=[
                    ("Your own words", "Boxes, menus, models and Usage."),
                    ("Checked", "A step counts when the page shows it."),
                    ("Always there", "Multi-Turn on or off, and Compact mode."),
                    ("In your flows", "Add it like any other agent."),
                ]),
        section("release232", f"RELEASED · v{facts['version']}", "She waits until the agent finishes",
                "An agent that uses a model on your own computer can need many minutes. Now she gives it that time.",
                body=[
                    "The wait for an agent has no fixed limit any more. It ends when the agent finishes. It also ends "
                    "after three minutes without any sign of life, and then Tlamatini tells you that the agent looks "
                    "stuck. A slow agent is not a stuck one: while Ollama works for it, it counts as alive.",
                    "A green row in the Exec Report now means that the work was done. An agent that did nothing, or "
                    "that only logged an error, gets a red row. One that has not ended reads RUNNING or STOPPED.",
                ], deck_points=[
                    ("Slow agents", "She waits until they finish."),
                    ("Stuck agents", "Three silent minutes end the wait."),
                    ("Your limit", "Change it in config.json; 0 turns it off."),
                    ("Exec Report", "Green only when the work was done."),
                ]),
        section("release210", f"RELEASED · v{facts['version']}", "Voice or text?",
                "Send the same question twice, first with Mic and then by typing.",
                body=[
                    "Ask “How did I send this message?” with Mic. You can edit the transcription before "
                    "sending it. Tlamatini still receives it as voice. Clear the draft and type the same "
                    "question to send it as text.",
                    "Talk (Ctrl+Alt+V) also requests a spoken reply. Each correction carries its own source. "
                    "The source stays out of saved messages and searches. Windows dictation (Win+H) arrives as text.",
                ], deck_points=[
                    ("Mic", "Review a transcript and send it as voice."),
                    ("Talk", "Use Ctrl+Alt+V for a spoken conversation."),
                    ("Text", "Clear the draft and type a new message."),
                    ("History", "Only your words are saved and searched."),
                ]),
        section("release200", f"RELEASED · v{facts['version']}", "Protect your files and drafts",
                "Choose cards 132 through 137 for file protection and signatures.",
                body=[
                    "KyberKeyGen creates separate key pairs for encryption and signing. KyberEncryptor and "
                    "KyberDecryptor protect and recover files. KyberSigner and KyberVerifSign sign and verify them. "
                    "KyberCertIssuer issues private certificates.",
                    "Existing workflows open with LegacyBufferKeys. For legacy buffers, update direct calls to "
                    "legacybufferkeys in MCP and chat_agent_legacybufferkeys in chat. "
                    "In Canvas, use Save as to preserve your draft when another application has edited the file.",
                ], deck_points=[
                    ("Encryption", "Create an ML-KEM-1024 pair to protect files."),
                    ("Signatures", "Sign and verify with a separate ML-DSA-87 pair."),
                    ("Migration", "Use LegacyBufferKeys for existing buffers."),
                    ("Canvas", "Save a copy if the file has changed on disk."),
                ]),
        section("release11050_soundgate", f"RELEASED · v{facts['version']}", "Voice Mode waits until you finish",
                "Past 5 seconds of speech, only the sound-gate silence ends a spoken turn.",
                body=[
                    "A spoken turn used to end after a short pause as soon as its last words looked finished: "
                    "a 34-second request was sent after a 0.9 s pause. Now, once you have spoken for 5 seconds, "
                    "the turn is a long request: a pause to think, or words that sound finished, no longer end "
                    "it; only the preset's sound-gate silence does (Quick 2.5 s, Balanced 3.5 s, Patient 5 s). "
                    "A short question still ends as before.",
                    "A turn may last three minutes (it was 60 s); then the words so far are written down. What "
                    "you say while she works is kept for up to three minutes (it was 30 s) and reaches her as "
                    "one message. The Ear, the page and the model keep up to 12,000 characters of one turn (they were cut "
                    "at 4,000, and at 400 while she works), and a turn longer than 30 s is transcribed with "
                    "timestamps, so no word is lost where Whisper cuts it.",
                ], deck_points=[
                    ("Long turns", "Past 5 s of speech, only the gate's silence ends it."),
                    ("Gate", "Quick 2.5 s, Balanced 3.5 s, Patient 5 s."),
                    ("Three minutes", "A turn, and talk while she works (were 60 s and 30 s)."),
                    ("Every word", "12,000 characters; timestamps past 30 s."),
                ]),
        section("release11050_voiceturns", f"RELEASED · v{facts['version']}", "Voice Mode and her avatar take turns",
                "Talk silences the avatar at once, and both voices say every checkbox in the same words.",
                body=[
                    "Voice Mode owns the speakers from Talk until it ends. Click Talk while the avatar is "
                    "speaking and the avatar stops at once, so you hear Voice Mode start; while Voice Mode is "
                    "on, no other Tlamatini page speaks, and they may speak again when it ends or its page "
                    "closes.",
                    "When you tick a toolbar checkbox, the avatar (with Voice Mode off) and Voice Mode say the "
                    "same words about it, each in its own voice, and unticking says nothing in both. Verified "
                    "on December 7, 2026 in each edition: same words 97/97, avatar yields 53/53, checkbox "
                    "notices 55/55 and one voice 29/29 visible checks.",
                ], deck_points=[
                    ("Talk", "The avatar stops at once."),
                    ("One voice", "No other page speaks over Voice Mode."),
                    ("Same words", "Both voices say every checkbox alike."),
                    ("Evidence", "97/97 and 53/53 visible checks per edition."),
                ]),
        section("release11050_setupwindows", f"RELEASED · v{facts['version']}", "Setup installs exactly where you say",
                "The folder you type is the installation folder, and Abort undoes everything.",
                body=[
                    "The folder you type or pick is exactly where Tlamatini installs: nothing is appended or "
                    "guessed, a drive alone or a relative path is refused, and a live preview shows where it "
                    "will go and the space it needs. Free space and the Windows long-path limit are checked first.",
                    "While it installs, Abort installation stops it and the recovery journal undoes every "
                    "change. Every problem is explained in plain words, and --install-dir with --unattended "
                    "runs Installer.exe and Uninstaller.exe from a script with clear exit codes; the "
                    "uninstaller runs its copy from your own Temp folder.",
                ], deck_points=[
                    ("Exact folder", "Nothing appended, nothing guessed."),
                    ("Abort", "Stops and undoes every change."),
                    ("Plain words", "Every problem explained for people."),
                    ("Scripts", "--install-dir and --unattended."),
                ]),
        section("release11030_steerbutton", f"RELEASED · v{facts['version']}", "Steer her from the message box",
                "A Steer button beside Cancel sends what you typed to her running request, like Enter.",
                body=[
                    "While a chat request runs, the message box stays open and a Steer button (Guiar in the "
                    "Spanish edition) stands beside Cancel. It appears only while she works and disappears when "
                    "she finishes or the connection drops. It is dimmed while the box is empty, and a click then "
                    "shows a short hint and sends nothing; it lights up as soon as you type.",
                    "A click does exactly what Enter does: with Multi-Turn on she reads the words at her next "
                    "step, and without Multi-Turn they run right after the current answer. A message that is "
                    "only a stop word still cancels her, and Cancel keeps its place, label and confirmation. "
                    "Verified on December 6, 2026: the visible steering suite passed 26 of 26 checks in each "
                    "edition with the Steer button.",
                ], deck_points=[
                    ("Button", "Steer stands beside Cancel while she works."),
                    ("Like Enter", "Multi-Turn reads it at her next step."),
                    ("Empty box", "Dimmed; a click only shows a hint."),
                    ("Evidence", "26/26 visible checks per edition."),
                ]),
        section("release11020_voicecommands", f"RELEASED · v{facts['version']}", "Voice commands and faster listening",
                "Stop, hush and repeat by voice, Multi-Turn and Ask Execs by voice, and listening on the GPU.",
                body=[
                    'In Voice Mode a whole-sentence "stop", "hush" or "repeat", in English or Spanish, is a '
                    "command that never reaches the chat. With Multi-Turn on, a spoken request runs the full "
                    "chain with its tools, the user can steer her by voice while she works, and an Ask Execs "
                    "question takes a spoken yes or no; after two unclear tries the dialog waits for the mouse. "
                    "Config → Voice Mode chooses the preset, the language and the voice: automatic, the processor "
                    "voice, Orpheus or the browser voice.",
                    "On the first Talk with a fitting NVIDIA card she offers her own voice files once (about "
                    "2.1 GB, SHA-256 checked, resumable); a computer without one speaks with the browser voice. "
                    "Version 2 of those files adds cuBLAS 12, so the Ear writes words down on the graphics card: "
                    "78 ms instead of 782 ms for a 3-second sentence on an RTX 4070. Ticking a toolbar box in Voice "
                    "Mode makes her say a short notice, and her own voice and the browser voice never play "
                    "together. Verified on December 4 and 5, 2026: 32 of 32 spoken-command checks, 17 of 17 "
                    "voice-file checks, 55 of 55 notice checks and 29 of 29 one-voice checks in each edition.",
                ], deck_points=[
                    ("Commands", "Stop, hush and repeat never reach the chat."),
                    ("By voice", "Multi-Turn, steering and Ask Execs yes/no."),
                    ("Faster", "The Ear on the GPU: 78 ms instead of 782 ms."),
                    ("Evidence", "32/32, 17/17, 55/55 and 29/29 per edition."),
                ]),
        section("release11010_bargein", f"RELEASED · v{facts['version']}", "Talk over her in Voice Mode",
                "While she speaks in her own voice, talking over her pauses her and going on stops her.",
                body=[
                    "While she answers in her own voice, the Ear keeps listening. Speech louder than what is left "
                    "of her echo pauses her within about a quarter of a second, and words that go on interrupt "
                    'her; a short "okay", "mm-hm" or "yeah" lets her go on where she paused. Her own echo, '
                    "her recent words and phantom sounds are dropped. A cut answer is saved as what was heard, "
                    "plus the interruption mark the chat shows, which the model never reads. Smart Turn v3.2 "
                    "can end a turn early, and her lips follow the loudness of her real voice.",
                    "The Ear, the Mic button, the Whisperer agent and Video-Analyzer now load the speech model "
                    "from this computer first: on a broken IPv6 path the first words had waited 170 s. Verified "
                    "on December 2, 2026: the visible talk-over suite passed 16 of 16 checks in each edition, "
                    "and 15 short sounds and 15 interruptions passed in each edition.",
                ], deck_points=[
                    ("Pause", "Talking over her pauses her in about a quarter second."),
                    ("Stop", "Words that go on interrupt her; the chat keeps what you heard."),
                    ("Go on", 'A short "mm-hm" lets her continue.'),
                    ("Evidence", "16/16 per edition; first words no longer wait 170 s."),
                ]),
        section("release11000_steering", f"RELEASED · v{facts['version']}", "Steer her while she works",
                "The message box stays open during a request, and Multi-Turn reads each message at its next step.",
                body=[
                    "While a chat request runs, Enter queues a message in the account's steering box. With "
                    "Multi-Turn on, the executor hands waiting messages to the model at its next step and once "
                    "more before the final answer, so a late message is never lost; without Multi-Turn the "
                    "message runs as the next request. A message that is only \"stop\" works like Cancel, and "
                    "Cancel gives waiting messages back. Phone requests keep steering off.",
                    "Verified on December 1, 2026: the visible steering suite passed 22 of 22 checks in each edition.",
                ], deck_points=[
                    ("Type", "The message box stays open while she works."),
                    ("Read", "Multi-Turn reads each message at its next step."),
                    ("Stop", "A message that is only \"stop\" works like Cancel."),
                    ("Evidence", "22/22 visible checks per edition."),
                ]),
        section("release11000_voice", f"RELEASED · v{facts['version']}", "Spoken answers, sentence by sentence",
                "With Multi-Turn off, Voice Mode speaks each sentence as soon as it is written.",
                body=[
                    "A spoken turn with Multi-Turn off takes a conversation lane: the model's answer streams "
                    "through a sentence chunker and a speakable sanitizer to a resident Mouth, which speaks each "
                    "sentence with Kokoro on the graphics card, else Supertonic on the processor, with female "
                    "voices only. The page plays the speech frames through Web Audio and switches to the browser "
                    "voice when a sentence brings no sound within 10 s or the Mouth is lost.",
                    "A source checkout uses the Phase 0 voice environment; installed builds speak with the browser "
                    "voice until the voice files are packaged. Verified on December 1, 2026: the visible Voice Mode "
                    "suite passed 36 of 36 checks in each edition, and her voice began about 3.6 s after a "
                    "question ended.",
                ], deck_points=[
                    ("Lane", "Multi-Turn off: the answer streams sentence by sentence."),
                    ("Voice", "Kokoro on the GPU, Supertonic on the CPU, else the browser voice."),
                    ("Installed", "Browser voice until the voice files are packaged."),
                    ("Evidence", "36/36 per edition; her voice in about 3.6 s."),
                ]),
        section("release1990_voice", f"RELEASED · v{facts['version']}", "Talk with her, hands-free",
                "Voice Mode turns the chat into a spoken conversation that still uses the ordinary chat path.",
                body=[
                    "Talk, the button between Mic and Send, or Ctrl+Alt+V starts the conversation. She greets "
                    "the user, listens until the sentence is finished, sends the words as an ordinary chat message "
                    "with the current toolbar choices, reads the whole answer aloud and listens again. Esc ends it, "
                    "M mutes, Space skips the rest of the answer, and \"Goodbye, Tlamatini\" says goodbye.",
                    "The browser streams 16 kHz frames over /ws/voice-mode/ only on the user's turn. A resident "
                    "carried-Python Ear uses Silero voice detection and the Whisper model the Mic already uses to "
                    "decide the end of the turn and write down the words. The web process imports no speech "
                    "library, audio is never written to disk, and no migration or dependency was added.",
                    "Verified on November 29, 2026: the visible suite passed 28 of 28 checks in each edition and "
                    "35 of 35 on an injected modest computer (4 cores, 8 GB, no graphics card). The end-of-turn "
                    "fix that run exposed is written; its visible rerun is pending.",
                ], deck_points=[
                    ("Start", "Talk between Mic and Send, or Ctrl+Alt+V."),
                    ("Turn", "Listen, send as a chat message, speak the answer, listen again."),
                    ("Private", "Local recognition; audio stays in memory."),
                    ("Evidence", "28/28 per edition; 35/35 on a modest computer before the end-of-turn fix."),
                ]),
        section("release1990_remote", f"RELEASED · v{facts['version']}", "Phone prompts for an approved account",
                "The local Remote-Controller page starts with the xaiht.org phone setup.",
                body=[
                    "An explicitly approved, ready Tlamatini account can receive prompts from xaiht.org through "
                    "XT and Remote-Controller, with retained requests and answers, approvals and account-bound "
                    "long answers. Panels → Tlachihuani · Remote-Controller now shows the phone setup first; the "
                    "direct-client steps are in a collapsed section.",
                    "HTTPS protects the transport, but the website handles the content: the route is not "
                    "end-to-end or post-quantum encrypted, and it sends text, not phone audio. Tlachihuani v1.2.0 "
                    "keeps a computer's key and approvals while its access request is pending, and revokes the "
                    "local grants only when xaiht.org withdraws access.",
                ], deck_points=[
                    ("Route", "Phone, xaiht.org, XT, Remote-Controller, the selected account."),
                    ("Setup", "The local page leads with the xaiht.org steps."),
                    ("Privacy", "HTTPS transport; not end-to-end encrypted."),
                    ("Companion", "Tlachihuani v1.2.0 handles pending and withdrawn access."),
                ]),
        section("release1990_safety", f"RELEASED · v{facts['version']}", "Judge the tool that really runs",
                "Short tool names, missing glyphs and oversized media no longer slip through.",
                body=[
                    "When a model calls a wrapped agent by a short or case-variant name, the executor resolves it "
                    "to the bound tool before Ask Execs, the live-tutorial block, deduplication and quotas judge "
                    "it, so a short name cannot skip an approval.",
                    "PDFer draws a character the chosen font lacks with an installed face that has it; a character "
                    "no face can draw prints as U+FFFD and fails the layout audit. PPTXer pictures and videos in "
                    "contain mode fit their slide box. Torrenter's workspace refreshes one request at a time and "
                    "backs off after a failure. LaTeXer lets a supplied body own its headings, adds compact "
                    "spacing for styled documents, avoids Windows newline doubling and rebuilds until references "
                    "settle; its suites passed 587 of 587 tests per edition on November 28.",
                ], deck_points=[
                    ("Approvals", "Ask Execs sees the canonical tool name."),
                    ("PDFer", "Missing glyphs fall back or fail the audit."),
                    ("PPTXer", "Contained media fits its slide box."),
                    ("LaTeXer", "Body-owned structure, compact spacing, settled references."),
                ]),
        section("release1970_canvas", f"RELEASED · v{facts['version']}", "Multiple documents, explicit context and safe handoffs",
                "The English and Spanish Canvas share the same document model and localized controls.",
                body=[
                    "Up to 32 tabs preserve independent text and PDF state. Explicit multi-document context "
                    "selection has visible badges, older-snapshot indicators, update and removal. Interactor "
                    "can list and activate documents without discarding unsaved work.",
                    "Verified on November 21, 2026: the English full browser run passed 28 checkpoints plus "
                    "a focused PDF-to-text Interactor check; the Spanish full run passed 29 checkpoints. "
                    "Each edition passed 46 context-transaction tests, 40 Interactor protocol/ownership tests "
                    "and targeted Python/JavaScript lint. Both PDF viewers were checked for actually rendered visible text.",
                    "Browser context acknowledgements were explicitly injected; backend ownership and atomic "
                    "persistence were tested separately with model/network boundaries substituted. Native disk "
                    "writes, PDF text preparation and authenticated Interactor actions used their actual local "
                    "implementations. This is source evidence, not live-model ingestion or installed-build acceptance.",
                ], deck_points=[
                    ("Documents", "32 tabs with independent buffers, undo and PDF view state."),
                    ("Context", "A+B selected, C only open; explicit update and removal."),
                    ("Teaching", "Interactor discovers and activates exact document IDs."),
                    ("Evidence", "Dated browser, backend and lint results with stated test boundaries."),
                ]),
        section("release1961_catalog", f"RELEASED · v{facts['version']}", "Voice moves to the microphone",
                "The Catalog of Prompts no longer has a Voice Commands section.",
                body=[
                    "The microphone button beside Send records, transcribes and sends a prompt directly, so the "
                    "two Voice Commands cards (prompts 121 and 122) left the Catalog of Prompts. "
                    "Migration 0226 hides them without renumbering, and the catalog now opens with Getting Started.",
                    "This release also carries the Tlamatini-RC work released as v1.94.0, v1.95.0 and v1.96.0: "
                    "hosted remote control, approval sync and hardening. Talker's default model is "
                    "legraphista/Orpheus:latest.",
                ], deck_points=[
                    ("Speak", "Use the microphone button beside Send."),
                    ("Catalog", "Voice Commands removed; Getting Started opens the catalog."),
                    ("Data", "Migration 0226 hides prompts 121 and 122 without renumbering."),
                    ("Remote", "Carries the Tlamatini-RC releases v1.94.0 to v1.96.0."),
                ]),
        section("release1935_selection", f"RELEASED · v{facts['version']}", "Explain exactly what is selected",
                "The canvas button works independently of the chat toolbar and Live editor switch.",
                body=[
                    "Explain selection captures every selected range from the unsaved editor at click time. "
                    "With no selection it explains the whole current file. Existing chat drafts, selections, "
                    "documents and checkbox settings are preserved.",
                    "The authenticated explanation request goes directly to the configured model without tools, "
                    "history, loaded context, internet, compacting or self-modification instructions. It remains "
                    "available while ordinary chat tooling is rebuilding. Cancellation, chat delivery and usage "
                    "accounting still use the normal application services.",
                    "Up to 64 ranges and 262,144 UTF-16 units are accepted, subject to the model's real context "
                    "capacity. A large unselected file does not consume the selection budget; excerpts are never "
                    "silently truncated. Interactor tutoring retains its separate complete-document contract.",
                    "On November 12, 58 regressions and all 256 checkbox combinations passed in each edition. "
                    "The configured model explained the unsaved selected value in both languages with zero tools. "
                    "These dated source checks do not certify a newly installed executable.",
                ], deck_points=[
                    ("Select", "Capture exact unsaved ranges; no selection means the whole file."),
                    ("Explain", "No checkbox dependency, tools, history or context side effects."),
                    ("Preserve", "Keep the draft, document, selection and saved settings."),
                    ("Bound", "64 ranges; 262,144 UTF-16 units; actual model capacity still applies."),
                ]),
        section("release1935_execution", f"RELEASED · v{facts['version']}", "Return when the launching script finishes",
                "Executer no longer waits for inherited output pipes held by a detached child shell.",
                body=[
                    "A Windows start command launched the original 90-second Rust cube, but captured output "
                    "arrived after the cube closed: subprocess capture waited for pipe EOF from the detached "
                    "child even though the outer script had finished.",
                    "The blocking-script path now directs stdout and stderr to unique retained files in its "
                    "isolated run directory, waits for the direct script, and reads a bounded snapshot through "
                    "separate read handles. Direct commands still block; explicitly detached children can continue. "
                    "The fix adds no workflow loop budget or model-based progress guard.",
                    "The November 12 replay used the same executable and embedded shaders through real MCP "
                    "Executer, Windower and Shoter calls. Observed return time changed from 100.50 seconds to "
                    "5.05 seconds in English and 5.06 seconds in Spanish, while the cube remained alive. "
                    "All 65 selected regressions passed in each edition.",
                    "The later final-response delivery gap in the original trace remains separately unresolved. "
                    "This capture correction does not establish its cause or claim to fix every possible repeated task. "
                    "The full replay evidence and limitations are in the November 12 Executer change record.",
                ], deck_points=[
                    ("Cause", "Inherited child pipe handles delayed delivery after the script exited."),
                    ("Correction", "File-backed capture; wait for the direct script and read its snapshot."),
                    ("Proof", "Same assets: about 100.50 seconds before, 5.05/5.06 seconds after."),
                    ("Scope", "65 tests per edition; separate final-response stall remains unresolved."),
                ]),
        section("release1935_voice", f"RELEASED · v{facts['version']}", "Keep speaking when the window loses focus",
                "Covered, hidden or minimized pages no longer pause speech or impose a 100-second message limit.",
                body=[
                    "The shared speech queue retries a failed browser chunk and can hand remaining text to "
                    "Windows host speech when the browser cannot continue. Closing or reloading a page hands off "
                    "remaining ordinary chat speech; interactive narration does not use that page-close handoff.",
                    "Host speech uses account-scoped settings and controls, keeps the female-voice policy and "
                    "the Spanish edition's language requirement, and creates no extra console. Silent mode, "
                    "Escape, clicking the avatar and cancellation remain explicit ways to stop speech.",
                    "Tlamatini must remain running and an appropriate audio voice must be available. A retry can "
                    "repeat part of a chunk, and the host request limit remains 20,000 text characters. "
                    "See the voice-playback guide for behavior, recovery and implementation limits.",
                ], deck_points=[
                    ("Continue", "Keep speaking when a page is covered, hidden or minimized."),
                    ("Recover", "Retry browser chunks, then hand remaining text to Windows speech."),
                    ("Control", "Explicit mute, Escape, avatar click and cancellation still stop speech."),
                    ("Limits", "Application and audio support must remain available; host text is bounded."),
                ]),
        section("release1935_downloads", f"RELEASED · v{facts['version']}", "Follow downloads with truthful state",
                "Sortable account views, recovery guidance and bounded completion waits make progress inspectable.",
                body=[
                    "The workspace supports sorting, multiple sort keys, filters, paging and saved per-account "
                    "views. A verified completed download remains completed when its peer session stops. "
                    "Historical verification errors are separated from current failures; actions apply only "
                    "to eligible selections and report skipped jobs.",
                    "A completion wait ends on pause, stop or cancellation. It tolerates an API outage for up "
                    "to 600 seconds, gives a delivery failure 180 seconds to recover, renews an expired "
                    "credential, and stops waiting after two hours without progress. Ending the wait does not "
                    "cancel the underlying Jobs transfer.",
                    "Empty or truncated session JSON reads receive bounded retries; torrent mutations are "
                    "never replayed automatically. Read the current revision before recovery and verify the "
                    "delivered path and SHA-256 manifest. Coordinated engine scheduling and disk-flush fixes "
                    "require the separate Tlachihuani Jobs service update.",
                ], deck_points=[
                    ("Inspect", "Sort, filter and page the account's queue; preserve saved views."),
                    ("Trust", "Keep completed status; distinguish old errors from current failures."),
                    ("Wait", "Pause/stop/cancel end the wait; timeouts do not cancel the transfer."),
                    ("Verify", "Use current revisions and delivered file hashes; service updates are separate."),
                ]),
        section("release1935_requests", f"RELEASED · v{facts['version']}", "Resolve narrow requests directly",
                "Account creation and pure directory-access questions use their explicit application contracts.",
                body=[
                    "The known account-wizard catalog card launches the current runtime's native createuserconsole "
                    "command against its own database. Chat yields for private console input; Ask Execs and "
                    "cancellation still apply. DONE/HECHO verifies a newly persisted administrative account "
                    "before completion is reported. Customized cards are preserved.",
                    "A pure question about allowed directories reads the current path-guard snapshot without "
                    "a classifier or disk scan. It grants no new permission. A mixed request continues through "
                    "normal processing rather than being mistaken for a directory-listing request.",
                    "Central defaults use deepseek-v4.1-flash:cloud for text and mistral-large-4:cloud plus "
                    "gemma4:cloud for vision; configured choices remain the settings authority. "
                    "legraphista/Orpheus:latest is the default speech model. On November 9, the "
                    "wizard's final visible cohorts "
                    "created and authenticated 20 accounts with 260 assertions across the two editions.",
                ], deck_points=[
                    ("Create", "Known wizard card uses the current runtime and private console input."),
                    ("Confirm", "Verify the persisted new account before reporting completion."),
                    ("List", "Pure access questions use existing allowed roots; no scan or new grant."),
                    ("Configure", "Central text and vision defaults respect explicit model settings."),
                ]),
        section("release1924", f"RELEASED · v{facts['version']}", "Matching versions before the build starts",
                "One predicted application version for English and Spanish, with explicit release identity.",
                body=[
                    "BuildTlamatinis.cmd calls each checkout's own resolver and previews its version emitter in memory. "
                    "It compares the actual number the executable will report; a tag on HEAD is not required. "
                    "The common value is pinned with --version before either complete wrapper starts.",
                    "Private or Public mode runs both editions in parallel with --self-modify. New ZIPs are "
                    "CRC-checked, SHA-256 hashed and moved to edition/type/start-minute folders. Each successful "
                    "edition keeps its archive even if the other fails; the overall command then reports failure.",
                    "Complete wrappers embed release_type in the generated version module. The application log "
                    "begins with version and Private/Public banners. Source and unspecified builds are labeled "
                    "explicitly; folder names, environment variables and credentials do not guess the type.",
                ], deck_points=[
                    ("Predict", "Use each real resolver/emitter before spending time on compilation."),
                    ("Pin", "One common --version; parallel builds with --self-modify."),
                    ("Deliver", "Separate English/Spanish and Private/Public ZIPs, with checksums."),
                    ("Identify", "Read the embedded release type in the first application-log lines."),
                ]),
        section("release1924_recovery", f"RELEASED · v{facts['version']}", "Recover safely and open readable Markdown",
                "Build dependency isolation and lossless text loading are part of the release contract.",
                body=[
                    "Standalone builds use application-owned Temp/build-env; the combined launcher supplies "
                    "separate caches under the release root. If dependency setup fails and no healthy isolated "
                    "environment exists, the build stops before the machine-Python NumPy purge or pip --user path. "
                    "A previously healthy isolated cache remains reusable.",
                    "Readable README.md files containing occasional control characters remain editable. Strict "
                    "BOM-aware decoding and byte-preserving saves stay intact. A decoded NUL, control-dominated "
                    "payload or malformed encoding still causes a refusal before the canvas is replaced.",
                    "Dated evidence: the November 8 complete-build campaign passed all four real builds and "
                    "packaged-executable checks at version 1.92.3, with correct release types. Integrity checks, "
                    "public-data audits, 26 build-isolation tests and focused lint passed. This document refresh "
                    "does not relabel those archives or claim a new install, reboot or live-model acceptance run.",
                ], deck_points=[
                    ("Cache", "Application-owned isolated environments; no user-profile scratch fallback."),
                    ("Failure", "Stop before touching ambient Python when no healthy cache exists."),
                    ("Canvas", "Preserve readable text and bytes; keep genuine binary refusal."),
                    ("Evidence", "Four real builds verified on November 8; retain their actual 1.92.3 identity."),
                ]),
        section("release1923", "CARRIED FROM v1.92.3", "Downloads, typing and Windows delivery",
                "Downloads, typing, updates and Windows execution",
                body=["Torrenter adds account-owned downloads to chat and the Agentic Control Panel. Live Editor and Terminater accept up to 250 WPM. The updater carries the uninstaller and preserves the vault. Release builds lease the Python environment for their requirements fingerprint.",
                      "Builds with different requirement fingerprints coexist. An OS lock protects preparation and the full build. The 1.92.3 update package includes the verified uninstaller and preserves existing data.keys."], deck_points=[
                    ('Typing', 'Live Editor 40–250 WPM. Terminater 20–250 WPM.'),
                    ('Downloads', 'Torrenter shares the signed-in Jobs queue across chat, ACP and XT.'),
                    ('Updates', 'Install the verified uninstaller and preserve the existing vault.'),
                    ('Builds', 'Lease the environment matching the requirements fingerprint.'),
                ]),
        section("release1911", "OCTOBER 2026 · v1.91.1", "Prompt Flow fixes and short tool names",
                "Tag 9915938a, dated October 27, 2026; published as the Latest release.",
                body=[
                    "A patch on v1.91.0. Every chain loads the history of its own conversation, so a Prompt "
                    "Flow run keeps its own memory and is never answered with another conversation.",
                    "An equals Decision accepts an answer that opens with the expected word, and the Prompt "
                    "before it asks for that word alone on the first line. A flow run's usage is recorded for "
                    "the account that owns it.",
                    "Telegrammer sends as the bot when the request says 'using the bot'. A wrapped agent "
                    "called by its short name is resolved and logged as [TOOL-ALIAS]. No agent, tool, skill "
                    "or migration was added.",
                ], points=[
                    ("History", "Each run and each user reads only its own conversation."),
                    ("Decisions", "'## YES - ...' equals YES; 'Yesterday' does not."),
                    ("Routing", "'Using the bot' sends as the bot; short tool names still run."),
                    ("Release inventory", "86 agents; 110 tools; 220 migrations; "
                     "64 JS modules; 29 stylesheets."),
                ]),
        section("release191", "CARRIED FROM v1.91.0", "Real settings for editor and terminal behavior",
                "Tag a771d27c, dated October 23, 2026, and published on GitHub that day.",
                body=[
                    "The Live Editor, Terminater and Voice tabs share one schema, authenticated account storage "
                    "and optimistic revisions. Migration 0220 adds InteractionSettings. Account behavior reaches "
                    "the actual editor and the one TerminalHub; browser/account appearance stays local.",
                    "October 23 source evidence: 17 visible browser checks passed, including genuine OS speech "
                    "finishing before the first terminal key. The implementation regression run passed 929 of "
                    "931 tests; two existing README documentation assertions failed. This documentation sweep "
                    "restores those sections; its 94 focused tests passed, including both README assertions.",
                    "v1.91.0 was published on GitHub on October 23, 2026. These regenerated documents do not "
                    "claim a new executable build or installed acceptance. The existing tag is preserved.",
                ], points=[
                    ("Dialog", "Pacing, teaching, terminal behavior, narration, appearance and draft previews."),
                    ("Runtime", "Real settings snapshots, revision checks and cancellable narration receipts."),
                    ("Compatibility", "Legacy explicit flows keep their values; new flows can inherit defaults."),
                    ("Release inventory", "86 agents; 110 tools; 220 migrations; "
                     "64 JS modules; 29 stylesheets."),
                ]),
        section("release190", "CARRIED FROM v1.90.0", "Edit, teach and preserve the learner's control",
                "v1.89.0 introduced editing and native saving; v1.90.0 carries Interactor and the intent corrections.",
                body=[
                    "The annotated v1.90.0 tag resolves to ebc5c3b4; this documentation refresh began at d274f89c, "
                    "the follow-up commit also present on origin/main. A tag and source tests do not establish that "
                    "a separately installed executable has been rebuilt or accepted.",
                    "Interactor adds one module tool, not a workflow-agent template. Migration 0218 seeds its "
                    "Tool row and catalog example. Full enabled-tool binding, Compact-mode selection and cost "
                    "labels share tool_gate_table. The offline editor bundle includes the tutoring extension.",
                ], points=[
                    ("Editing", "Native Save As, exact source, undo history and conflict-aware persistence."),
                    ("Tutoring", "Fresh unsaved reads, small typing segments, learner fields and local suggestions."),
                    ("Recovery", "Bounded tab-visibility pauses and usable narrow-canvas layout."),
                    ("Release inventory", "86 agents; 67 wrapped; 110 built-in tools; "
                     "219 migrations. Counts from the October 2026 review."),
                ]),
        section("editor_evidence", "DATED VERIFICATION", "Keep source, model and frozen evidence separate",
                "These are recorded runs from October 21–22, not tests silently rerun by documentation generation.",
                table={"columns": ["Scope", "Recorded result and limit"], "widths": [0.30, 0.70], "rows": [
                    ["Canvas editing / Oct 21", "29 distinct visible checkpoints; native saving, file types, encoding, conflicts and PDF copies."],
                    ["Interactor / Oct 21", "35/35 checks including three configured real-model cases; later UI runs add interruption and recovery coverage."],
                    ["Final DEV modes / Oct 21", "19/19 visible checks; 136 passed + 2 skipped among 138 focused Django tests."],
                    ["Older frozen v1.89.0", "Real frozen-loader run: 16 passed, 2 failed after visual review (tab absence and narrow layout)."],
                    ["Wizard guards / Oct 22", "179 tests passed; exact installed-request replay passed. Controlled tool effects; no real account or notification."],
                    ["New v1.90.0 package", "No new installed-package acceptance is claimed by this documentation pass."],
                ]}, deck="table"),
    ]
