/*
 * ═══════════════════════════════════════════════════════════════════
 *   ✦  T L A M A T I N I  ✦   —   "one who knows"
 *
 *   Created by  Angela López Mendoza   ·   @angelahack1
 *   Developer · Architect · Creator of Tlamatini
 *
 *   Every line of this file was written by Angela López Mendoza.
 * ═══════════════════════════════════════════════════════════════════
 *   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
 */
// Shared classic-script bindings, consumed by sibling page scripts.
// These three dialog entry points are called by agent_page.html onclick handlers.
/* exported OpenAboutDialog, OpenCheckUpdatesDialog, StartTlamatiniUpdate, preRenderConfirmationDialog, renderConfirmationDialog, preRenderOmissionsDialog, renderOmissionsDialog, preRenderMcpsDialog, renderMcpsDialog, preRenderAgentsDialog, renderAgentsDialog */


// ============================================================
// agent_page_dialogs.js  –  jQuery UI dialogs & loader helpers
// ============================================================

/*
 * The PRIMARY (confirm) dialog button — the inline mirror of
 * `.emx-button-primary` / `--tlm-dlg-accent` in dialog_theme.css.
 *
 * ⚠️ Angela, 2026-08-12 — two deliberate changes, do NOT revert:
 *  1. `height: '4vh'` was REMOVED. A viewport-relative height made the button
 *     43px on a 1080p screen and a squashed 26px on a laptop, so dialog
 *     buttons were the one control that changed size with the window. Height
 *     now comes from the shared padding in dialog_theme.css.
 *  2. radius 8px → 6px, matching `--tlm-dlg-radius-sm`.
 *
 * ⚠️ ONLY the primary button is painted inline. The SECONDARY (Cancel /
 * Close) is deliberately left alone so it inherits the translucent outlined
 * `.ui-dialog .ui-button` style from dialog_theme.css — that teal/outlined
 * pairing is what the reference dialog looks like. Painting Cancel teal too
 * (the old behaviour) made both buttons read as "confirm".
 */
const DIALOG_BUTTON_CSS = {
    'background-color': 'var(--tlm-dlg-accent)',
    'color': 'var(--tlm-accent-ink)',
    'border-radius': '6px',
    'font-size': '0.88rem'
};

/**
 * Apply consistent styling to dialog buttons.
 */
function styleDialogButtons() {
    $('.ui-dialog-buttonpane button:contains("Continue")').css(DIALOG_BUTTON_CSS);
}

/**
 * Compute a grid layout (columns + dialog width) for a checkbox list that
 * never exceeds the viewport. Returns {cols, width}.
 *
 * Why: the previous formula (`cols = ceil(sqrt(N * 1.618))`, `width = cols * 220`)
 * had no upper bound. With 60+ wrapped chat-agent tools the dialog grew past
 * 2000 px and clipped the right edge off-screen on a 1280-wide window.
 *
 * How to apply: golden-ratio still picks the natural shape, but the width is
 * clamped to 90vw, then cols is reduced (down to a 1-col minimum) until each
 * column gets at least `minColWidth` px of usable space inside the dialog.
 */
function computeCheckboxGridLayout(itemCount, options = {}) {
    const viewportCap = Math.max(160, Math.floor(window.innerWidth - 24));
    const minDialogWidth = Math.min(options.minDialogWidth || 450, viewportCap);
    const minColWidth = options.minColWidth || 200;
    const dialogChrome = options.dialogChrome || 60; // padding + scrollbar room

    if (itemCount <= 10) {
        return { cols: 1, width: minDialogWidth };
    }

    let cols = Math.max(2, Math.ceil(Math.sqrt(itemCount * 1.618)));
    let width = Math.max(minDialogWidth, cols * (minColWidth + 20));

    if (width > viewportCap) {
        width = viewportCap;
        const usable = Math.max(minColWidth, width - dialogChrome);
        cols = Math.max(1, Math.floor(usable / minColWidth));
    }
    return { cols, width };
}

/**
 * Build the standard two-button array for jQuery UI dialogs.
 */
function makeDialogButtons(callbackOnContinue, callbackOnCancel) {
    return [
        {
            text: "Continue",
            click: function () {
                console.log("Continue...");
                confirmationByUser = true;
                $(this).dialog("close");
                if (callbackOnContinue != null) {
                    callbackOnContinue();
                }
            }
        },
        {
            text: "Cancel",
            click: function () {
                console.log("Cancel...");
                confirmationByUser = false;
                $(this).dialog("close");
                if (callbackOnCancel != null) {
                    callbackOnCancel();
                }
            }
        }
    ];
}

// ----------------------------------------------------------------
// Confirmation dialog
// ----------------------------------------------------------------

function preRenderConfirmationDialog(message, primaryDialogText, secondaryDialogText, callbackOnContinue = null, callbackOnCancel = null) {
    console.log("--- preRenderConfirmationDialog called with callbacks:", callbackOnContinue != null, callbackOnCancel != null);
    confirmationDialogMessage.title = message;
    confirmationPrimaryDialogLegend.innerText = primaryDialogText;
    confirmationSecondaryDialogLegend.innerText = secondaryDialogText;

    // Destroy existing dialog to ensure new callbacks are used
    try {
        if ($("#confirmation-dialog-message").hasClass('ui-dialog-content')) {
            $("#confirmation-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("Dialog destroy ignored:", e);
    }

    $("#confirmation-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 450,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Continue")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeDialogButtons(callbackOnContinue, callbackOnCancel)
    });
}

function renderConfirmationDialog() {
    confirmationByUser = false;
    styleDialogButtons();
    $("#confirmation-dialog-message").dialog("open");
}

// ----------------------------------------------------------------
// Ask-Execs permission dialog
// ----------------------------------------------------------------

const EXEC_PERM_PROCEED_CSS = {
    'background-color': '#2e7d32',
    'color': 'white',
    'border-radius': '8px',
    'font-size': '1em',
    'min-height': '34px'
};
const EXEC_PERM_DENY_CSS = {
    'background-color': '#c62828',
    'color': 'white',
    'border-radius': '8px',
    'font-size': '1em',
    'min-height': '34px'
};

