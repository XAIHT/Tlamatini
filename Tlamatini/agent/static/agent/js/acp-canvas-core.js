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
/* exported removeConnection, populateAgentsList, initCanvasEvents */


// Agentic Control Panel - Canvas Core: Items, Connections, Selection, Drag & Drop
// LOAD ORDER: #7 - Depends on: acp-globals.js, acp-session.js, acp-undo-manager.js,
//                              acp-agent-connectors.js
/* global updateLegacyBufferKeysConnection, updateKyberKeyGenConnection, updateKyberEncryptorConnection, updateKyberDecryptorConnection, updateKyberSignerConnection, updateKyberVerifSignConnection, updateKyberCertIssuerConnection, updatePptxerConnection, updateMouserConnection, updateFileInterpreterConnection, updateImageInterpreterConnection, updateFileCreatorConnection, updateFileExtractorConnection, updateLegacyBufferKeysConnection, updateKyberCipherConnection, updateKyberDecipherConnection, updateParametrizerConnection, openParametrizerDialog, updateFlowBackerConnection, updateBarrierConnection, updateJDecompilerConnection, updateDeCompresserConnection, updateGooglerConnection, updateTeletlamatiniConnection, updateTelegrammerConnection, updateWhatsapperConnection, updateAcpxerConnection, updatePlaywrighterConnection, updateWindowerConnection, updateKalierConnection, updateStm32erConnection, updateEsp32erConnection, updateEsphomerConnection, updateArduinerConnection, updateMcpDoctorConnection, updateInstantMessagingDoctorConnection, updateCamcorderConnection, updateVideoAnalyzerConnection, updateEditorConnection, updateGrepperConnection, updateGlobberConnection, updateRecorderConnection, updateWhispererConnection, updateAudioPlayerConnection, updateVideoPlayerConnection, updateTalkerConnection, updateNetSpeedCalculatorConnection, updateTlachihuaniControllerConnection, updateTlamatiniControllerConnection */

// ========================================
// ITEM COUNTER / REGISTRATION
// ========================================

/**
 * Register a new canvas item and generate a unique ID.
 * @param {string} text - The agent display name (e.g., "starter", "mover")
 * @returns {{ id: string, count: number, baseName: string }}
 */
function registerItem(text) {
    const baseName = text.trim().toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    const currentCount = ACP.itemCounters.get(baseName) || 0;
    const newCount = currentCount + 1;
    ACP.itemCounters.set(baseName, newCount);
    return { id: `${baseName}-${newCount}`, count: newCount, baseName: baseName };
}

let cachedAgentPurposeMap = null;
let agentListTooltipsInitialized = false;

function getAgentPurposeMap() {
    if (cachedAgentPurposeMap !== null) {
        return cachedAgentPurposeMap;
    }

    const script = document.getElementById('agent-purpose-map');
    if (!script?.textContent) {
        cachedAgentPurposeMap = {};
        return cachedAgentPurposeMap;
    }

    try {
        cachedAgentPurposeMap = JSON.parse(script.textContent);
    } catch (error) {
        console.error('Failed to parse agent purpose map:', error);
        cachedAgentPurposeMap = {};
    }

    return cachedAgentPurposeMap;
}

