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

// Agentic Control Panel - Layout, Divider, Agent List, Canvas Initialization
// LOAD ORDER: #10 - Depends on: ALL previous acp-*.js files

// ========================================
// TITLE ROTATION
// ========================================

function rotateTitle() {
    const baseTitle = " Tlamatini (Agentic Control Panel)";
    let charIndex = 0;

    const rotate = () => {
        document.title = (hasUnsavedChanges ? '• ' : '') + titleBusyPrefix + (baseTitle.slice(charIndex) + baseTitle.slice(0, charIndex));
        charIndex = (charIndex + 1) % baseTitle.length;
    };
    rotate();
    setInterval(rotate, 100);
}

// ========================================
// DIVIDER / PANEL RESIZE LOGIC
// ========================================

(function initLayout() {
    rotateTitle();

    if (!container || !canvas || !chat || !divider) return;

    let seamPct;

    const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
    const getContainerRect = () => container.getBoundingClientRect();

    const isCanvasOnLeft = () => {
        const cr = canvas.getBoundingClientRect();
        const hr = chat.getBoundingClientRect();
        return (cr.left + cr.width / 2) < (hr.left + hr.width / 2);
    };

    const pctFromXToSeam = (clientX) => {
        const r = getContainerRect();
        const x = clamp(clientX, r.left, r.right);
        return ((x - r.left) / r.width) * 100;
    };

    // The divider position is kept per account (ui_prefs.js keeps this key on the server).
    let acpDefaultSeam = 66.6667, acpSeamTimer = null;
    function acpLayoutKey() {
        return 'tlamatini.acp.layout.v1.' + ((window.TlmUiPrefs && window.TlmUiPrefs.user) || document.body.dataset.tlmUser || 'anon');
    }
    function readAcpLayout() {
        try {
            const value = JSON.parse(localStorage.getItem(acpLayoutKey()) || 'null');
            return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
        } catch (_error) {
            return {};
        }
    }
    function writeAcpLayout(patch) {
        const next = Object.assign(readAcpLayout(), patch);
        Object.keys(next).forEach(name => { if (next[name] === null || next[name] === undefined) delete next[name]; });
        try {
            if (Object.keys(next).length) localStorage.setItem(acpLayoutKey(), JSON.stringify(next));
            else localStorage.removeItem(acpLayoutKey());
        } catch (_error) { /* this tab only */ }
    }
    function saveAcpSeam() {
        clearTimeout(acpSeamTimer);
        acpSeamTimer = setTimeout(() => {
            acpSeamTimer = null;
            if (Number.isFinite(seamPct)) writeAcpLayout({ seam: Math.round(seamPct * 100) / 100 });
        }, 250);
    }

    const apply = (pSeam) => {
        const left = isCanvasOnLeft();
        const minSeam = left ? 30 : 15;
        const maxSeam = left ? 85 : 70;
        seamPct = clamp(pSeam, minSeam, maxSeam);
        const canvasWidth = left ? seamPct : (100 - seamPct);
        const chatWidth = 100 - canvasWidth;
        canvas.style.width = canvasWidth + '%';
        chat.style.width = chatWidth + '%';
        divider.style.left = seamPct + '%';
        window.TlmSplitters.describe(divider, seamPct, minSeam, maxSeam,
            `Agents list ${Math.round(chatWidth)}%, canvas ${Math.round(canvasWidth)}%`);
    };

    // Initial layout calculation
    (function init() {
        const r = getContainerRect();
        const cr = canvas.getBoundingClientRect();
        const hr = chat.getBoundingClientRect();
        const left = isCanvasOnLeft();
        const seamX = left ? cr.right : hr.right;
        const pct = clamp(((seamX - r.left) / r.width) * 100, 0, 100);
        acpDefaultSeam = pct || 66.6667;
        const savedSeam = Number(readAcpLayout().seam);
        apply(Number.isFinite(savedSeam) && savedSeam > 0 && savedSeam < 100 ? savedSeam : acpDefaultSeam);
        updateSaveButtonState();
    })();

    window.FlowCanvasInteractions.bindDivider({
        element: divider, value: () => seamPct, atPointer: pctFromXToSeam, apply: value => { apply(value); saveAcpSeam(); },
        min: () => isCanvasOnLeft() ? 30 : 15, max: () => isCanvasOnLeft() ? 85 : 70,
        before: () => { ACP.cancelConnection?.(); ACP.cancelMove?.(); }
    });

    window.addEventListener('resize', () => apply(seamPct));
    // View > Reset layout: the default divider, canvas zoom and dot grid; the flow is kept.
    document.getElementById('acp-reset-layout')?.addEventListener('click', () => {
        clearTimeout(acpSeamTimer);
        acpSeamTimer = null;
        writeAcpLayout({ seam: null });
        apply(acpDefaultSeam);
        try { window.TlamatiniTerminals?.resetLayout?.(); } catch (_error) { /* the terminals keep their layout */ }
        window.dispatchEvent(new CustomEvent('tlm:reset-acp-layout'));
    });

    // ========================================
    // AGENTS LIST & CANVAS INITIALIZATION
    // ========================================

    // Populate the agents list in the sidebar
    populateAgentsList();

    // Initialize all canvas event listeners
    initCanvasEvents();

})();