// Guards against double-sending a decision for the same prompt (button click
// followed by the dialog's close handler, which also defaults to deny).
let _execPermDecisionSent = false;
let _execPermRequestId = null;
let _execPermAnswer = null;      // the open prompt's answer path, for Voice Mode (see TlmExecPermission)
const _execPermResolvedIds = new Set();

function rememberExecPermissionResolution(requestId) {
    _execPermResolvedIds.add(requestId);
    if (_execPermResolvedIds.size > 256) {
        _execPermResolvedIds.delete(_execPermResolvedIds.values().next().value);
    }
}

function resolveExecPermissionDialog(detail) { // eslint-disable-line no-unused-vars
    const requestId = detail && detail.request_id;
    if (typeof requestId !== 'string' || !requestId ||
        !['proceed', 'deny'].includes(detail.decision)) return;
    rememberExecPermissionResolution(requestId);
    if (_execPermRequestId === requestId) {
        dismissExecPermissionDialogSilently('resolved');
    }
}

/**
 * Show the modal "execution permission" dialog for a single Multi-Turn tool
 * call and POST the user's Proceed/Deny decision back over the chat socket.
 * Matches the look-and-feel of the other jQuery-UI dialogs. Closing the
 * dialog without choosing (Esc is disabled, the X is hidden) defaults to
 * Deny so an unconfirmed execution never proceeds.
 *
 * @param {Object} detail - { request_id, tool_name, agent_display, kind,
 *                            program, shell, parameters }
 */
function showExecPermissionDialog(detail) { // eslint-disable-line no-unused-vars
    detail = detail || {};
    const requestId = detail.request_id;
    if (!requestId || _execPermResolvedIds.has(requestId) || _execPermRequestId === requestId) return;
    // Retiring an older widget must not send a denial for the new prompt.
    dismissExecPermissionDialogSilently('replaced');
    _execPermRequestId = requestId;
    _execPermDecisionSent = false;

    const agentEl = document.getElementById('exec-perm-agent');
    const toolEl = document.getElementById('exec-perm-toolname');
    const paramsEl = document.getElementById('exec-perm-params');
    const programEl = document.getElementById('exec-perm-program');
    const shellEl = document.getElementById('exec-perm-shell');
    if (agentEl) {
        const kind = detail.kind ? (detail.kind + ': ') : '';
        agentEl.textContent = kind + (detail.agent_display || detail.tool_name || '');
    }
    if (toolEl) toolEl.textContent = detail.tool_name || '';
    if (paramsEl) paramsEl.value = detail.parameters || '';
    if (programEl) programEl.value = detail.program || '';
    if (shellEl) shellEl.value = detail.shell || '';

    function sendDecision(decision) {
        if (_execPermDecisionSent || _execPermRequestId !== requestId) return;
        _execPermDecisionSent = true;
        rememberExecPermissionResolution(requestId);
        sendChatSocketMessage(JSON.stringify({
            // 'message' is required by the consumer's receive() (it reads
            // text_data_json['message'] unconditionally before branching).
            message: 'exec-permission-response',
            type: 'exec-permission-response',
            request_id: requestId,
            decision: decision
        }));
    }
    // Voice Mode answers with a spoken yes or no through the same path as the buttons.
    _execPermAnswer = function (decision) {
        if (_execPermRequestId !== requestId || _execPermDecisionSent) return false;
        sendDecision(decision);
        try { $('#exec-permission-dialog-message').dialog('close'); } catch (e) { /* Already closed. */ }
        return true;
    };

    try {
        if ($('#exec-permission-dialog-message').hasClass('ui-dialog-content')) {
            $('#exec-permission-dialog-message').dialog('destroy');
        }
    } catch (e) {
        console.log('Exec-permission dialog destroy ignored:', e);
    }

    $('#exec-permission-dialog-message').dialog({
        autoOpen: false,
        modal: true,
        width: 580,
        resizable: false,
        draggable: true,
        closeOnEscape: true,    // Esc === dismiss === DENY (see close: below)
        closeText: "",
        dialogClass: 'exec-permission-dialog-wrapper',
        open: function () {
            document.body.style.overflow = 'hidden';
            // Force an explicit Proceed / Deny choice — hide the titlebar X.
            $(this).parent().find('.ui-dialog-titlebar-close').hide();
        },
        close: function () {
            document.body.style.overflow = '';
            // Closing without a button choice is treated as Deny (no-op if a
            // decision was already sent by one of the buttons).
            sendDecision('deny');
            if (_execPermRequestId === requestId) _execPermRequestId = null;
            try {      // Voice Mode stops asking this question aloud (voice_mode.js)
                document.dispatchEvent(new CustomEvent('tlm:exec-permission-closed', { detail: { request_id: requestId } }));
            } catch (e) { /* Voice Mode is optional. */ }
        },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Proceed")').css(EXEC_PERM_PROCEED_CSS);
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Deny")').css(EXEC_PERM_DENY_CSS);
        },
        buttons: [
            {
                text: "Proceed",
                click: function () {
                    sendDecision('proceed');
                    $(this).dialog("close");
                }
            },
            {
                text: "Deny",
                click: function () {
                    sendDecision('deny');
                    $(this).dialog("close");
                }
            }
        ]
    });
    $('#exec-permission-dialog-message').dialog('open');
    $('.ui-dialog-buttonpane button:contains("Proceed")').css(EXEC_PERM_PROCEED_CSS);
    $('.ui-dialog-buttonpane button:contains("Deny")').css(EXEC_PERM_DENY_CSS);
    try {      // In Voice Mode she asks this question aloud (voice_mode.js)
        document.dispatchEvent(new CustomEvent('tlm:exec-permission', { detail: {
            request_id: requestId, tool_name: detail.tool_name || '', agent_display: detail.agent_display || '',
            kind: detail.kind || '' } }));
    } catch (e) { /* Voice Mode is optional. */ }
}

/**
 * Silently close an open exec-permission prompt because the user unchecked
 * "Ask Execs" mid-run. The backend broker auto-resolves the pending request to
 * "proceed" (via the set-ask-execs-runtime frame), so we must NOT let the
 * dialog's close handler fire a stale "deny" — marking the decision as already
 * sent makes that close-handler sendDecision('deny') a no-op.
 */