function normalizeAgentPurposeKey(agentName) {
    return String(agentName || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
}

function getAgentPurposeForName(agentName) {
    const purposeMap = getAgentPurposeMap();
    return purposeMap['exact:' + String(agentName || '').trim().toLowerCase()]
        || purposeMap[normalizeAgentPurposeKey(agentName)] || '';
}

function setCanvasItemMetadata(item, agentName, agentPurpose = null) {
    item.dataset.agentName = agentName;

    const resolvedPurpose = agentPurpose ?? getAgentPurposeForName(agentName);
    if (resolvedPurpose) {
        item.dataset.agentPurpose = resolvedPurpose;
    } else {
        delete item.dataset.agentPurpose;
    }
}

function ensureAgentPurposeTooltip() {
    let tooltip = document.getElementById('agent-purpose-tooltip');
    if (tooltip) {
        return tooltip;
    }

    tooltip = document.createElement('div');
    tooltip.id = 'agent-purpose-tooltip';
    document.body.appendChild(tooltip);
    return tooltip;
}

function positionAgentPurposeTooltip(tooltip, clientX, clientY) {
    const margin = 12;
    const offset = 16;

    tooltip.style.left = '0px';
    tooltip.style.top = '0px';
    tooltip.style.visibility = 'hidden';
    tooltip.style.display = 'block';

    const rect = tooltip.getBoundingClientRect();
    let left = clientX + offset;
    let top = clientY + offset;

    if (left + rect.width > window.innerWidth - margin) {
        left = Math.max(margin, clientX - rect.width - offset);
    }
    if (top + rect.height > window.innerHeight - margin) {
        top = Math.max(margin, window.innerHeight - rect.height - margin);
    }

    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${top}px`;
    tooltip.style.visibility = 'visible';
}

function hideAgentPurposeTooltip() {
    const tooltip = document.getElementById('agent-purpose-tooltip');
    if (!tooltip) {
        return;
    }

    tooltip.style.display = 'none';
    tooltip.style.visibility = 'hidden';
}

function showAgentPurposeTooltip(agentToolItem, clientX, clientY) {
    const tooltip = ensureAgentPurposeTooltip();
    const purpose = agentToolItem?.dataset.agentPurpose || 'No description was found for this agent in agents_descriptions.md.';
    const formatter = typeof window.renderAgentDescriptionHtml === 'function'
        ? window.renderAgentDescriptionHtml
        : (text) => text;

    tooltip.innerHTML = formatter(purpose);
    positionAgentPurposeTooltip(tooltip, clientX, clientY);
}

function initAgentListTooltips() {
    if (agentListTooltipsInitialized) {
        return;
    }

    const agentsList = document.getElementById('agents-list');
    const subagentsContainer = document.getElementById('subagents-container');
    if (!agentsList) {
        return;
    }

    agentsList.addEventListener('mouseover', (e) => {
        const item = e.target.closest('.agent-tool-item');
        if (!item || !agentsList.contains(item)) {
            return;
        }
        showAgentPurposeTooltip(item, e.clientX, e.clientY);
    });

    agentsList.addEventListener('mousemove', (e) => {
        const item = e.target.closest('.agent-tool-item');
        const tooltip = document.getElementById('agent-purpose-tooltip');
        if (!item || !agentsList.contains(item) || !tooltip || tooltip.style.display === 'none') {
            return;
        }
        positionAgentPurposeTooltip(tooltip, e.clientX, e.clientY);
    });

    agentsList.addEventListener('mouseout', (e) => {
        const item = e.target.closest('.agent-tool-item');
        const relatedItem = e.relatedTarget?.closest?.('.agent-tool-item');
        if (item && item !== relatedItem) {
            hideAgentPurposeTooltip();
        }
    });

    agentsList.addEventListener('dragstart', () => {
        hideAgentPurposeTooltip();
    });

    if (subagentsContainer) {
        subagentsContainer.addEventListener('scroll', () => {
            hideAgentPurposeTooltip();
        });
    }

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            hideAgentPurposeTooltip();
        }
    });

    agentListTooltipsInitialized = true;
}

const AGENT_TYPE_CLASS_MAP = {
    'ender': 'ender-agent',
    'starter': 'starter-agent',
    'or': 'or-agent',
    'and': 'and-agent',
    'croner': 'croner-agent',
    'mover': 'mover-agent',
    'cleaner': 'cleaner-agent',
    'sleeper': 'sleeper-agent',
    'kyberkeygen': 'kyberkeygen-agent',
    'kyberencryptor': 'kyberencryptor-agent',
    'kyberdecryptor': 'kyberdecryptor-agent',
    'kybersigner': 'kybersigner-agent',
    'kyberverifsign': 'kyberverifsign-agent',
    'kybercertissuer': 'kybercertissuer-agent',
    'shoter': 'shoter-agent',
    'camcorder': 'camcorder-agent',
    'globber': 'globber-agent',
    'grepper': 'grepper-agent',
    'editor': 'editor-agent',
    'recorder': 'recorder-agent',
    'whisperer': 'whisperer-agent',
    'audioplayer': 'audioplayer-agent',
    'videoplayer': 'videoplayer-agent',
    'talker': 'talker-agent',
    'keyboarder': 'keyboarder-agent',
    'recmailer': 'recmailer-agent',
    'notifier': 'notifier-agent',
    'deleter': 'deleter-agent',
    'executer': 'executer-agent',
    'stopper': 'stopper-agent',
    'whatsapper': 'whatsapper-agent',
    'telegrammer': 'telegrammer-agent',
    'teletlamatini': 'teletlamatini-agent',
    'acpxer': 'acpxer-agent',
    'pythonxer': 'pythonxer-agent',
    'asker': 'asker-agent',
    'forker': 'forker-agent',
    'counter': 'counter-agent',
    'raiser': 'raiser-agent',
    'emailer': 'emailer-agent',
    'mongoxer': 'mongoxer-agent',
    'monitor-log': 'monitor-log-agent',
    'monitor-netstat': 'monitor-netstat-agent',
    'ssher': 'ssher-agent',
    'scper': 'scper-agent',
    'sqler': 'sqler-agent',
    'prompter': 'prompter-agent',
    'flowcreator': 'flowcreator-agent',
    'gitter': 'gitter-agent',
    'discoverer': 'discoverer-agent',
    'nmapper': 'nmapper-agent',
    'pptxer': 'pptxer-agent',
    'pdfer': 'pdfer-agent',
    'terminater': 'terminater-agent',
    'torrenter': 'torrenter-agent',
    'latexer': 'latexer-agent',
    'dockerer': 'dockerer-agent',
    'mcp-doctor': 'mcpdoctor-agent',
    'instant-messaging-doctor': 'instantmessagingdoctor-agent',
    'pser': 'pser-agent',
    'kuberneter': 'kuberneter-agent',
    'apirer': 'apirer-agent',
    'unrealer': 'unrealer-agent',
    'blenderer': 'blenderer-agent',
    'playwrighter': 'playwrighter-agent',
    'reviewer': 'reviewer-agent',
    'analyzer': 'analyzer-agent',
    'jenkinser': 'jenkinser-agent',
    'crawler': 'crawler-agent',
    'summarizer': 'summarizer-agent',
    'flowhypervisor': 'flowhypervisor-agent',
    'mouser': 'mouser-agent',
    'windower': 'windower-agent',
    'kalier': 'kalier-agent',
    'stm32er': 'stm32er-agent',
    'esp32er': 'esp32er-agent',
    'esphomer': 'esphomer-agent',
    'arduiner': 'arduiner-agent',
    'file-interpreter': 'file-interpreter-agent',
    'image-interpreter': 'image-interpreter-agent',
    'video-analyzer': 'video-analyzer-agent',
    'netspeed-calculator': 'netspeed-calculator-agent',
    'tlamatini-controller': 'tlamatini-controller-agent',
    'tlachihuani-controller': 'tlachihuani-controller-agent',
    'file-creator': 'filecreator-agent',
    'file-extractor': 'fileextractor-agent',
    'legacybufferkeys': 'legacybufferkeys-agent',
    'kyber-cipher': 'kybercipher-agent',
    'kyber-decipher': 'kyberdecipher-agent',
    'parametrizer': 'parametrizer-agent',
    'flowbacker': 'flowbacker-agent',
    'barrier': 'barrier-agent',
    'j-decompiler': 'jdecompiler-agent',
    'de-compresser': 'decompresser-agent',
    'googler': 'googler-agent',
    // ── ACPX visual node types (added 2026-04-29) ────────────────────
    // 'skill' nodes invoke a registered SKILL.md package via invoke_skill.
    // 'acpx' nodes spawn an external coding-agent CLI via acp_spawn.
    // Both render through the existing canvas-item pipeline; their
    // gradients live in agentic_control_panel.css.
    'skill': 'skill-agent',
    'acpx':  'acpx-agent',
};

const agentToolIconStyleCache = new Map();

function normalizeAgentTypeName(agentName) {
    return String(agentName || '').trim().toLowerCase().replace(/[_\s]+/g, '-');
}

function getAgentTypeClass(agentName) {
    return AGENT_TYPE_CLASS_MAP[normalizeAgentTypeName(agentName)] || null;
}

function getAgentToolIconStyle(agentName) {
    const agentClass = getAgentTypeClass(agentName);
    if (!agentClass) {
        return null;
    }

    if (agentToolIconStyleCache.has(agentClass)) {
        return agentToolIconStyleCache.get(agentClass);
    }

    const probe = document.createElement('div');
    probe.className = `canvas-item ${agentClass}`;
    probe.style.position = 'absolute';
    probe.style.left = '-9999px';
    probe.style.top = '-9999px';
    probe.style.pointerEvents = 'none';
    probe.textContent = 'A';
    document.body.appendChild(probe);

    const computedStyle = window.getComputedStyle(probe);
    const backgroundImage = computedStyle.backgroundImage;
    const backgroundColor = computedStyle.backgroundColor;

    document.body.removeChild(probe);

    const resolvedStyle = {
        backgroundImage: backgroundImage && backgroundImage !== 'none' ? backgroundImage : '',
        backgroundColor: backgroundColor && backgroundColor !== 'rgba(0, 0, 0, 0)' ? backgroundColor : ''
    };

    agentToolIconStyleCache.set(agentClass, resolvedStyle);
    return resolvedStyle;
}

function applyAgentToolIconStyle(iconEl, agentName) {
    const resolvedStyle = getAgentToolIconStyle(agentName);
    if (!resolvedStyle) {
        iconEl.style.background = '';
        iconEl.style.backgroundColor = '#ccc';
        return;
    }

    if (resolvedStyle.backgroundImage) {
        iconEl.style.background = resolvedStyle.backgroundImage;
        if (resolvedStyle.backgroundColor) {
            iconEl.style.backgroundColor = resolvedStyle.backgroundColor;
        }
        return;
    }

    iconEl.style.background = '';
    iconEl.style.backgroundColor = resolvedStyle.backgroundColor || '#ccc';
}

// ========================================
// AGENT TYPE CLASS HELPERS
// ========================================

/**
 * Apply the correct CSS agent-type class to a canvas item element based on its name.
 * @param {HTMLElement} el - The canvas item element
 * @param {string} agentName - Lowercase agent name
 */
function applyAgentTypeClass(el, agentName) {
    const cls = getAgentTypeClass(agentName);
    if (cls) el.classList.add(cls);
}

/**
 * Append input triangle(s) to a canvas item based on agent type.
 * Starter agents get no input. OR/AND agents get two inputs. Others get one.
 */
function appendInputTriangles(el, agentName) {
    if (agentName === 'starter' || agentName === 'flowcreator' || agentName === 'flowhypervisor') return;
    if (agentName === 'or' || agentName === 'and') {
        const inputTri1 = document.createElement('div');
        inputTri1.classList.add('input-triangle', 'input-1');
        inputTri1.title = "Input 1";
        el.appendChild(inputTri1);
        const inputTri2 = document.createElement('div');
        inputTri2.classList.add('input-triangle', 'input-2');
        inputTri2.title = "Input 2";
        el.appendChild(inputTri2);
    } else {
        const inputTri = document.createElement('div');
        inputTri.classList.add('input-triangle');
        el.appendChild(inputTri);
    }
}

/**
 * Append output triangle(s) to a canvas item based on agent type.
 * Asker/Forker agents get two outputs (A and B). Others get one.
 * Agents that never start downstream agents get a dark-gray output triangle.
 */
const AGENTS_NEVER_START_OTHERS = [
    'cleaner', 'emailer', 'monitor log', 'monitor-log',
    'monitor netstat', 'monitor-netstat',
    'recmailer', 'stopper',
    'flowcreator', 'flowhypervisor'
];

function appendOutputTriangles(el, agentName) {
    if (agentName === 'flowcreator' || agentName === 'flowhypervisor') return; // FlowCreator/FlowHypervisor have no outputs
    const neverStarts = AGENTS_NEVER_START_OTHERS.includes(agentName);

    if (agentName === 'asker' || agentName === 'forker') {
        const outputTri1 = document.createElement('div');
        outputTri1.classList.add('output-triangle', 'output-1');
        outputTri1.title = "Output A";
        el.appendChild(outputTri1);
        const labelA = document.createElement('div');
        labelA.classList.add('output-label', 'label-a');
        labelA.textContent = 'A';
        el.appendChild(labelA);
        const outputTri2 = document.createElement('div');
        outputTri2.classList.add('output-triangle', 'output-2');
        outputTri2.title = "Output B";
        el.appendChild(outputTri2);
        const labelB = document.createElement('div');
        labelB.classList.add('output-label', 'label-b');
        labelB.textContent = 'B';
        el.appendChild(labelB);
    } else if (agentName === 'counter') {
        const outputTri1 = document.createElement('div');
        outputTri1.classList.add('output-triangle', 'output-1');
        outputTri1.title = "Output L (less than)";
        el.appendChild(outputTri1);
        const labelL = document.createElement('div');
        labelL.classList.add('output-label', 'label-a');
        labelL.textContent = 'L';
        el.appendChild(labelL);
        const outputTri2 = document.createElement('div');
        outputTri2.classList.add('output-triangle', 'output-2');
        outputTri2.title = "Output G (greater/equal)";
        el.appendChild(outputTri2);
        const labelG = document.createElement('div');
        labelG.classList.add('output-label', 'label-b');
        labelG.textContent = 'G';
        el.appendChild(labelG);
    } else {
        const outputTri = document.createElement('div');
        outputTri.classList.add('output-triangle');
        if (neverStarts) {
            outputTri.style.borderLeftColor = '#555';
            outputTri.title = "This agent does not start downstream agents";
        }
        el.appendChild(outputTri);
    }
}

/**
 * Append the LED status indicator to a canvas item.
 */
function appendLedIndicator(el) {
    const led = document.createElement('div');
    led.classList.add('canvas-item-led', 'led-idle');
    led.title = 'Agent Status';
    el.appendChild(led);
}

// ========================================
// CANVAS ITEM CREATION (Drag-Drop)
// ========================================

/**
 * Create and place a new canvas item at the given client coordinates.
 * Deploys the agent template to the pool directory.
 */
async function createCanvasItem(clientX, clientY, textContent) {
    if (ACP.canEdit && !ACP.canEdit()) return;
    if (textContent.toLowerCase() === 'flowcreator') {
        const existingFlowCreators = document.querySelectorAll('.flowcreator-agent');
        if (existingFlowCreators.length > 0) {
            acpAlert('Only one FlowCreator agent is allowed per flow.');
            return;
        }
    } else if (textContent.toLowerCase() === 'flowhypervisor') {
        const existingFlowHypervisors = document.querySelectorAll('.flowhypervisor-agent');
        if (existingFlowHypervisors.length > 0) {
            acpAlert('Only one FlowHypervisor agent is allowed per flow.');
            return;
        }
    }

    // canvasContent's bounding rect already reflects current scroll offset, so the
    // subtraction below yields coordinates in content-space (what style.left expects).
    const rect = canvasContent.getBoundingClientRect();
    let x = (clientX - rect.left) / ACP.zoom;
    let y = (clientY - rect.top) / ACP.zoom;

    const newItem = document.createElement('div');
    newItem.classList.add('canvas-item');

    // Special handling for FlowCreator and FlowHypervisor: No cardinal numbers
    if (textContent.toLowerCase() === 'flowcreator' || textContent.toLowerCase() === 'flowhypervisor') {
        newItem.textContent = textContent;
        newItem.id = textContent.toLowerCase();
    } else {
        const registration = registerItem(textContent);
        newItem.textContent = `${textContent} (${registration.count})`;
        newItem.id = registration.id;
    }
    setCanvasItemMetadata(newItem, textContent);

    const lowerName = textContent.toLowerCase();
    applyAgentTypeClass(newItem, lowerName);
    appendInputTriangles(newItem, lowerName);
    appendOutputTriangles(newItem, lowerName);
    appendLedIndicator(newItem);

    canvasContent.appendChild(newItem); // Append first to read offsetWidth/Height

    const width = newItem.offsetWidth;
    const height = newItem.offsetHeight;

    x -= width / 2;
    y -= height / 2;

    // Clamp to non-negative only; the canvas grows to the right/bottom via
    // updateCanvasContentSize() below, so no viewport upper bound is needed.
    x = Math.max(0, x);
    y = Math.max(0, y);

    newItem.style.left = x + 'px';
    newItem.style.top = y + 'px';

    makeDraggable(newItem);
    updateCanvasContentSize();
    updateSaveButtonState();

    // Record undo action for item creation, before the server prepares the agent:
    // an Undo pressed in that second must undo this drop, not the change before it.
    const itemState = captureItemState(newItem);
    undoManager.record({
        type: 'ADD_ITEM',
        data: itemState,
        undo: async function () { await deleteCanvasItemWithoutUndo(this.data.id); },
        redo: async function () { await recreateCanvasItem(this.data); }
    });
    markDirty();

    // Deploy agent template to pool directory. Delete and Undo wait for it (whenDeployed).
    const deploying = deployDroppedItem(newItem.id);
    ACP.deploying.set(newItem.id, deploying);
    await deploying;
    ACP.deploying.delete(newItem.id);
}

/** Ask the server to prepare a dropped agent. Never rejects. */
async function deployDroppedItem(itemId) {
    try {
        const response = await fetch(`/agent/deploy_agent_template/${itemId}/`, {
            method: 'POST', headers: getHeaders(), credentials: 'same-origin'
        });
        if (response.ok) {
            const result = await response.json();
            console.log(`--- Deployed agent template ${itemId} to pool:`, result.path);
        } else {
            console.error(`--- Failed to deploy agent template ${itemId}:`, response.statusText);
        }
    } catch (error) {
        console.error(`--- Error deploying agent template ${itemId}:`, error);
    }
}

/**
 * Clone an existing canvas item (used during Ctrl+Drag copy).
 * Registers the clone with a new ID and deploys it.
 * @param {HTMLElement} originalItem - The item to clone
 * @returns {HTMLElement} The new cloned item
 */
/* exported cloneAndRegister */
function cloneAndRegister(originalItem) {
    const agentName = originalItem.dataset.agentName || originalItem.textContent.split(' (')[0];
    const lowerName = agentName.toLowerCase();

    if (lowerName === 'flowcreator') {
        acpAlert('FlowCreator agents cannot be cloned. Only one allowed per flow.');
        return null; // Return null intentionally to fail the copy
    }
    if (lowerName === 'flowhypervisor') {
        acpAlert('FlowHypervisor agents cannot be cloned. Only one allowed per flow.');
        return null; // Return null intentionally to fail the copy
    }
    const newItem = document.createElement('div');
    newItem.classList.add('canvas-item');
    if (lowerName === 'flowcreator') { // This block is for creating the item, not preventing clone.
        newItem.textContent = agentName;
        newItem.id = 'flowcreator';
    } else if (lowerName === 'flowhypervisor') {
        newItem.textContent = agentName;
        newItem.id = 'flowhypervisor';
    } else {
        const registration = registerItem(agentName);
        newItem.textContent = `${agentName} (${registration.count})`;
        newItem.id = registration.id;
    }
    setCanvasItemMetadata(newItem, agentName, originalItem.dataset.agentPurpose || null);
    newItem.style.left = originalItem.style.left;
    newItem.style.top = originalItem.style.top;

    applyAgentTypeClass(newItem, lowerName);
    appendInputTriangles(newItem, lowerName);
    appendOutputTriangles(newItem, lowerName);
    appendLedIndicator(newItem);

    canvasContent.appendChild(newItem);
    makeDraggable(newItem);
    return newItem;
}

// ========================================
// CANVAS ITEM DRAGGING
// ========================================

/**
 * Make a canvas item draggable within the submonitor container.
 * Supports multi-selection group drag and Ctrl+Drag copy.
 * @param {HTMLElement} el - The canvas item to make draggable
 */
function makeDraggable(el) {
    el.tabIndex = 0;
    el.querySelectorAll('.input-triangle, .output-triangle').forEach(port => {
        port.tabIndex = 0; port.setAttribute('role', 'button');
        port.setAttribute('aria-label', el.dataset.agentName + ': ' + (port.classList.contains('input-triangle') ? 'input' : 'output') + (port.classList.contains('output-2') ? ' 2' : ' 1'));
    });
    // One controller per canvas, including nodes restored from files or history.
    ACP.nodeMove ||= window.FlowCanvasInteractions.nodeDrag({
        viewport: submonitor,
        duplicate: async data => {
            ACP.editorBusy = true; ACP.refreshEditor?.();
            try {
                const copy = await ACP.duplicateSelection({ offset: 0, deferHistory: true });
                if (!copy) throw new Error('This selection contains an agent limited to one per flow.');
                data.copy = copy;
                data.positions = new Map([...copy.copies].map(([original, item]) => [item, data.positions.get(original)]));
            } finally { ACP.editorBusy = false; ACP.refreshEditor?.(); }
        },
        move: (data, dx, dy) => {
            data.positions.forEach((before, item) => {
                item.style.left = Math.max(0, before.left + dx / data.zoom) + 'px';
                item.style.top = Math.max(0, before.top + dy / data.zoom) + 'px';
                updateAttachedConnections(item);
            });
            updateCanvasContentSize();
        },
        finish: async (data, cancelled) => {
            if (cancelled) {
                if (data.copy) {
                    ACP.editorBusy = true;
                    try { for (const item of data.copy.copies.values()) await deleteCanvasItemWithoutUndo(item.id); }
                    finally { ACP.editorBusy = false; }
                } else {
                    data.positions.forEach((before, item) => {
                        item.style.left = before.left + 'px'; item.style.top = before.top + 'px';
                        updateAttachedConnections(item);
                    });
                }
                deselectAll(); data.originals.forEach(item => { if (item.isConnected) selectItem(item, true); });
                hasUnsavedChanges = data.dirty;
                updateSaveButtonState();
            } else if (data.copy) data.copy.record();
            else {
                const moves = [...data.positions].map(([item, before]) => ({
                    id: item.id, before, after: { left: parseFloat(item.style.left), top: parseFloat(item.style.top) }
                })).filter(move => move.before.left !== move.after.left || move.before.top !== move.after.top);
                if (moves.length) {
                    const apply = key => {
                        moves.forEach(move => {
                            const item = document.getElementById(move.id);
                            if (!item) return;
                            item.style.left = move[key].left + 'px'; item.style.top = move[key].top + 'px';
                            updateAttachedConnections(item);
                        });
                        updateCanvasContentSize();
                    };
                    undoManager.record({ type: 'MOVE_ITEMS', undo: () => apply('before'), redo: () => apply('after') });
                    markDirty();
                }
            }
            updateCanvasContentSize(); ACP.refreshEditor?.();
        },
        failed: error => acpAlert(error.message)
    });
    ACP.cancelMove = ACP.nodeMove.cancel;
    el.addEventListener('pointerdown', event => {
        if (event.button !== 0 || event.target.closest('.input-triangle, .output-triangle, button, input, textarea, select, a')) return;
        event.preventDefault(); event.stopPropagation();
        if (ACP.nodeMove.active) return;
        ACP.cancelConnection?.();
        if (!ACP.selectedItems.has(el)) selectItem(el, window.FlowCanvasInteractions.modified(event));
        ACP.refreshEditor?.(); submonitor.focus({ preventScroll: true });
        if (ACP.canEdit && !ACP.canEdit()) return;
        const originals = [...ACP.selectedItems].filter(item => item.matches?.('.canvas-item'));
        const positions = new Map(originals.map(item => [item, {
            left: parseFloat(item.style.left) || 0, top: parseFloat(item.style.top) || 0
        }]));
        ACP.nodeMove.start(event, { positions, originals, zoom: ACP.zoom, dirty: hasUnsavedChanges });
    });

}

// ========================================
// SELECTION LOGIC
// ========================================

function selectItem(item, multi = false) {
    if (!multi) deselectAll();
    if (!ACP.selectedItems.has(item)) {
        ACP.selectedItems.add(item);
        if (item.classList) item.classList.add('selected');
    }
}

function toggleSelection(item) { // eslint-disable-line no-unused-vars
    if (ACP.selectedItems.has(item)) {
        ACP.selectedItems.delete(item);
        if (item.classList) item.classList.remove('selected');
    } else {
        ACP.selectedItems.add(item);
        if (item.classList) item.classList.add('selected');
    }
}

function selectConnection(conn, multi = false) {
    if (!multi) deselectAll();
    if (!ACP.selectedItems.has(conn)) {
        ACP.selectedItems.add(conn);
        conn.path.classList.add('selected');
    }
}

function toggleConnectionSelection(conn) {
    if (ACP.selectedItems.has(conn)) {
        ACP.selectedItems.delete(conn);
        conn.path.classList.remove('selected');
    } else {
        ACP.selectedItems.add(conn);
        conn.path.classList.add('selected');
    }
}

function deselectAll() {
    ACP.selectedItems.forEach(item => {
        if (item.classList) item.classList.remove('selected');
        if (item.path) item.path.classList.remove('selected');
    });
    ACP.selectedItems.clear();
}

// ========================================
// SELECTION BOX
// ========================================

function startSelectionBox(e) {
    ACP.isSelecting = true;
    ACP.selectionInitial = new Set(ACP.selectedItems);
    ACP.selectionPointerId = e.pointerId;
    submonitor.setPointerCapture(e.pointerId);
    // canvasContent's rect already accounts for scroll offset, so no manual add.
    const rect = canvasContent.getBoundingClientRect();
    ACP.initialBoxX = (e.clientX - rect.left) / ACP.zoom;
    ACP.initialBoxY = (e.clientY - rect.top) / ACP.zoom;
    ACP.selectionBox.style.left = ACP.initialBoxX + 'px';
    ACP.selectionBox.style.top = ACP.initialBoxY + 'px';
    ACP.selectionBox.style.width = '0px';
    ACP.selectionBox.style.height = '0px';
    ACP.selectionBox.style.display = 'block';
}

function isIntersecting(r1, r2) {
    return !(r2.left > r1.right || r2.right < r1.left || r2.top > r1.bottom || r2.bottom < r1.top);
}

// ========================================
// SVG CONNECTION HELPERS
// ========================================

function getCenter(el) {
    const rect = el.getBoundingClientRect();
    // Connections are drawn inside #canvas-content (the scrollable content layer),
    // so center coordinates must be expressed in canvas-content space.
    const containerRect = canvasContent.getBoundingClientRect();
    return {
        x: (rect.left + rect.width / 2 - containerRect.left) / ACP.zoom,
        y: (rect.top + rect.height / 2 - containerRect.top) / ACP.zoom
    };
}

function setPathD(x1, y1, x2, y2, ...paths) {
    const d = window.FlowCanvasInteractions.connectionPath(x1, y1, x2, y2);
    paths.forEach(p => p.setAttribute('d', d));
}

function createConnectionGroup() {
    const group = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    group.classList.add('connection-group');
    const visiblePath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    visiblePath.classList.add('connection-path');
    const hitPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    hitPath.classList.add('connection-hit-area');
    group.appendChild(visiblePath);
    group.appendChild(hitPath);
    ACP.svgLayer.appendChild(group);
    return { group, visiblePath, hitPath };
}

/**
 * Redraw all connections attached to the given node.
 * Uses outputSlot/inputSlot to pick the correct triangle anchors.
 */
function updateAttachedConnections(node) {
    ACP.connections.forEach(conn => {
        if (conn.source !== node && conn.target !== node) return;

        const outputSlot = parseInt(conn.outputSlot) || 0;
        let startEl;
        if (outputSlot === 1) startEl = conn.source.querySelector('.output-triangle.output-1');
        else if (outputSlot === 2) startEl = conn.source.querySelector('.output-triangle.output-2');
        if (!startEl) startEl = conn.source.querySelector('.output-triangle');
        if (!startEl) {
            console.warn(`[Draw] Missing output triangle for ${conn.source.id} (Slot: ${outputSlot})`);
            return;
        }

        const inputSlot = parseInt(conn.inputSlot) || 0;
        let endEl;
        if (inputSlot === 1) endEl = conn.target.querySelector('.input-triangle.input-1');
        else if (inputSlot === 2) endEl = conn.target.querySelector('.input-triangle.input-2');
        if (!endEl) endEl = conn.target.querySelector('.input-triangle');
        if (!endEl) {
            console.warn(`[Draw] Missing input triangle for ${conn.target.id} (Slot: ${inputSlot})`);
            return;
        }

        const startPos = getCenter(startEl);
        const endPos = getCenter(endEl);
        if (isNaN(startPos.x) || isNaN(startPos.y) || isNaN(endPos.x) || isNaN(endPos.y)) {
            console.error(`[Draw] Invalid coordinates for connection ${conn.source.id}->${conn.target.id}`);
            return;
        }
        setPathD(startPos.x, startPos.y, endPos.x, endPos.y, conn.visiblePath, conn.hitPath);
    });
}

// ========================================
// CONNECTION REMOVAL
// ========================================

/**
 * Remove a connection and update backend configs.
 * @param {Object} conn - The connection object to remove
 */
function removeConnection(conn) {
    const idx = ACP.connections.indexOf(conn);
    if (idx > -1) {
        const sourceAgentName = conn.source.dataset.agentName || '';
        const targetAgentName = conn.target.dataset.agentName || '';
        const sourceId = conn.source.id;
        const targetId = conn.target.id;

        if (targetAgentName.toLowerCase() === 'raiser') updateRaiserConnection(targetId, 'source', sourceId, 'remove');
        if (targetAgentName.toLowerCase() === 'emailer') updateEmailerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'raiser') updateRaiserConnection(sourceId, 'target', targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'monitor-log') updateMonitorLogConnection(targetId, sourceId, 'remove');
        if (targetAgentName.toLowerCase() === 'ender') updateEnderConnection(targetId, conn.source, 'remove', 'input');
        if (sourceAgentName.toLowerCase() === 'ender') updateEnderConnection(sourceId, conn.target, 'remove', 'output');
        if (sourceAgentName.toLowerCase() === 'starter') updateStarterConnection(sourceId, targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'notifier') updateNotifierConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'notifier') updateNotifierConnection(sourceId, 'target', targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'croner') updateCronerConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'croner') updateCronerConnection(sourceId, 'target', targetId, 'remove');

        if (targetAgentName.toLowerCase() === 'or') {
            if (conn.inputSlot === 1) updateOrAgentConnection(targetId, 'source_1', sourceId, 'remove');
            else if (conn.inputSlot === 2) updateOrAgentConnection(targetId, 'source_2', sourceId, 'remove');
        }
        if (sourceAgentName.toLowerCase() === 'or') updateOrAgentConnection(sourceId, 'target', targetId, 'remove');

        if (targetAgentName.toLowerCase() === 'and') {
            if (conn.inputSlot === 1) updateAndAgentConnection(targetId, 'source_1', sourceId, 'remove');
            else if (conn.inputSlot === 2) updateAndAgentConnection(targetId, 'source_2', sourceId, 'remove');
        }
        if (sourceAgentName.toLowerCase() === 'and') updateAndAgentConnection(sourceId, 'target', targetId, 'remove');

        if (targetAgentName.toLowerCase() === 'cleaner') updateCleanerConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'cleaner') updateCleanerConnection(sourceId, 'target', targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'camcorder') updateCamcorderConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'globber') updateGlobberConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'grepper') updateGrepperConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'editor') updateEditorConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'recorder') updateRecorderConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'whisperer') updateWhispererConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'audioplayer') updateAudioPlayerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'videoplayer') updateVideoPlayerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'talker') updateTalkerConnection(sourceId, targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'mover') updateMoverConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'mover') updateMoverConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'deleter') updateDeleterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'deleter') updateDeleterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'executer') updateExecuterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'executer') updateExecuterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'ssher') updateSsherConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'ssher') updateSsherConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'scper') updateScperConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'scper') updateScperConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'sqler') updateSqlerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'sqler') updateSqlerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'prompter') updatePrompterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'prompter') updatePrompterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'gitter') updateGitterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'gitter') updateGitterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'dockerer') updateDockererConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'dockerer') updateDockererConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'mcp doctor') updateMcpDoctorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'mcp doctor') updateMcpDoctorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'instant messaging doctor') updateInstantMessagingDoctorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'instant messaging doctor') updateInstantMessagingDoctorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'pser') updatePserConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'pser') updatePserConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'telegrammer') updateTelegrammerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'telegrammer') updateTelegrammerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'whatsapper') updateWhatsapperConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'whatsapper') updateWhatsapperConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'teletlamatini') updateTeletlamatiniConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'teletlamatini') updateTeletlamatiniConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'acpxer') updateAcpxerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'acpxer') updateAcpxerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kuberneter') updateKuberneterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kuberneter') updateKuberneterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'apirer') updateApirerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'apirer') updateApirerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'unrealer') updateUnrealerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'unrealer') updateUnrealerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'blenderer') updateBlendererConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'blenderer') updateBlendererConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'playwrighter') updatePlaywrighterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'playwrighter') updatePlaywrighterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'reviewer') updateReviewerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'reviewer') updateReviewerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'analyzer') updateAnalyzerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'analyzer') updateAnalyzerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'jenkinser') updateJenkinserConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'jenkinser') updateJenkinserConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'crawler') updateCrawlerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'crawler') updateCrawlerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'summarizer') updateSummarizerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'summarizer') updateSummarizerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'mouser') updateMouserConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'windower') updateWindowerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'discoverer') updateDiscovererConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'nmapper') updateNmapperConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'pptxer') updatePptxerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'pdfer') updatePdferConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'terminater') updateTerminaterConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'torrenter') updateTorrenterConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'latexer') updateLatexerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'kalier') updateKalierConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'stm32er') updateStm32erConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'esp32er') updateEsp32erConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'esphomer') updateEsphomerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'arduiner') updateArduinerConnection(sourceId, targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'file-interpreter') updateFileInterpreterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'file-interpreter') updateFileInterpreterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'image-interpreter') updateImageInterpreterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'image-interpreter') updateImageInterpreterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'video-analyzer') updateVideoAnalyzerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'video-analyzer') updateVideoAnalyzerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kyberkeygen') updateKyberKeyGenConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kyberencryptor') updateKyberEncryptorConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kyberdecryptor') updateKyberDecryptorConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kybersigner') updateKyberSignerConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kyberverifsign') updateKyberVerifSignConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kybercertissuer') updateKyberCertIssuerConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'netspeed-calculator') updateNetSpeedCalculatorConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'tlamatini-controller') updateTlamatiniControllerConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'tlachihuani-controller') updateTlachihuaniControllerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kyberkeygen') updateKyberKeyGenConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kyberencryptor') updateKyberEncryptorConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kyberdecryptor') updateKyberDecryptorConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kybersigner') updateKyberSignerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kyberverifsign') updateKyberVerifSignConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kybercertissuer') updateKyberCertIssuerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'netspeed-calculator') updateNetSpeedCalculatorConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'tlamatini-controller') updateTlamatiniControllerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'tlachihuani-controller') updateTlachihuaniControllerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'file-creator') updateFileCreatorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'file-creator') updateFileCreatorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'file-extractor') updateFileExtractorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'file-extractor') updateFileExtractorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'legacybufferkeys') updateLegacyBufferKeysConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'legacybufferkeys') updateLegacyBufferKeysConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kyber-cipher') updateKyberCipherConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kyber-cipher') updateKyberCipherConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kyber-decipher') updateKyberDecipherConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kyber-decipher') updateKyberDecipherConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'parametrizer') updateParametrizerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'parametrizer') updateParametrizerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'flowbacker') updateFlowBackerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'flowbacker') updateFlowBackerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'barrier') updateBarrierConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'barrier') updateBarrierConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'j-decompiler') updateJDecompilerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'j-decompiler') updateJDecompilerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'de-compresser') updateDeCompresserConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'de-compresser') updateDeCompresserConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'googler') updateGooglerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'googler') updateGooglerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'counter') updateCounterConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'counter') {
            if (conn.outputSlot === 1) updateCounterConnection(sourceId, 'target_l', targetId, 'remove');
            else if (conn.outputSlot === 2) updateCounterConnection(sourceId, 'target_g', targetId, 'remove');
        }

        conn.path.remove();
        ACP.connections.splice(idx, 1);
        ACP.selectedItems.delete(conn);
    }
}

/**
 * Remove all connections for a node (with optional skip list for batch deletes).
 * @param {HTMLElement} node
 * @param {Set|null} deletingNodes - Nodes being deleted (skip config updates for them)
 */
function removeConnectionsFor(node, deletingNodes = null) { // eslint-disable-line no-unused-vars
    for (let i = ACP.connections.length - 1; i >= 0; i--) {
        const conn = ACP.connections[i];
        if (conn.source !== node && conn.target !== node) continue;

        const sourceAgentName = conn.source.dataset.agentName || '';
        const targetAgentName = conn.target.dataset.agentName || '';
        const sourceId = conn.source.id;
        const targetId = conn.target.id;
        const sourceBeingDeleted = deletingNodes && deletingNodes.has(conn.source);
        const targetBeingDeleted = deletingNodes && deletingNodes.has(conn.target);

        if (targetAgentName.toLowerCase() === 'raiser' && !targetBeingDeleted) updateRaiserConnection(targetId, 'source', sourceId, 'remove');
        if (targetAgentName.toLowerCase() === 'emailer' && !targetBeingDeleted) updateEmailerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'raiser' && !sourceBeingDeleted) updateRaiserConnection(sourceId, 'target', targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'monitor-log' && !targetBeingDeleted) updateMonitorLogConnection(targetId, sourceId, 'remove');
        if (targetAgentName.toLowerCase() === 'ender' && !targetBeingDeleted) updateEnderConnection(targetId, conn.source, 'remove');
        if (sourceAgentName.toLowerCase() === 'starter' && !sourceBeingDeleted) updateStarterConnection(sourceId, targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'cleaner' && !targetBeingDeleted) updateCleanerConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'cleaner' && !sourceBeingDeleted) updateCleanerConnection(sourceId, 'target', targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'camcorder' && !sourceBeingDeleted) updateCamcorderConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'globber' && !sourceBeingDeleted) updateGlobberConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'grepper' && !sourceBeingDeleted) updateGrepperConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'editor' && !sourceBeingDeleted) updateEditorConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'recorder' && !sourceBeingDeleted) updateRecorderConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'whisperer' && !sourceBeingDeleted) updateWhispererConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'audioplayer' && !sourceBeingDeleted) updateAudioPlayerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'videoplayer' && !sourceBeingDeleted) updateVideoPlayerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'talker' && !sourceBeingDeleted) updateTalkerConnection(sourceId, targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'mover' && !targetBeingDeleted) updateMoverConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'mover' && !sourceBeingDeleted) updateMoverConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'deleter' && !targetBeingDeleted) updateDeleterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'deleter' && !sourceBeingDeleted) updateDeleterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'executer' && !targetBeingDeleted) updateExecuterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'executer' && !sourceBeingDeleted) updateExecuterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'pythonxer' && !targetBeingDeleted) updatePythonxerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'pythonxer' && !sourceBeingDeleted) updatePythonxerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'ssher' && !targetBeingDeleted) updateSsherConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'ssher' && !sourceBeingDeleted) updateSsherConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'scper' && !targetBeingDeleted) updateScperConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'scper' && !sourceBeingDeleted) updateScperConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'sqler' && !targetBeingDeleted) updateSqlerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'sqler' && !sourceBeingDeleted) updateSqlerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'prompter' && !targetBeingDeleted) updatePrompterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'prompter' && !sourceBeingDeleted) updatePrompterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'gitter' && !targetBeingDeleted) updateGitterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'gitter' && !sourceBeingDeleted) updateGitterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'dockerer' && !targetBeingDeleted) updateDockererConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'dockerer' && !sourceBeingDeleted) updateDockererConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'mcp doctor' && !targetBeingDeleted) updateMcpDoctorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'mcp doctor' && !sourceBeingDeleted) updateMcpDoctorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'instant messaging doctor' && !targetBeingDeleted) updateInstantMessagingDoctorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'instant messaging doctor' && !sourceBeingDeleted) updateInstantMessagingDoctorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'pser' && !targetBeingDeleted) updatePserConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'pser' && !sourceBeingDeleted) updatePserConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'telegrammer' && !targetBeingDeleted) updateTelegrammerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'telegrammer' && !sourceBeingDeleted) updateTelegrammerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'whatsapper' && !targetBeingDeleted) updateWhatsapperConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'whatsapper' && !sourceBeingDeleted) updateWhatsapperConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'teletlamatini' && !targetBeingDeleted) updateTeletlamatiniConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'teletlamatini' && !sourceBeingDeleted) updateTeletlamatiniConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'acpxer' && !targetBeingDeleted) updateAcpxerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'acpxer' && !sourceBeingDeleted) updateAcpxerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kuberneter' && !targetBeingDeleted) updateKuberneterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kuberneter' && !sourceBeingDeleted) updateKuberneterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'apirer' && !targetBeingDeleted) updateApirerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'apirer' && !sourceBeingDeleted) updateApirerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'unrealer' && !targetBeingDeleted) updateUnrealerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'unrealer' && !sourceBeingDeleted) updateUnrealerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'blenderer' && !targetBeingDeleted) updateBlendererConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'blenderer' && !sourceBeingDeleted) updateBlendererConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'playwrighter' && !targetBeingDeleted) updatePlaywrighterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'playwrighter' && !sourceBeingDeleted) updatePlaywrighterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'reviewer' && !targetBeingDeleted) updateReviewerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'reviewer' && !sourceBeingDeleted) updateReviewerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'analyzer' && !targetBeingDeleted) updateAnalyzerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'analyzer' && !sourceBeingDeleted) updateAnalyzerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'jenkinser' && !targetBeingDeleted) updateJenkinserConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'jenkinser' && !sourceBeingDeleted) updateJenkinserConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'crawler' && !targetBeingDeleted) updateCrawlerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'crawler' && !sourceBeingDeleted) updateCrawlerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'summarizer' && !targetBeingDeleted) updateSummarizerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'summarizer' && !sourceBeingDeleted) updateSummarizerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'mouser' && !sourceBeingDeleted) updateMouserConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'windower' && !sourceBeingDeleted) updateWindowerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'discoverer' && !sourceBeingDeleted) updateDiscovererConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'nmapper' && !sourceBeingDeleted) updateNmapperConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'pptxer' && !sourceBeingDeleted) updatePptxerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'pdfer' && !sourceBeingDeleted) updatePdferConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'terminater' && !sourceBeingDeleted) updateTerminaterConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'torrenter' && !sourceBeingDeleted) updateTorrenterConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'latexer' && !sourceBeingDeleted) updateLatexerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'kalier' && !sourceBeingDeleted) updateKalierConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'stm32er' && !sourceBeingDeleted) updateStm32erConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'esp32er' && !sourceBeingDeleted) updateEsp32erConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'esphomer' && !sourceBeingDeleted) updateEsphomerConnection(sourceId, targetId, 'remove');
        if (sourceAgentName.toLowerCase() === 'arduiner' && !sourceBeingDeleted) updateArduinerConnection(sourceId, targetId, 'remove');
        if (targetAgentName.toLowerCase() === 'file-interpreter' && !targetBeingDeleted) updateFileInterpreterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'file-interpreter' && !sourceBeingDeleted) updateFileInterpreterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'image-interpreter' && !targetBeingDeleted) updateImageInterpreterConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'image-interpreter' && !sourceBeingDeleted) updateImageInterpreterConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'video-analyzer' && !targetBeingDeleted) updateVideoAnalyzerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'video-analyzer' && !sourceBeingDeleted) updateVideoAnalyzerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kyberkeygen' && !targetBeingDeleted) updateKyberKeyGenConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kyberencryptor' && !targetBeingDeleted) updateKyberEncryptorConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kyberdecryptor' && !targetBeingDeleted) updateKyberDecryptorConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kybersigner' && !targetBeingDeleted) updateKyberSignerConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kyberverifsign' && !targetBeingDeleted) updateKyberVerifSignConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'kybercertissuer' && !targetBeingDeleted) updateKyberCertIssuerConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'netspeed-calculator' && !targetBeingDeleted) updateNetSpeedCalculatorConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'tlamatini-controller' && !targetBeingDeleted) updateTlamatiniControllerConnection(targetId, sourceId, 'remove', 'source');
        if (targetAgentName.toLowerCase() === 'tlachihuani-controller' && !targetBeingDeleted) updateTlachihuaniControllerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kyberkeygen' && !sourceBeingDeleted) updateKyberKeyGenConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kyberencryptor' && !sourceBeingDeleted) updateKyberEncryptorConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kyberdecryptor' && !sourceBeingDeleted) updateKyberDecryptorConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kybersigner' && !sourceBeingDeleted) updateKyberSignerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kyberverifsign' && !sourceBeingDeleted) updateKyberVerifSignConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'kybercertissuer' && !sourceBeingDeleted) updateKyberCertIssuerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'netspeed-calculator' && !sourceBeingDeleted) updateNetSpeedCalculatorConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'tlamatini-controller' && !sourceBeingDeleted) updateTlamatiniControllerConnection(sourceId, targetId, 'remove', 'target');
        if (sourceAgentName.toLowerCase() === 'tlachihuani-controller' && !sourceBeingDeleted) updateTlachihuaniControllerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'file-creator' && !targetBeingDeleted) updateFileCreatorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'file-creator' && !sourceBeingDeleted) updateFileCreatorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'file-extractor' && !targetBeingDeleted) updateFileExtractorConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'file-extractor' && !sourceBeingDeleted) updateFileExtractorConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'legacybufferkeys' && !targetBeingDeleted) updateLegacyBufferKeysConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'legacybufferkeys' && !sourceBeingDeleted) updateLegacyBufferKeysConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kyber-cipher' && !targetBeingDeleted) updateKyberCipherConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kyber-cipher' && !sourceBeingDeleted) updateKyberCipherConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'kyber-decipher' && !targetBeingDeleted) updateKyberDecipherConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'kyber-decipher' && !sourceBeingDeleted) updateKyberDecipherConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'parametrizer' && !targetBeingDeleted) updateParametrizerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'parametrizer' && !sourceBeingDeleted) updateParametrizerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'flowbacker' && !targetBeingDeleted) updateFlowBackerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'flowbacker' && !sourceBeingDeleted) updateFlowBackerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'barrier' && !targetBeingDeleted) updateBarrierConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'barrier' && !sourceBeingDeleted) updateBarrierConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'j-decompiler' && !targetBeingDeleted) updateJDecompilerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'j-decompiler' && !sourceBeingDeleted) updateJDecompilerConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'de-compresser' && !targetBeingDeleted) updateDeCompresserConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'de-compresser' && !sourceBeingDeleted) updateDeCompresserConnection(sourceId, targetId, 'remove', 'target');
        if (targetAgentName.toLowerCase() === 'googler' && !targetBeingDeleted) updateGooglerConnection(targetId, sourceId, 'remove', 'source');
        if (sourceAgentName.toLowerCase() === 'googler' && !sourceBeingDeleted) updateGooglerConnection(sourceId, targetId, 'remove', 'target');

        if (targetAgentName.toLowerCase() === 'asker' && !targetBeingDeleted) updateAskerConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'asker' && !sourceBeingDeleted) {
            if (conn.outputSlot === 1) updateAskerConnection(sourceId, 'target_a', targetId, 'remove');
            else if (conn.outputSlot === 2) updateAskerConnection(sourceId, 'target_b', targetId, 'remove');
        }
        if (targetAgentName.toLowerCase() === 'forker' && !targetBeingDeleted) updateForkerConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'forker' && !sourceBeingDeleted) {
            if (conn.outputSlot === 1) updateForkerConnection(sourceId, 'target_a', targetId, 'remove');
            else if (conn.outputSlot === 2) updateForkerConnection(sourceId, 'target_b', targetId, 'remove');
        }
        if (targetAgentName.toLowerCase() === 'counter' && !targetBeingDeleted) updateCounterConnection(targetId, 'source', sourceId, 'remove');
        if (sourceAgentName.toLowerCase() === 'counter' && !sourceBeingDeleted) {
            if (conn.outputSlot === 1) updateCounterConnection(sourceId, 'target_l', targetId, 'remove');
            else if (conn.outputSlot === 2) updateCounterConnection(sourceId, 'target_g', targetId, 'remove');
        }

        conn.path.remove();
        ACP.connections.splice(i, 1);
        ACP.selectedItems.delete(conn);
    }
}

// ========================================
// AGENT LIST POPULATION
// ========================================

/**
 * Fetch the description/type for an agent slot from the backend.
 * @param {string} agentName - e.g., "agent-1"
 * @returns {string|null} Description text or null if not found
 */
async function loadAgentDescription(agentName) {
    try {
        const response = await fetch(`/agent/load_agent_description/${agentName}/`, {
            headers: getHeaders()
        });
        if (response.status === 404) return null;
        if (!response.ok) { console.error('HTTP Error: ' + response.status); return null; }
        const content = await response.text();
        if (content === 'Agent not found in database') return null;
        return content;
    } catch (error) {
        console.error('Error loading agent description:', error);
        return null;
    }
}

/**
 * Populate the agents list panel with draggable agent tool items.
 */
async function populateAgentsList() {
    const agentsList = document.getElementById('agents-list');
    if (!agentsList) return;
    initAgentListTooltips();
    agentsList.innerHTML = '';
    agentsList.setAttribute('aria-busy', 'true');
    const search = document.getElementById('acp-agent-search');
    const empty = document.getElementById('acp-agent-search-empty');
    let loading = true;
    const query = () => (search?.value || '').trim().toLowerCase();
    const matches = name => name.toLowerCase().includes(query());
    const filterAgents = () => {
        hideAgentPurposeTooltip();
        let visible = 0;
        for (const item of agentsList.querySelectorAll('.agent-tool-item')) {
            item.hidden = !matches(item.dataset.content);
            if (!item.hidden) visible++;
        }
        if (empty) empty.hidden = loading || !query() || visible > 0;
    };
    // Replacing this handler also keeps a catalog reload from stacking listeners.
    if (search) search.oninput = filterAgents;
    if (empty) empty.hidden = true;

    for (let i = 1; i <= ACP.MAX_AGENTS; i++) {
        const agentName = `agent-${i}`;
        const description = await loadAgentDescription(agentName);
        if (description === null) break; // Stop on first missing agent

        const atomDiv = document.createElement('div');
        atomDiv.classList.add('agent-tool-item');
        atomDiv.setAttribute('draggable', 'true');
        atomDiv.dataset.content = description;
        atomDiv.dataset.agentPurpose = getAgentPurposeForName(description);

        const iconDiv = document.createElement('div');
        iconDiv.classList.add('agent-tool-icon');
        applyAgentToolIconStyle(iconDiv, description);

        const span = document.createElement('span');
        span.textContent = description;

        atomDiv.appendChild(iconDiv);
        atomDiv.appendChild(span);
        // The user can already be searching while descriptions arrive.
        atomDiv.hidden = !matches(description);
        agentsList.appendChild(atomDiv);
    }
    loading = false;
    agentsList.setAttribute('aria-busy', 'false');
    filterAgents();
}

// ========================================
// CANVAS EVENT HANDLERS (Connection drawing, Selection, Double-click)
// These are registered during initACPCanvas() in acp-layout.js
// ========================================

/**
 * Initialize all canvas event listeners.
 * Must be called after the DOM is ready and ACP.svgLayer / ACP.selectionBox are set.
 */
function initCanvasEvents() {
    // Wire up the SVG connections layer
    ACP.svgLayer = document.getElementById('connections-layer');

    // Create the rubber-band selection box element if it doesn't exist.
    // It lives inside #canvas-content so its absolute coordinates share the same
    // reference frame as canvas items (and scroll together with them).
    if (!document.getElementById('selection-box')) {
        const sb = document.createElement('div');
        sb.id = 'selection-box';
        canvasContent.appendChild(sb);
    }
    ACP.selectionBox = document.getElementById('selection-box');
    ACP.cancelSelection = () => {
        ACP.isSelecting = false; ACP.selectionBox.style.display = 'none';
        if (ACP.selectionPointerId !== undefined && submonitor.hasPointerCapture(ACP.selectionPointerId)) submonitor.releasePointerCapture(ACP.selectionPointerId);
        ACP.selectionPointerId = undefined;
    };
    window.addEventListener('blur', ACP.cancelSelection);
    document.addEventListener('pointercancel', ACP.cancelSelection);
    submonitor.addEventListener('lostpointercapture', ACP.cancelSelection);

    const agentsList = document.getElementById('agents-list');

    // ---- Agent List: Drag Start ----
    agentsList.addEventListener('dragstart', (e) => {
        const item = e.target.closest('.agent-tool-item');
        if (item) {
            ACP.draggedItemContent = item.dataset.content;
            e.dataTransfer.effectAllowed = 'copy';
            e.dataTransfer.setData('text/plain', ACP.draggedItemContent);
        }
    });

    // ---- Canvas: DragOver and Drop ----
    submonitor.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.dataTransfer.dropEffect = 'copy';
    });

    submonitor.addEventListener('drop', (e) => {
        e.preventDefault();
        const content = e.dataTransfer.getData('text/plain');
        if (content) createCanvasItem(e.clientX, e.clientY, content);
    });

    // ---- Canvas Background: Deselect + Start Selection Box ----
    submonitor.addEventListener('pointerdown', (e) => {
        if (e.button !== 0) return;
        ACP.cancelConnection?.();
        if (e.target.classList.contains('input-triangle') ||
            e.target.classList.contains('output-triangle') ||
            e.target.classList.contains('connection-hit-area') ||
            e.target.closest('.canvas-item')) {
            return;
        }
        if (e.target === submonitor || e.target === canvasContent || e.target.id === 'connections-layer') {
            if (!e.ctrlKey && !e.metaKey) deselectAll();
            e.preventDefault(); submonitor.focus({ preventScroll: true }); startSelectionBox(e);
        }
    });

    // One shared connection gesture for both flow editors.
    const drag = window.FlowCanvasInteractions.connectionDrag({
        viewport: submonitor,
        canEdit: () => !ACP.canEdit || ACP.canEdit(),
        targetAt: event => {
            const target = document.elementFromPoint(event.clientX, event.clientY)?.closest('.input-triangle');
            return target && canvasContent.contains(target) ? target : null;
        },
        begin: port => {
            ACP.isConnecting = true;
            ACP.sourceNode = port.closest('.canvas-item');
            ACP.sourceOutputEl = port;
            ACP.tempPath = createConnectionGroup();
            ACP.tempPath.group.style.pointerEvents = 'none';
            ACP.tempPath.group.classList.add('connection-preview');
            const point = getCenter(port);
            setPathD(point.x, point.y, point.x, point.y, ACP.tempPath.visiblePath, ACP.tempPath.hitPath);
            return ACP.tempPath;
        },
        move: (preview, event) => {
            const point = getCenter(ACP.sourceOutputEl);
            const rect = canvasContent.getBoundingClientRect();
            setPathD(point.x, point.y, (event.clientX - rect.left) / ACP.zoom,
                (event.clientY - rect.top) / ACP.zoom, preview.visiblePath, preview.hitPath);
        },
        complete: (_preview, target) => finishConnection(target),
        dispose: (preview, keep) => {
            if (!keep) preview.group.remove();
            else preview.group.classList.remove('connection-preview');
            ACP.isConnecting = false; ACP.tempPath = null;
            ACP.sourceNode = null; ACP.sourceOutputEl = null;
        }
    });
    ACP.cancelConnection = drag.cancel;
    submonitor.addEventListener('pointerdown', e => {
        if (e.button !== 0) return;
        if (e.target.classList.contains('output-triangle')) {
            e.preventDefault(); e.stopPropagation();
            drag.start(e.target, e.pointerId);
        } else if (e.target.classList.contains('connection-hit-area')) {
            e.preventDefault(); e.stopPropagation(); drag.cancel();
            const conn = ACP.connections.find(c => c.path === e.target.closest('.connection-group'));
            if (conn) {
                if (window.FlowCanvasInteractions.modified(e)) toggleConnectionSelection(conn);
                else selectConnection(conn, false);
                ACP.refreshEditor?.();
            }
        }
    });
    submonitor.addEventListener('keydown', e => {
        if (!e.target.matches('.input-triangle, .output-triangle') || !['Enter', ' '].includes(e.key)) return;
        e.preventDefault(); e.stopPropagation();
        if (e.target.matches('.output-triangle')) drag.start(e.target);
        else if (drag.active?.pointerId === undefined) drag.finish(e.target);
    });

    ACP.configureItem = async (item) => {
        if (!item) return;
            const agentId = item.id;
            const agentDesc = (item.dataset.agentName || '').toLowerCase();

            // Intercept Parametrizer to show custom mapping dialog
            if (agentDesc === 'parametrizer') {
                if (typeof openParametrizerDialog === 'function') {
                    await openParametrizerDialog(agentId);
                } else {
                    console.error('openParametrizerDialog function not found');
                }
                return;
            }

            const onConfigSaved = (savedData) => {
                console.log("Configuration saved:", savedData);
                ACP.nodeConfigs.set(agentId, savedData);
                markDirty();
            };

            try {
                const response = await fetch(`/agent/load_agent_config/${agentId}/`, { headers: getHeaders() });
                if (response.ok) {
                    const configData = await response.json();
                    ACP.nodeConfigs.set(agentId, configData);
                    preRenderCanvasItemDialog({ id: agentId, data: configData }, onConfigSaved);
                    renderCanvasItemDialog();
                } else {
                    console.warn("No config found for", agentId);
                    preRenderCanvasItemDialog({ id: agentId, data: {} }, onConfigSaved);
                    renderCanvasItemDialog();
                }
            } catch (err) {
                console.error("Error loading config:", err);
            }

    };
    submonitor.addEventListener('dblclick', async (e) => {
        if (e.target.closest('.input-triangle, .output-triangle, button, input, textarea, select, a')) return;
        const item = e.target.closest('.canvas-item');
        if (!item || (ACP.canEdit && !ACP.canEdit())) return;
        e.preventDefault();
        e.stopPropagation();
        selectItem(item); ACP.refreshEditor?.();
        await ACP.performEdit(() => ACP.configureItem(item));
    });

    // ---- Window: Selection Box resize ----
    window.addEventListener('pointermove', (e) => {
        if (!ACP.isSelecting) return;
        const rect = canvasContent.getBoundingClientRect();
        const currentX = (e.clientX - rect.left) / ACP.zoom;
        const currentY = (e.clientY - rect.top) / ACP.zoom;
        ACP.selectionBox.style.width = Math.abs(currentX - ACP.initialBoxX) + 'px';
        ACP.selectionBox.style.height = Math.abs(currentY - ACP.initialBoxY) + 'px';
        ACP.selectionBox.style.left = Math.min(currentX, ACP.initialBoxX) + 'px';
        ACP.selectionBox.style.top = Math.min(currentY, ACP.initialBoxY) + 'px';
        deselectAll();
        ACP.selectionInitial.forEach(item => item.path ? selectConnection(item, true) : selectItem(item, true));
        if (Math.abs(currentX - ACP.initialBoxX) > 5 || Math.abs(currentY - ACP.initialBoxY) > 5) {
            const bounds = ACP.selectionBox.getBoundingClientRect();
            canvasContent.querySelectorAll('.canvas-item').forEach(node => {
                if (isIntersecting(bounds, node.getBoundingClientRect())) selectItem(node, true);
            });
            ACP.connections.forEach(conn => {
                if (isIntersecting(bounds, conn.visiblePath.getBoundingClientRect())) selectConnection(conn, true);
            });
        }
        ACP.refreshEditor?.();
    });

    // ---- Window: Finish connection / Finish selection box ----
    window.addEventListener('pointerup', () => {
        // --- Finalize Selection Box ---
        if (ACP.isSelecting) {
            ACP.isSelecting = false;
            const boxRect = ACP.selectionBox.getBoundingClientRect();
            if (parseFloat(ACP.selectionBox.style.width) > 5 || parseFloat(ACP.selectionBox.style.height) > 5) {
                document.querySelectorAll('.canvas-item').forEach(node => {
                    if (isIntersecting(boxRect, node.getBoundingClientRect())) {
                        ACP.selectedItems.add(node);
                        node.classList.add('selected');
                    }
                });
                ACP.connections.forEach(conn => {
                    if (isIntersecting(boxRect, conn.visiblePath.getBoundingClientRect())) {
                        ACP.selectedItems.add(conn);
                        conn.path.classList.add('selected');
                    }
                });
            }
            ACP.cancelSelection();
        }

    });

    function finishConnection(targetEl) {
            let created = false;

            if (targetEl.classList.contains('input-triangle')) {
                const targetNode = targetEl.closest('.canvas-item');
                const alreadyExists = ACP.connections.some(c => c.source === ACP.sourceNode && c.target === targetNode);

                if (ACP.sourceNode !== targetNode && !alreadyExists) {
                    const targetAgentName = targetNode.dataset.agentName || '';
                    const sourceAgentName = ACP.sourceNode.dataset.agentName || '';
                    const isTargetCleaner = targetAgentName.toLowerCase() === 'cleaner';
                    const isSourceEnder = sourceAgentName.toLowerCase() === 'ender';
                    const isSourceFlowBacker = sourceAgentName.toLowerCase() === 'flowbacker';
                    const isTargetFlowBacker = targetAgentName.toLowerCase() === 'flowbacker';

                    if (isTargetCleaner && !isSourceEnder && !isSourceFlowBacker) {
                        acpAlert('Invalid Connection: Cleaner Agent only accepts input from Ender or FlowBacker Agents.');
                        return false;
                    }
                    if (isTargetCleaner && (isSourceEnder || isSourceFlowBacker)) {
                        const existingInputs = ACP.connections.filter(c => c.target === targetNode);
                        if (existingInputs.length >= 1) {
                            acpAlert('Invalid Connection: Cleaner Agent can only accept ONE input connection.');
                            return false;
                        }
                    }
                    if (isSourceEnder && !isTargetCleaner && !isTargetFlowBacker) {
                        acpAlert('Invalid Connection: Ender Agent outputs can ONLY connect to Cleaner or FlowBacker Agents.');
                        return false;
                    }
                    // FlowBacker input restriction: only Starter, Ender, Forker, Asker can connect to it
                    if (isTargetFlowBacker) {
                        const allowedSources = ['starter', 'ender', 'forker', 'asker'];
                        if (!allowedSources.includes(sourceAgentName.toLowerCase())) {
                            acpAlert('Invalid Connection: FlowBacker Agent only accepts input from Starter, Ender, Forker, or Asker Agents.');
                            return false;
                        }
                    }
                    // FlowBacker output restriction: can only connect to Cleaner
                    if (isSourceFlowBacker && !isTargetCleaner) {
                        acpAlert('Invalid Connection: FlowBacker Agent outputs can ONLY connect to Cleaner Agents.');
                        return false;
                    }

                    // Finalize the connection
                    ACP.tempPath.group.style.pointerEvents = '';
                    const newConn = {
                        source: ACP.sourceNode, target: targetNode,
                        path: ACP.tempPath.group, visiblePath: ACP.tempPath.visiblePath, hitPath: ACP.tempPath.hitPath
                    };

                    newConn.inputSlot = targetEl.classList.contains('input-1') ? 1 :
                        (targetEl.classList.contains('input-2') ? 2 : 0);
                    newConn.outputSlot = (ACP.sourceOutputEl && ACP.sourceOutputEl.classList.contains('output-1')) ? 1 :
                        ((ACP.sourceOutputEl && ACP.sourceOutputEl.classList.contains('output-2')) ? 2 : 0);

                    ACP.connections.push(newConn);
                    updateAttachedConnections(targetNode);
                    created = true;
                    markDirty();

                    const sourceId = ACP.sourceNode.id;
                    const targetId = targetNode.id;

                    // Auto-configure all agent types
                    if (targetAgentName.toLowerCase() === 'raiser') updateRaiserConnection(targetId, 'source', sourceId, 'add');
                    if (targetAgentName.toLowerCase() === 'emailer') updateEmailerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'raiser') updateRaiserConnection(sourceId, 'target', targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'monitor-log') updateMonitorLogConnection(targetId, sourceId, 'add');
                    // Only auto-configure Ender if the user has NOT already set it via the config dialog.
                    // User-saved config (ACP.nodeConfigs entry set by the dialog) always takes priority.
                    if (targetAgentName.toLowerCase() === 'ender') {
                        if (!ACP.nodeConfigs.has(targetId)) {
                            updateEnderConnection(targetId, ACP.sourceNode, 'add', 'input');
                        } else {
                            console.log(`--- Ender ${targetId} has user config — skipping auto input-connection update.`);
                        }
                    }
                    if (sourceAgentName.toLowerCase() === 'ender') {
                        if (!ACP.nodeConfigs.has(sourceId)) {
                            updateEnderConnection(sourceId, targetNode, 'add', 'output');
                        } else {
                            console.log(`--- Ender ${sourceId} has user config — skipping auto output-connection update.`);
                        }
                    }

                    if (targetAgentName.toLowerCase() !== 'ender') {
                        const downstreamEnders = findDownstreamEnders(targetNode);
                        for (const enderNode of downstreamEnders) {
                            if (!ACP.nodeConfigs.has(enderNode.id)) {
                                console.log(`--- Found downstream Ender: ${enderNode.id}, adding ${sourceId}`);
                                updateEnderConnection(enderNode.id, ACP.sourceNode, 'add');
                            } else {
                                console.log(`--- Downstream Ender ${enderNode.id} has user config — skipping auto-add.`);
                            }
                        }
                    }

                    if (sourceAgentName.toLowerCase() === 'starter') updateStarterConnection(sourceId, targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'croner') updateCronerConnection(targetId, 'source', sourceId, 'add');
                    if (sourceAgentName.toLowerCase() === 'croner') updateCronerConnection(sourceId, 'target', targetId, 'add');

                    if (targetAgentName.toLowerCase() === 'or') {
                        const slot = newConn.inputSlot === 1 ? 'source_1' : (newConn.inputSlot === 2 ? 'source_2' : null);
                        if (slot) updateOrAgentConnection(targetId, slot, sourceId, 'add');
                    }
                    if (sourceAgentName.toLowerCase() === 'or') updateOrAgentConnection(sourceId, 'target', targetId, 'add');

                    if (targetAgentName.toLowerCase() === 'and') {
                        const slot = newConn.inputSlot === 1 ? 'source_1' : (newConn.inputSlot === 2 ? 'source_2' : null);
                        if (slot) updateAndAgentConnection(targetId, slot, sourceId, 'add');
                    }
                    if (sourceAgentName.toLowerCase() === 'and') updateAndAgentConnection(sourceId, 'target', targetId, 'add');

                    if (targetAgentName.toLowerCase() === 'mover') updateMoverConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'mover') updateMoverConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'sleeper') updateSleeperConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'sleeper') updateSleeperConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'shoter') updateShoterConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'camcorder') updateCamcorderConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'globber') updateGlobberConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'grepper') updateGrepperConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'editor') updateEditorConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'recorder') updateRecorderConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'whisperer') updateWhispererConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'audioplayer') updateAudioPlayerConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'videoplayer') updateVideoPlayerConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'talker') updateTalkerConnection(sourceId, targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'deleter') updateDeleterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'deleter') updateDeleterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'executer') updateExecuterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'executer') updateExecuterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'notifier') updateNotifierConnection(targetId, 'source', sourceId, 'add');
                    if (sourceAgentName.toLowerCase() === 'notifier') updateNotifierConnection(sourceId, 'target', targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'stopper') updateStopperConnection(targetId, 'source', sourceId, 'add');
                    if (sourceAgentName.toLowerCase() === 'stopper') updateStopperConnection(sourceId, 'output', targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'telegrammer') updateTelegrammerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'telegrammer') updateTelegrammerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'whatsapper') updateWhatsapperConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'whatsapper') updateWhatsapperConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'teletlamatini') updateTeletlamatiniConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'teletlamatini') updateTeletlamatiniConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'acpxer') updateAcpxerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'acpxer') updateAcpxerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'kuberneter') updateKuberneterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'kuberneter') updateKuberneterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'apirer') updateApirerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'apirer') updateApirerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'unrealer') updateUnrealerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'unrealer') updateUnrealerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'blenderer') updateBlendererConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'blenderer') updateBlendererConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'playwrighter') updatePlaywrighterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'playwrighter') updatePlaywrighterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'reviewer') updateReviewerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'reviewer') updateReviewerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'analyzer') updateAnalyzerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'analyzer') updateAnalyzerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'jenkinser') updateJenkinserConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'jenkinser') updateJenkinserConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'pythonxer') updatePythonxerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'pythonxer') updatePythonxerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'asker') updateAskerConnection(targetId, 'source', sourceId, 'add');
                    if (sourceAgentName.toLowerCase() === 'asker' && newConn.outputSlot === 1) updateAskerConnection(sourceId, 'target_a', targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'asker' && newConn.outputSlot === 2) updateAskerConnection(sourceId, 'target_b', targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'forker') updateForkerConnection(targetId, 'source', sourceId, 'add');
                    if (sourceAgentName.toLowerCase() === 'forker' && newConn.outputSlot === 1) updateForkerConnection(sourceId, 'target_a', targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'forker' && newConn.outputSlot === 2) updateForkerConnection(sourceId, 'target_b', targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'counter') updateCounterConnection(targetId, 'source', sourceId, 'add');
                    if (sourceAgentName.toLowerCase() === 'counter' && newConn.outputSlot === 1) updateCounterConnection(sourceId, 'target_l', targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'counter' && newConn.outputSlot === 2) updateCounterConnection(sourceId, 'target_g', targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'ssher') updateSsherConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'ssher') updateSsherConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'scper') updateScperConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'scper') updateScperConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'sqler') updateSqlerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'sqler') updateSqlerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'prompter') updatePrompterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'prompter') updatePrompterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'gitter') updateGitterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'gitter') updateGitterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'dockerer') updateDockererConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'dockerer') updateDockererConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'mcp doctor') updateMcpDoctorConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'mcp doctor') updateMcpDoctorConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'instant messaging doctor') updateInstantMessagingDoctorConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'instant messaging doctor') updateInstantMessagingDoctorConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'pser') updatePserConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'pser') updatePserConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'crawler') updateCrawlerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'crawler') updateCrawlerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'summarizer') updateSummarizerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'summarizer') updateSummarizerConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'mouser') updateMouserConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'windower') updateWindowerConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'discoverer') updateDiscovererConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'nmapper') updateNmapperConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'pptxer') updatePptxerConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'pdfer') updatePdferConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'terminater') updateTerminaterConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'torrenter') updateTorrenterConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'latexer') updateLatexerConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'kalier') updateKalierConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'stm32er') updateStm32erConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'esp32er') updateEsp32erConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'esphomer') updateEsphomerConnection(sourceId, targetId, 'add');
                    if (sourceAgentName.toLowerCase() === 'arduiner') updateArduinerConnection(sourceId, targetId, 'add');
                    if (targetAgentName.toLowerCase() === 'file-interpreter') updateFileInterpreterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'file-interpreter') updateFileInterpreterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'image-interpreter') updateImageInterpreterConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'image-interpreter') updateImageInterpreterConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'video-analyzer') updateVideoAnalyzerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'video-analyzer') updateVideoAnalyzerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'kyberkeygen') updateKyberKeyGenConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'kyberencryptor') updateKyberEncryptorConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'kyberdecryptor') updateKyberDecryptorConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'kybersigner') updateKyberSignerConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'kyberverifsign') updateKyberVerifSignConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'kybercertissuer') updateKyberCertIssuerConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'netspeed-calculator') updateNetSpeedCalculatorConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'tlamatini-controller') updateTlamatiniControllerConnection(targetId, sourceId, 'add', 'source');
                    if (targetAgentName.toLowerCase() === 'tlachihuani-controller') updateTlachihuaniControllerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'kyberkeygen') updateKyberKeyGenConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'kyberencryptor') updateKyberEncryptorConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'kyberdecryptor') updateKyberDecryptorConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'kybersigner') updateKyberSignerConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'kyberverifsign') updateKyberVerifSignConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'kybercertissuer') updateKyberCertIssuerConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'netspeed-calculator') updateNetSpeedCalculatorConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'tlamatini-controller') updateTlamatiniControllerConnection(sourceId, targetId, 'add', 'target');
                    if (sourceAgentName.toLowerCase() === 'tlachihuani-controller') updateTlachihuaniControllerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'file-creator') updateFileCreatorConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'file-creator') updateFileCreatorConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'file-extractor') updateFileExtractorConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'file-extractor') updateFileExtractorConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'legacybufferkeys') updateLegacyBufferKeysConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'legacybufferkeys') updateLegacyBufferKeysConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'kyber-cipher') updateKyberCipherConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'kyber-cipher') updateKyberCipherConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'kyber-decipher') updateKyberDecipherConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'kyber-decipher') updateKyberDecipherConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'parametrizer') updateParametrizerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'parametrizer') updateParametrizerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'flowbacker') updateFlowBackerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'flowbacker') updateFlowBackerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'barrier') updateBarrierConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'barrier') updateBarrierConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'j-decompiler') updateJDecompilerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'j-decompiler') updateJDecompilerConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'de-compresser') updateDeCompresserConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'de-compresser') updateDeCompresserConnection(sourceId, targetId, 'add', 'target');
                    if (targetAgentName.toLowerCase() === 'googler') updateGooglerConnection(targetId, sourceId, 'add', 'source');
                    if (sourceAgentName.toLowerCase() === 'googler') updateGooglerConnection(sourceId, targetId, 'add', 'target');

                    // Record undo action for connection creation
                    const connState = captureConnectionState(newConn);
                    undoManager.record({
                        type: 'ADD_CONNECTION',
                        data: connState,
                        undo: async function () { await removeConnectionWithoutUndo(this.data.sourceId, this.data.targetId); },
                        redo: async function () { await recreateConnection(this.data); }
                    });
                }
            }

            return created;
    }
}

// ========================================
// PUBLIC API
// ========================================

/**
 * Get all connections as simple {source, target} text pairs.
 */
window.getAgentConnections = function () {
    return ACP.connections.map(c => ({ source: c.source.innerText, target: c.target.innerText }));
};

/**
 * Clear all canvas items, connections, selections, and reset counters.
 */
window.clearAllCanvasItems = function () {
    ACP.cancelConnection?.();
    const canvasItems = submonitor.querySelectorAll('.canvas-item');
    canvasItems.forEach(item => item.remove());

    ACP.connections.forEach(conn => { if (conn.path) conn.path.remove(); });
    ACP.connections.length = 0;

    ACP.selectedItems.clear();
    ACP.itemCounters.clear();
    ACP.nodeConfigs.clear();
    undoManager.clear();
    updateCanvasContentSize();

    updateSaveButtonState();
    markClean();
    console.log('--- All canvas items, connections and counters cleared');
};
