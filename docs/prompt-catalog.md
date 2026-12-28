<!-- Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1 -->
# Catalog of Prompts

Each card has a short title that names the task. A fresh installation shows **133 cards in 14 sections**, starting with **Getting Started**.

## Try a card

1. Save any draft you want to keep. In chat, open **Catalog of Prompts** and search for a task or agent, such as `Terminater`.
2. Read the mode badges. Select **#127 · Open a terminal with Terminater**. The card replaces your draft and sets the switches on the toolbar. The message stays in the editor until you send it.
3. Read the action and expected result. Check paths, tools and permissions. Change only the inputs you need. A short request can be a single sentence.
4. Choose **Send** when ready. For a guided task, keep **Step-by-Step** enabled and wait for each checkpoint. For example, [account creation](user-creation-wizard.md) asks you to enter the password in the Django console. Keep passwords and private keys out of chat.

## Which fields should I edit?

| Mark | Who fills it | What to do |
| --- | --- | --- |
| `[[ … ]]` | You | Supply required values. Leave an optional field unchanged to use the default printed on the card. |
| `{{ … }}` | Tlamatini | Leave it in place for the run. |
| `< … >` in a report layout | The answer | Leave this space for the result. |

For instance, if a card asks for `[[ folder ]]` and you want a report on your invoices, replace that whole field with the path to your invoice folder. Check the scope of the action before sending. For [post-quantum files](post-quantum-agents.md), use the public key path or `private_key_ref` requested by the card. Keep the private key itself out of chat.

## Maintaining the catalog

- A fresh database contains 135 seeded rows, including 133 visible cards. IDs 121 and 122 remain hidden. IDs 90–93 are retired. Card 130 keeps its original internal name, `INTERACTOR — Build a Dockerfile together`. Always append at `max(idPrompt) + 1`. Use `sort_rank` for placement, with 10 for the guided opener and 0 last.
- Keep direct requests short. For a longer task, give it a clear title, put inputs first, say what happens if a field is blank, then specify the action and expected answer. Keep exact tool names, execution limits, confirmations and stop conditions.
- [Migration 0229](../Tlamatini/agent/migrations/0229_compact_prompt_catalog.py) updates matching shipped text. It preserves local edits, identities, categories, ordering and visibility. The [catalog test](../Tlamatini/agent/test_compact_prompt_catalog.py) checks the shipped examples separately from live tool execution.
- Run `python/python.exe -u scripts/prompt_catalog_visible.py` from the repository root in a foreground console. The [Python launcher](../scripts/prompt_catalog_visible.py) uses an isolated Django database and opens visible Chrome with Playwright by default. The optional `--browser` alias runs the same test.
- The [Chrome test](../Tlamatini/tests_e2e/test_prompts_catalog_visual.py) checks sections, search, badges, drafts and toolbar switches. It leaves each prompt unsent. Verify the actual tool behavior separately.

Keep Chrome in the foreground. Check the local sign-in page in `browser-waiting.png` and create `browser.confirmed` in the evidence directory shown in the console. The temporary account uses no personal password. Open `comparison.html` to compare the old and new text. See `results.tsv` for individual cards and `summary.json` for the run summary.

## Checking how chat processes each card

[Migration 0230](../Tlamatini/agent/migrations/0230_catalog_guard_corrections.py) corrects 25 stock cards whose wording still matches the shipped text. Edited cards keep their local wording.

Run `python/python.exe -u scripts/prompt_catalog_routes.py` from a foreground console. The [launcher](../scripts/prompt_catalog_routes.py) creates an isolated database and writes one record per card to `Temp/prompt-catalog-routes/<run>/routes.json`. It exercises the page’s mode classifier, chat consumer, Python guards, planner and tool selection. It uses a scripted model response and isolates external services.

- **#1** stops at the username prompt. It creates no account.
- **#8** returns the active allowed folders even while the model loads. It never scans the disk.
- **#2** lists files in the loaded context. Searches **#9 and #10** use the allowed locations. Documentation request **#18** must never turn into a file list.

Verify agent outputs separately. A successful route cannot establish that a provider, account or device is available.