function dismissExecPermissionDialogSilently(reason) {
    // Close an open Proceed/Deny prompt WITHOUT emitting any decision, because the
    // backend has ALREADY resolved it (a Cancel auto-denied it; a runtime relax
    // auto-proceeded it; the broker closed on teardown).
    //
    // Setting _execPermDecisionSent FIRST is load-bearing: the dialog's `close`
    // handler calls sendDecision('deny'), so closing without this guard would fire a
    // stale 'deny' frame for a request the backend no longer has.
    //
    // WHY THIS EXISTS (Angela, 2026-07-14): she cancelled a run while the prompt was
    // open. The backend denied + stopped correctly, the chat said "done" — but the
    // MODAL STAYED ON SCREEN and she still had to click "Deny" on a question that had
    // already been answered. The dialog was modal:true, closeOnEscape:false and its
    // titlebar X is hidden, so a button was her ONLY way out. An orphan modal.
    _execPermDecisionSent = true;
    _execPermRequestId = null;
    try {
        if ($('#exec-permission-dialog-message').hasClass('ui-dialog-content')) {
            $('#exec-permission-dialog-message').dialog('close');
        }
        console.log('--- Exec-permission prompt dismissed silently (' + (reason || 'resolved') + ') — the backend already decided it.');
    } catch (e) {
        console.log('Exec-permission dialog dismiss ignored:', e);
    }
}

function dismissExecPermissionDialogForRuntimeProceed() { // eslint-disable-line no-unused-vars
    // Kept as the original name so the Ask-Execs checkbox `change` handler keeps
    // working byte-for-byte.
    dismissExecPermissionDialogSilently('runtime-proceed');
}

// Voice Mode (voice_mode.js) asks the open Proceed/Deny question aloud and answers it with
// the user's spoken yes or no - through the very same decision path as the two buttons.
window.TlmExecPermission = {
    current() { return _execPermRequestId; },
    answer(decision, requestId) {
        if (!['proceed', 'deny'].includes(decision) || typeof _execPermAnswer !== 'function') return false;
        if (requestId && requestId !== _execPermRequestId) return false;
        return _execPermAnswer(decision) === true;
    },
};

// ----------------------------------------------------------------
// Omissions dialog
// ----------------------------------------------------------------

function preRenderOmissionsDialog(message, primaryDialogText, secondaryDialogText, callbackOnContinue = null, callbackOnCancel = null) {
    omissionsDialogMessage.title = message;
    omissionsPrimaryDialogLegend.innerText = primaryDialogText;
    omissionsSecondaryDialogLegend.innerText = secondaryDialogText;

    $("#omissions-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 450,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Continue")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeDialogButtons(callbackOnContinue, callbackOnCancel)
    });
    loadOmission('omission-1');
}

function renderOmissionsDialog() {
    confirmationByUser = false;
    styleDialogButtons();
    $("#omissions-dialog-message").dialog("open");
}

// ----------------------------------------------------------------
// MCPs dialog
// ----------------------------------------------------------------

function preRenderMcpsDialog(message, primaryDialogText, secondaryDialogText, thirtiaryDialogText, callbackOnContinue = null, callbackOnCancel = null) {
    mcpsDialogMessage.title = message;
    mcpsPrimaryDialogLegend.innerText = primaryDialogText;
    mcpsSecondaryDialogLegend.innerText = secondaryDialogText;
    mcpsThirdtiaryDialogLegend.innerText = thirtiaryDialogText;

    $("#mcps-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 450,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () {
            document.body.style.overflow = 'hidden';

            const { cols, width: dialogWidth } = computeCheckboxGridLayout(tools.length);
            $(this).dialog("option", "width", dialogWidth);
            $(this).dialog("option", "maxWidth", Math.floor(window.innerWidth * 0.9));
            $(this).dialog("option", "maxHeight", Math.floor(window.innerHeight * 0.9));

            // Apply Grid Layout to the list container
            toolMcpsList.style.display = 'grid';
            toolMcpsList.style.gridTemplateColumns = `repeat(${cols}, minmax(0, 1fr))`;
            toolMcpsList.style.gap = '8px 15px'; // row gap, column gap
            toolMcpsList.style.listStyleType = 'none'; // Remove bullets
            toolMcpsList.style.padding = '0';
            toolMcpsList.style.margin = '15px 0';
            toolMcpsList.style.maxHeight = '60vh'; // Prevent it from getting too tall before scrolling
            toolMcpsList.style.overflowY = 'auto'; // allow scroll if needed
            toolMcpsList.style.overflowX = 'hidden';

            // Clear and rebuild the tool MCPs list each time the dialog opens
            toolMcpsList.innerHTML = '';
            for (const tool of tools) {
                const listElement = document.createElement('li');
                listElement.style.minWidth = '0';
                const checkbox = document.createElement('input');
                const label = document.createElement('label');
                const wrapper = document.createElement('div');
                wrapper.style.display = 'flex';
                wrapper.style.alignItems = 'center';
                wrapper.style.marginBottom = '4px';
                wrapper.style.minWidth = '0';

                checkbox.type = 'checkbox';
                checkbox.id = tool.name;
                checkbox.style.marginRight = '8px';
                checkbox.style.accentColor = '#55BBAA';
                checkbox.style.flexShrink = '0';

                label.htmlFor = tool.name;
                label.innerText = tool.description;
                label.setAttribute('id', 'label-' + tool.name);
                label.style.color = '#fff';
                label.style.cursor = 'pointer';
                label.style.margin = '0';
                label.style.fontSize = '0.95em';
                label.style.wordBreak = 'break-word';
                label.style.overflowWrap = 'anywhere';
                label.style.minWidth = '0';
                
                wrapper.appendChild(checkbox);
                wrapper.appendChild(label);
                listElement.appendChild(wrapper);
                
                // Same as the agents list: start from the row already sent.
                if (tool.enabled === true || String(tool.content).toLowerCase() === 'true') {
                    checkbox.checked = true;
                }
                toolMcpsList.appendChild(listElement);
            }
            // Load tool states after rebuilding the list
            loadTools().then(() => {
                 // Re-center after content loads
                 $(this).dialog("option", "position", { my: "center", at: "center", of: window });
            });
        },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Continue")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeDialogButtons(callbackOnContinue, callbackOnCancel)
    });
    loadMcps();
}

