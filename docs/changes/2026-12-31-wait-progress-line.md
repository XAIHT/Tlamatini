<!-- Tlamatini Author Banner — Angela López Mendoza · @angelahack1 -->

# She shows what she is waiting for · 31 December 2026

This change is on `main`, after the 2.5.1 release. The next build includes it.

## A line while an agent works

An agent can need many minutes. Until now the chat stayed silent while Tlamatini waited, so a long wait looked like a hang. Now a line appears at the bottom of the chat about every 30 seconds:

- `Executer is still working, 1 minute so far.`
- `Image-Interpreter is still working: image 1 of 2, 2 minutes so far.`, when the agent's log says how far it is.
- `Executer has been quiet for 1 minute. I'm still waiting for it.`, when the agent has shown no sign of life for at least a minute.

The line is not a message. It is never saved in the chat history, the model does not read it, and it disappears when the wait ends. Cancel and new messages work as before. The same text is written in `tlamatini.log`, with the prefix `[RUN-WAIT]`.

The limits did not change: three minutes without a sign of life, and thirty minutes in total for one agent in one request.

## The log puts each line in the right message

With several messages in one chat, the `[CONTEXT]` lines in `tlamatini.log` kept the label of the first message, such as `[a1]`. They now carry the label of the message they belong to.

## Checks

- A real chat in each edition, with a local model and a visible Chrome window: the first line came after 30 seconds and the next ones every 30 to 37 seconds. The chat and the log showed the same lines, and the line was gone after the answer.
- 111 unit tests in each edition.
- The `image 1 of 2` line was seen on screen. That run was stopped before its second image.
