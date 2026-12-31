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
/* exported agentStatusPollerInterval, AGENT_STATUS_POLL_INTERVAL, undoManager */


// Agentic Control Panel - Undo/Redo Manager
// LOAD ORDER: #3 - Depends on: nothing (standalone class)

// ========================================
// UNDO/REDO MANAGER
// ========================================
/**
 * UndoManager - Manages undo/redo history for canvas operations.
 * Implements a command pattern with LIFO stacks for undo and redo.
 */
class UndoManager {
    constructor(maxActions = 1024) {
        this.undoStack = [];  // Actions that can be undone
        this.redoStack = [];  // Actions that can be redone
        this.maxActions = maxActions;
        this.isProcessing = false;  // Prevent recursive undo/redo recording
    }

    /**
     * Record an action that can be undone.
     * @param {Object} action - { type, data, undo(), redo() }
     */
    record(action) {
        if (this.isProcessing) return;  // Don't record during undo/redo operations

        this.undoStack.push(action);
        this.redoStack = [];  // Clear redo stack on new action

        // Enforce max limit
        while (this.undoStack.length > this.maxActions) {
            this.undoStack.shift();  // Remove oldest action
        }

        window.ACP?.refreshEditor?.();
        console.log(`[UndoManager] Recorded action: ${action.type}, stack size: ${this.undoStack.length}`);
    }

    /**
     * Undo the last action.
     * @returns {boolean} True if an action was undone
     */
    async undo() {
        if (this.isProcessing || this.undoStack.length === 0) {
            console.log('[UndoManager] Nothing to undo');
            return false;
        }

        this.isProcessing = true;
        window.ACP?.refreshEditor?.();
        const action = this.undoStack.pop();
        try {
            console.log(`[UndoManager] Undoing action: ${action.type}`);
            await action.undo();
            this.redoStack.push(action);
            return true;
        } catch (error) {
            console.error('[UndoManager] Undo failed:', error);
            this.undoStack.push(action);  // Keep it, so Undo can be pressed again
            acpAlert('The change could not be undone. Try again.');
            return false;
        } finally {
            this.isProcessing = false;
            window.ACP?.refreshEditor?.();
        }
    }

    /**
     * Redo the last undone action.
     * @returns {boolean} True if an action was redone
     */
    async redo() {
        if (this.isProcessing || this.redoStack.length === 0) {
            console.log('[UndoManager] Nothing to redo');
            return false;
        }

        this.isProcessing = true;
        window.ACP?.refreshEditor?.();
        const action = this.redoStack.pop();
        try {
            console.log(`[UndoManager] Redoing action: ${action.type}`);
            await action.redo();
            this.undoStack.push(action);
            return true;
        } catch (error) {
            console.error('[UndoManager] Redo failed:', error);
            this.redoStack.push(action);  // Keep it, so Redo can be pressed again
            acpAlert('The change could not be redone. Try again.');
            return false;
        } finally {
            this.isProcessing = false;
            window.ACP?.refreshEditor?.();
        }
    }

    canUndo() { return this.undoStack.length > 0; }
    canRedo() { return this.redoStack.length > 0; }
    clear() {
        this.undoStack = [];
        this.redoStack = [];
        window.ACP?.refreshEditor?.();
        console.log('[UndoManager] History cleared');
    }
}

// ========================================
// AGENT STATUS POLLING CONSTANTS
// ========================================
// MUST stay `let` — acp-running-state.js reassigns it (start/stopAgentStatusPolling).
// Per-file ESLint cannot see that cross-file write, so a `const` here lints green and
// then throws "Assignment to constant variable" at runtime, trapping the Start dialog
// with no Continue button. See docs/claude/frontend.md (const-poison contract).
let agentStatusPollerInterval = null;
const AGENT_STATUS_POLL_INTERVAL = 300; // Poll every 300ms for faster updates

// Initialize UndoManager with 1024 action limit
const undoManager = new UndoManager(1024);