function renderMcpsDialog() {
    confirmationByUser = false;
    styleDialogButtons();
    $("#mcps-dialog-message").dialog("open");
    // Ensure centering whenever rendered
    $("#mcps-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
}

// ----------------------------------------------------------------
// Agents dialog
// ----------------------------------------------------------------

function preRenderAgentsDialog(message, primaryDialogText, secondaryDialogText, callbackOnContinue = null, callbackOnCancel = null) {
    agentsDialogMessage.title = message;
    agentsPrimaryDialogLegend.innerText = primaryDialogText;
    agentsSecondaryDialogLegend.innerText = secondaryDialogText;

    $("#agents-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 450,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () {
            document.body.style.overflow = 'hidden';

            const { cols, width: dialogWidth } = computeCheckboxGridLayout(agents.length);
            $(this).dialog("option", "width", dialogWidth);
            $(this).dialog("option", "maxWidth", Math.floor(window.innerWidth * 0.9));
            $(this).dialog("option", "maxHeight", Math.floor(window.innerHeight * 0.9));

            // Apply Grid Layout
            agentsList.style.display = 'grid';
            agentsList.style.gridTemplateColumns = `repeat(${cols}, minmax(0, 1fr))`;
            agentsList.style.gap = '8px 15px';
            agentsList.style.listStyleType = 'none';
            agentsList.style.padding = '0';
            agentsList.style.margin = '15px 0';
            agentsList.style.maxHeight = '60vh';
            agentsList.style.overflowY = 'auto';
            agentsList.style.overflowX = 'hidden';

            // Clear and rebuild the agents list each time the dialog opens
            agentsList.innerHTML = '';
            for (const agent of agents) {
                const listElement = document.createElement('li');
                listElement.style.minWidth = '0';
                const checkbox = document.createElement('input');
                const label = document.createElement('label');
                const wrapper = document.createElement('div');
                wrapper.style.display = 'flex';
                wrapper.style.alignItems = 'center';
                wrapper.style.marginBottom = '4px';
                wrapper.style.minWidth = '0';

                checkbox.type = 'checkbox';
                checkbox.id = agent.name;
                checkbox.style.marginRight = '8px';
                checkbox.style.accentColor = '#55BBAA';
                checkbox.style.flexShrink = '0';

                label.htmlFor = agent.name;
                // Use description if available, fallback to upper-cased name
                label.innerText = agent.description || (agent.name.charAt(0).toUpperCase() + agent.name.slice(1));
                label.setAttribute('id', 'label-' + agent.name);
                label.style.color = '#fff';
                label.style.cursor = 'pointer';
                label.style.margin = '0';
                label.style.fontSize = '0.95em';
                label.style.wordBreak = 'break-word';
                label.style.overflowWrap = 'anywhere';
                label.style.minWidth = '0';
                
                wrapper.appendChild(checkbox);
                wrapper.appendChild(label);
                listElement.appendChild(wrapper);
                
                // Start from the row the server already sent (`content` is
                // 'true'/'false'); loadAgents() below only re-confirms it.
                // Starting every box unticked let a quick Continue save most
                // agents as OFF while the per-row reload was still running.
                if (agent.enabled === true || String(agent.content).toLowerCase() === 'true') {
                    checkbox.checked = true;
                }
                agentsList.appendChild(listElement);
            }
            // Load agent states after rebuilding the list
            loadAgents().then(() => {
                // Re-center after content loads
                $(this).dialog("option", "position", { my: "center", at: "center", of: window });
            });
        },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Continue")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeDialogButtons(callbackOnContinue, callbackOnCancel)
    });
}

function renderAgentsDialog() {
    confirmationByUser = false;
    styleDialogButtons();
    $("#agents-dialog-message").dialog("open");
    // Ensure centering whenever rendered
    $("#agents-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
}

// ----------------------------------------------------------------
// Config dialogs (Models / URLs)
// ----------------------------------------------------------------

/**
 * Build a Save/Cancel button pair for the config dialogs. The "Save"
 * callback returns a Promise<boolean>: when it resolves to ``true`` the
 * dialog closes; when ``false`` the dialog stays open so the user can
 * correct the invalid inputs and try again.
 */
function makeSaveCancelButtons(asyncOnSave, onCancel) {
    return [
        {
            text: "Save",
            click: function () {
                const $dlg = $(this);
                const saveBtn = $dlg.parent().find('.ui-dialog-buttonpane button:contains("Save")');
                const cancelBtn = $dlg.parent().find('.ui-dialog-buttonpane button:contains("Cancel")');
                saveBtn.prop('disabled', true);
                cancelBtn.prop('disabled', true);
                Promise.resolve()
                    .then(() => (asyncOnSave ? asyncOnSave() : true))
                    .then(success => {
                        saveBtn.prop('disabled', false);
                        cancelBtn.prop('disabled', false);
                        if (success === true) {
                            $dlg.dialog("close");
                        }
                    })
                    .catch(err => {
                        console.error('Save handler threw:', err);
                        saveBtn.prop('disabled', false);
                        cancelBtn.prop('disabled', false);
                    });
            }
        },
        {
            text: "Cancel",
            click: function () {
                $(this).dialog("close");
                if (onCancel != null) {
                    onCancel();
                }
            }
        }
    ];
}

function _styleSaveCancelButtons() {
    $('.ui-dialog-buttonpane button:contains("Save")').css(DIALOG_BUTTON_CSS);
}

function preRenderConfigModelsDialog(message, primaryText, secondaryText) { // eslint-disable-line no-unused-vars
    configModelsDialogMessage.title = message;
    configModelsPrimaryDialogLegend.innerText = primaryText;
    configModelsSecondaryDialogLegend.innerText = secondaryText;

    try {
        if ($("#config-models-dialog-message").hasClass('ui-dialog-content')) {
            $("#config-models-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("config-models dialog destroy ignored:", e);
    }

    $("#config-models-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: Math.min(1040, window.innerWidth - 32),
        maxHeight: window.innerHeight - 40,
        dialogClass: "model-settings-dialog",
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () {
            document.body.style.overflow = 'hidden';
            $(window).off('resize.modelSettings').on('resize.modelSettings', function () {
                $('#config-models-dialog-message').dialog('option', {
                    width: Math.min(1040, window.innerWidth - 32),
                    maxHeight: window.innerHeight - 40,
                    position: { my: 'center', at: 'center', of: window }
                });
            });
        },
        close: function () {
            document.body.style.overflow = '';
            $(window).off('resize.modelSettings');
        },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Save")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeSaveCancelButtons(typeof _saveConfigModels === 'function' ? _saveConfigModels : null, null)
    });
}

function renderConfigModelsDialog() { // eslint-disable-line no-unused-vars
    _styleSaveCancelButtons();
    $("#config-models-dialog-message").dialog("open");
    $("#config-models-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
    _styleSaveCancelButtons();
}

function preRenderConfigUrlsDialog(message, primaryText, secondaryText) { // eslint-disable-line no-unused-vars
    configUrlsDialogMessage.title = message;
    configUrlsPrimaryDialogLegend.innerText = primaryText;
    configUrlsSecondaryDialogLegend.innerText = secondaryText;

    try {
        if ($("#config-urls-dialog-message").hasClass('ui-dialog-content')) {
            $("#config-urls-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("config-urls dialog destroy ignored:", e);
    }

    $("#config-urls-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 600,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Save")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeSaveCancelButtons(typeof _saveConfigUrls === 'function' ? _saveConfigUrls : null, null)
    });
}

function renderConfigUrlsDialog() { // eslint-disable-line no-unused-vars
    _styleSaveCancelButtons();
    $("#config-urls-dialog-message").dialog("open");
    $("#config-urls-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
    _styleSaveCancelButtons();
}

function preRenderReconnectRequiredDialog(message, primaryText, secondaryText) { // eslint-disable-line no-unused-vars
    configReconnectRequiredDialogMessage.title = message;
    configReconnectRequiredPrimaryDialogLegend.innerText = primaryText;
    configReconnectRequiredSecondaryDialogLegend.innerText = secondaryText;

    try {
        if ($("#config-reconnect-required-dialog-message").hasClass('ui-dialog-content')) {
            $("#config-reconnect-required-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("config-reconnect-required dialog destroy ignored:", e);
    }

    $("#config-reconnect-required-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 520,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("OK")').css(DIALOG_BUTTON_CSS);
        },
        buttons: [
            {
                text: "OK",
                click: function () {
                    $(this).dialog("close");
                }
            }
        ]
    });
}

function renderReconnectRequiredDialog() { // eslint-disable-line no-unused-vars
    $('.ui-dialog-buttonpane button:contains("OK")').css(DIALOG_BUTTON_CSS);
    $("#config-reconnect-required-dialog-message").dialog("open");
    $("#config-reconnect-required-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
    $('.ui-dialog-buttonpane button:contains("OK")').css(DIALOG_BUTTON_CSS);
}

// ----------------------------------------------------------------
// Backup database dialog
// ----------------------------------------------------------------

/**
 * Build a Backup/Cancel button pair. Same async-Promise convention as the
 * Save/Cancel pair used by the Config dialogs: when ``asyncOnBackup``
 * resolves to ``true`` the dialog closes; when ``false`` it stays open.
 */
function makeBackupCancelButtons(asyncOnBackup, onCancel) {  
    return [
        {
            text: "Backup",
            click: function () {
                const $dlg = $(this);
                const backupBtn = $dlg.parent().find('.ui-dialog-buttonpane button:contains("Backup")');
                const cancelBtn = $dlg.parent().find('.ui-dialog-buttonpane button:contains("Cancel")');
                backupBtn.prop('disabled', true);
                cancelBtn.prop('disabled', true);
                Promise.resolve()
                    .then(() => (asyncOnBackup ? asyncOnBackup() : true))
                    .then(success => {
                        backupBtn.prop('disabled', false);
                        cancelBtn.prop('disabled', false);
                        if (success === true) {
                            $dlg.dialog("close");
                        }
                    })
                    .catch(err => {
                        console.error('Backup handler threw:', err);
                        backupBtn.prop('disabled', false);
                        cancelBtn.prop('disabled', false);
                    });
            }
        },
        {
            text: "Cancel",
            click: function () {
                $(this).dialog("close");
                if (onCancel != null) {
                    onCancel();
                }
            }
        }
    ];
}

function _styleBackupCancelButtons() {
    $('.ui-dialog-buttonpane button:contains("Backup")').css(DIALOG_BUTTON_CSS);
}

function preRenderBackupDbDialog(message, primaryText, secondaryText) { // eslint-disable-line no-unused-vars
    backupDbDialogMessage.title = message;
    backupDbPrimaryDialogLegend.innerText = primaryText;
    backupDbSecondaryDialogLegend.innerText = secondaryText;

    try {
        if ($("#backup-db-dialog-message").hasClass('ui-dialog-content')) {
            $("#backup-db-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("backup-db dialog destroy ignored:", e);
    }

    $("#backup-db-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 600,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Backup")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeBackupCancelButtons(typeof _saveBackupDb === 'function' ? _saveBackupDb : null, null)
    });
}

function renderBackupDbDialog() { // eslint-disable-line no-unused-vars
    _styleBackupCancelButtons();
    $("#backup-db-dialog-message").dialog("open");
    $("#backup-db-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
    _styleBackupCancelButtons();
}

// ----------------------------------------------------------------
// Set DB dialog
// ----------------------------------------------------------------

/**
 * Build a Set/Cancel button pair. Same async-Promise convention as
 * makeBackupCancelButtons: when ``asyncOnSet`` resolves to ``true`` the
 * dialog closes; when ``false`` it stays open so the user can correct
 * the input.
 */
function makeSetCancelButtons(asyncOnSet, onCancel) {  
    return [
        {
            text: "Set",
            click: function () {
                const $dlg = $(this);
                const setBtn = $dlg.parent().find('.ui-dialog-buttonpane button:contains("Set")');
                const cancelBtn = $dlg.parent().find('.ui-dialog-buttonpane button:contains("Cancel")');
                setBtn.prop('disabled', true);
                cancelBtn.prop('disabled', true);
                Promise.resolve()
                    .then(() => (asyncOnSet ? asyncOnSet() : true))
                    .then(success => {
                        setBtn.prop('disabled', false);
                        cancelBtn.prop('disabled', false);
                        if (success === true) {
                            $dlg.dialog("close");
                        }
                    })
                    .catch(err => {
                        console.error('Set handler threw:', err);
                        setBtn.prop('disabled', false);
                        cancelBtn.prop('disabled', false);
                    });
            }
        },
        {
            text: "Cancel",
            click: function () {
                $(this).dialog("close");
                if (onCancel != null) {
                    onCancel();
                }
            }
        }
    ];
}

function _styleSetCancelButtons() {
    $('.ui-dialog-buttonpane button:contains("Set")').css(DIALOG_BUTTON_CSS);
}

function preRenderSetDbDialog(message, primaryText, secondaryText) { // eslint-disable-line no-unused-vars
    setDbDialogMessage.title = message;
    setDbPrimaryDialogLegend.innerText = primaryText;
    setDbSecondaryDialogLegend.innerText = secondaryText;

    try {
        if ($("#set-db-dialog-message").hasClass('ui-dialog-content')) {
            $("#set-db-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("set-db dialog destroy ignored:", e);
    }

    $("#set-db-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 600,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("Set")').css(DIALOG_BUTTON_CSS);
        },
        buttons: makeSetCancelButtons(typeof _saveSetDb === 'function' ? _saveSetDb : null, null)
    });
}

function renderSetDbDialog() { // eslint-disable-line no-unused-vars
    _styleSetCancelButtons();
    $("#set-db-dialog-message").dialog("open");
    $("#set-db-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
    _styleSetCancelButtons();
}

function preRenderSetDbWarningDialog(message, primaryText, secondaryText) { // eslint-disable-line no-unused-vars
    setDbWarningDialogMessage.title = message;
    setDbWarningPrimaryDialogLegend.innerText = primaryText;
    setDbWarningSecondaryDialogLegend.innerText = secondaryText;

    try {
        if ($("#set-db-warning-dialog-message").hasClass('ui-dialog-content')) {
            $("#set-db-warning-dialog-message").dialog("destroy");
        }
    } catch (e) {
        console.log("set-db-warning dialog destroy ignored:", e);
    }

    $("#set-db-warning-dialog-message").dialog({
        autoOpen: false,
        modal: true,
        width: 560,
        resizable: false,
        draggable: true,
        closeText: "",
        open: function () { document.body.style.overflow = 'hidden'; },
        close: function () { document.body.style.overflow = ''; },
        create: function () {
            $(this).parent().find('.ui-dialog-buttonpane button:contains("OK")').css(DIALOG_BUTTON_CSS);
        },
        buttons: [
            {
                text: "OK",
                click: function () {
                    $(this).dialog("close");
                }
            }
        ]
    });
}

function renderSetDbWarningDialog() { // eslint-disable-line no-unused-vars
    $('.ui-dialog-buttonpane button:contains("OK")').css(DIALOG_BUTTON_CSS);
    $("#set-db-warning-dialog-message").dialog("open");
    $("#set-db-warning-dialog-message").dialog("option", "position", { my: "center", at: "center", of: window });
    $('.ui-dialog-buttonpane button:contains("OK")').css(DIALOG_BUTTON_CSS);
}

// ----------------------------------------------------------------
// Async loaders (omissions, MCPs, tools, agents)
// ----------------------------------------------------------------

async function loadOmission(omissionName) {
    try {
        const response = await fetch(`/agent/load_omissions/${omissionName}/`);

        if (response.status === 404) {
            console.error('404 Error: Omission not found - ' + omissionName);
            return true;
        }
        if (!response.ok) {
            console.error('HTTP Error: ' + response.status + ' - ' + response.statusText);
            return true;
        }

        const content = await response.text();
        if (content === 'Omission not found in database') {
            console.error('Omission not found in database: ' + omissionName);
            return true;
        }

        fileTypeOmissions = content;
        omissionContentInput.value = content;
        return false;
    } catch (error) {
        console.error('Error loading omission:', error);
        return true;
    }
}

// A box the user already clicked keeps HER choice (2026-10-02): the loaders
// below ask the server one row at a time - about two seconds for every agent -
// and used to overwrite the first ticks made while the dialog was still loading.
document.addEventListener('change', function (event) {
    const box = event.target;
    if (box && box.type === 'checkbox' && box.closest && box.closest('#agents-list, #tool-mcps-list')) {
        box.dataset.userTouched = '1';
    }
}, true);

function setLoadedCheckbox(id, enabled) {
    const box = document.getElementById(id);
    if (!box || box.dataset.userTouched === '1') {
        return;
    }
    box.checked = enabled === true;
}

async function loadMcp(mcpName) {
    try {
        const response = await fetch(`/agent/load_mcp/${mcpName}/`);

        if (response.status === 404) {
            console.error('404 Error: Mcp not found - ' + mcpName);
            return true;
        }
        if (!response.ok) {
            console.error('HTTP Error: ' + response.status + ' - ' + response.statusText);
            return true;
        }

        const content = await response.text();
        if (content === 'Mcp not found in database') {
            console.error('Mcp not found in database: ' + mcpName);
            return true;
        }

        const mcpEnabled = (content === 'true') ? true : false;
        if (mcpEnabled === true)
            $('#' + mcpName).prop('checked', true);
        else
            $('#' + mcpName).prop('checked', false);
        return false;
    } catch (error) {
        console.error('Error loading omission:', error);
        return true;
    }
}

async function loadTool(toolName) {
    try {
        const response = await fetch(`/agent/load_tool/${toolName}/`);

        if (response.status === 404) {
            console.error('404 Error: Tool not found - ' + toolName);
            return true;
        }
        if (!response.ok) {
            console.error('HTTP Error: ' + response.status + ' - ' + response.statusText);
            return true;
        }

        const content = await response.text();
        if (content === 'Tool not found in database') {
            console.error('Tool not found in database: ' + toolName);
            return true;
        }

        setLoadedCheckbox(toolName, content === 'true');
        return false;
    } catch (error) {
        console.error('Error loading tool:', error);
        return true;
    }
}

async function loadAgent(agentName) {
    try {
        const response = await fetch(`/agent/load_agent/${agentName}/`);

        if (response.status === 404) {
            console.error('404 Error: Agent not found - ' + agentName);
            return true;
        }
        if (!response.ok) {
            console.error('HTTP Error: ' + response.status + ' - ' + response.statusText);
            return true;
        }

        const content = await response.text();
        if (content === 'Agent not found in database') {
            console.error('Agent not found in database: ' + agentName);
            return true;
        }

        setLoadedCheckbox(agentName, content === 'true');
        return false;
    } catch (error) {
        console.error('Error loading agent:', error);
        return true;
    }
}

async function loadMcps() {
    try {
        for (let i = 1; i < MAX_MCPS; i++) {
            const mcpNameIterator = "mcp-" + i.toString();
            if (!document.getElementById(mcpNameIterator)) {
                break;
            }
            const errorDetected = await loadMcp(mcpNameIterator);
            if (errorDetected === true) {
                break;
            }
        }
    } catch (error) {
        console.error('Error in loadMcps:', error);
    }
}

async function loadTools() {
    try {
        for (const tool of tools) {
            if (!tool || !tool.name) {
                continue;
            }
            await loadTool(tool.name);
        }
    } catch (error) {
        console.error('Error in loadTools:', error);
    }
}

async function loadAgents() {
    try {
        for (const agent of agents) {
            if (!agent || !agent.name) {
                continue;
            }
            await loadAgent(agent.name);
        }
    } catch (error) {
        console.error('Error in loadAgents:', error);
    }
}

// ============================================================
// About dialog
// ============================================================

function OpenAboutDialog(event) {
    event.preventDefault();
    const overlay = document.getElementById('about-overlay');
    const video = document.getElementById('about-video');
    overlay.style.display = 'flex';
    video.currentTime = 0;
    const playPromise = video.play();
    if (playPromise && typeof playPromise.catch === 'function') {
        playPromise.catch(() => {
            // Closing the dialog immediately can interrupt autoplay; that is harmless.
        });
    }
}

function CloseAboutDialog(event) {
    if (event && event.preventDefault) {
        event.preventDefault();
    }
    const overlay = document.getElementById('about-overlay');
    const video = document.getElementById('about-video');
    if (overlay) {
        overlay.style.display = 'none';
    }
    if (video) {
        video.pause();
    }
}

document.addEventListener('keydown', (event) => {
    // `defaultPrevented` => dialog_policy.js's dispatcher already dismissed the
    // top dialog through its own X. Without this guard a SEALED update would
    // run CloseUpdateDialog twice and raise the "please wait" notice twice.
    if (event.key !== 'Escape' || event.defaultPrevented) {
        return;
    }

    const aboutOverlay = document.getElementById('about-overlay');
    if (aboutOverlay && aboutOverlay.style.display !== 'none') {
        CloseAboutDialog(event);
        return;
    }

    const updateOverlay = document.getElementById('update-overlay');
    if (updateOverlay && updateOverlay.style.display !== 'none') {
        CloseUpdateDialog(event);
    }
});

// ============================================================
// Check for updates dialog (About ▸ Check for updates)
// ============================================================

let _updatePollTimer = null;

function _humanBytes(num) {
    let value = Number(num) || 0;
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    for (let i = 0; i < units.length; i++) {
        if (value < 1024 || i === units.length - 1) {
            return (i === 0 ? Math.round(value) : value.toFixed(1)) + ' ' + units[i];
        }
        value /= 1024;
    }
    return value.toFixed(1) + ' TB';
}

function _setUpdateProgress(percent, message) {
    const wrap = document.getElementById('update-progress-wrap');
    const bar = document.getElementById('update-progress-bar');
    const content = document.getElementById('update-content');
    if (wrap) wrap.style.display = 'block';
    if (bar) bar.style.width = Math.max(0, Math.min(100, Number(percent) || 0)) + '%';
    if (content && message) content.textContent = message;
}

function OpenCheckUpdatesDialog(event) {
    if (event) event.preventDefault();
    const overlay = document.getElementById('update-overlay');
    if (!overlay) return;
    // Bind this overlay to the 'update' seal the moment it opens, BEFORE
    // anything can seal it, so dialog_policy.js knows which dialog the seal
    // protects. A dialog that is sealed but NOT BOUND is still dismissible
    // by Escape - the seal would only be consulted by CloseUpdateDialog.
    if (window.TlamatiniDialogPolicy && window.TlamatiniDialogPolicy.bindSeal) {
        window.TlamatiniDialogPolicy.bindSeal(overlay, 'update');
    }
    overlay.style.display = 'flex';
    // Reset UI
    document.getElementById('update-content').textContent = 'Checking for updates…';
    document.getElementById('update-notes').style.display = 'none';
    document.getElementById('update-progress-wrap').style.display = 'none';
    document.getElementById('update-action-btn').style.display = 'none';
    document.getElementById('update-releases-link').style.display = 'none';
    _checkForUpdates();
}

function CloseUpdateDialog(event) {
    if (event) event.preventDefault();
    // SEALED WHILE UPDATING (Angela, 2026-08-13). Once the swap has started,
    // the X, Cancel and Escape must all refuse: interrupting a half-applied
    // update leaves the install directory in a mixed state. The policy layer
    // alerts the user and returns false. Only an explicit Windows kill, or
    // closing Tlamatini's own console window, ends it.
    if (window.TlamatiniDialogPolicy
            && !window.TlamatiniDialogPolicy.mayClose('update')) {
        return;
    }
    const overlay = document.getElementById('update-overlay');
    if (overlay) overlay.style.display = 'none';
    if (_updatePollTimer) { clearInterval(_updatePollTimer); _updatePollTimer = null; }
}

async function _checkForUpdates() {
    const content = document.getElementById('update-content');
    const actionBtn = document.getElementById('update-action-btn');
    const notes = document.getElementById('update-notes');
    const releasesLink = document.getElementById('update-releases-link');
    try {
        const resp = await fetch('/agent/check_update/', { credentials: 'same-origin' });
        const data = await resp.json();
        if (!data.ok) {
            content.innerHTML = '⚠️ ' + (data.error || 'Could not check for updates.');
            releasesLink.style.display = 'inline-block';
            return;
        }
        if (data.notes) {
            // RENDER the release notes, never dump their source (2026-08-13).
            // GitHub notes are Markdown WITH embedded raw <img>/<video>, so
            // textContent showed the user "## What's New" and a full <img ...>
            // tag instead of the heading and the screenshot. The renderer is
            // whitelist-sanitised and fails open; if the module is somehow
            // missing we still show the text rather than an empty box.
            if (window.TlamatiniReleaseNotes && window.TlamatiniReleaseNotes.mount) {
                window.TlamatiniReleaseNotes.mount(notes, data.notes);
            } else {
                notes.textContent = data.notes;
            }
            notes.style.display = 'block';
        }
        if (!data.update_available) {
            content.innerHTML = '✅ You are on the latest version (<strong>v' + data.current + '</strong>).';
            return;
        }
        // An update is available.
        let html = '🎉 A new version is available: <strong>v' + data.latest + '</strong>'
            + ' (you have v' + data.current + ').';
        if (data.asset_size) html += '<br><span class="update-size">Download size: ' + _humanBytes(data.asset_size) + '</span>';
        content.innerHTML = html;
        releasesLink.href = data.release_url || releasesLink.href;
        releasesLink.style.display = 'inline-block';
        if (data.frozen) {
            actionBtn.textContent = 'Update now';
            actionBtn.disabled = false;
            actionBtn.style.display = 'inline-block';
        } else {
            content.innerHTML += '<br><span class="update-size">Auto-update runs only in the installed build — '
                + 'download the new version from GitHub.</span>';
        }
    } catch (err) {
        content.innerHTML = '⚠️ Could not check for updates: ' + err;
        releasesLink.style.display = 'inline-block';
    }
}

async function StartTlamatiniUpdate(event) {
    if (event) event.preventDefault();
    const actionBtn = document.getElementById('update-action-btn');
    const content = document.getElementById('update-content');
    if (!window.confirm('Download and install the new version now?\n\n'
        + 'Tlamatini will close and reopen automatically when the update finishes. '
        + 'Your current "agents" folder is renamed to "agents_backup" first.')) {
        return;
    }
    actionBtn.disabled = true;
    actionBtn.style.display = 'none';
    // From here the dialog is SEALED: no X, no Cancel, no Escape, and leaving
    // the page raises the browser's own confirmation. (A page cannot veto a tab
    // close - but the swap runs in an external PowerShell process, so a closed
    // tab does not abort an update already in flight.)
    if (window.TlamatiniDialogPolicy) {
        window.TlamatiniDialogPolicy.seal('update',
            'Tlamatini is updating itself and CANNOT be interrupted.\n\n'
            + 'Closing now can leave the installation half-updated. Wait for it '
            + 'to finish - Tlamatini closes and reopens on the new version by '
            + 'itself.\n\nOnly an explicit Windows kill, or closing Tlamatini\'s '
            + 'own console window, stops it.');
    }
    _setUpdateProgress(0, 'Starting update…');
    try {
        const resp = await fetch('/agent/start_update/', {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': typeof getCsrfToken === 'function' ? getCsrfToken() : ''
            },
            body: JSON.stringify({})
        });
        const data = await resp.json();
        if (!data.ok) {
            content.innerHTML = '⚠️ ' + (data.error || 'Could not start the update.');
            // THE UPDATE NEVER STARTED, so the seal MUST lift. Without this
            // the dialog stays invulnerable forever and the user is trapped
            // in it - strictly worse than the interruption the seal exists
            // to prevent.
            if (window.TlamatiniDialogPolicy) window.TlamatiniDialogPolicy.unseal('update');
            return;
        }
        if (_updatePollTimer) clearInterval(_updatePollTimer);
        _updatePollTimer = setInterval(_pollUpdateStatus, 1000);
    } catch (err) {
        content.innerHTML = '⚠️ Could not start the update: ' + err;
        // Same reason as the !data.ok branch: the request itself failed, so
        // nothing is downloading and the dialog must become closable again.
        if (window.TlamatiniDialogPolicy) window.TlamatiniDialogPolicy.unseal('update');
    }
}

async function _pollUpdateStatus() {
    const content = document.getElementById('update-content');
    try {
        const resp = await fetch('/agent/update_status/', { credentials: 'same-origin' });
        const s = await resp.json();
        _setUpdateProgress(s.percent, s.message || s.phase);
        if (s.phase === 'error') {
            clearInterval(_updatePollTimer); _updatePollTimer = null;
            // The update stopped, so the seal must lift - otherwise a failed
            // update leaves the user with a dialog they can never close.
            if (window.TlamatiniDialogPolicy) window.TlamatiniDialogPolicy.unseal('update');
            document.getElementById('update-progress-wrap').style.display = 'none';
            content.innerHTML = '⚠️ ' + (s.error || 'Update failed.');
        } else if (s.phase === 'handoff' || s.phase === 'done') {
            // 'done' = nothing was applied, so unseal. 'handoff' deliberately
            // stays SEALED: the swapper is live and Tlamatini is closing.
            if (s.phase === 'done' && window.TlamatiniDialogPolicy) {
                window.TlamatiniDialogPolicy.unseal('update');
            }
            clearInterval(_updatePollTimer); _updatePollTimer = null;
            if (s.phase === 'handoff') {
                content.innerHTML = '🔄 Update staged. <strong>Tlamatini is now closing</strong> and will '
                    + 'reopen on the new version in about a minute. You can close this window.';
                document.getElementById('update-progress-bar').style.width = '100%';
            } else {
                document.getElementById('update-progress-wrap').style.display = 'none';
                content.textContent = s.message || 'Nothing to update.';
            }
        }
    } catch (err) {
        // The server is being shut down by the updater — that's expected at hand-off.
        clearInterval(_updatePollTimer); _updatePollTimer = null;
    }
}
