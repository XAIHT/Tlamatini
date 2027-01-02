# Download with Torrenter

Torrenter downloads files in the background, even with its window closed.

## Start

1. In XT, choose **Show panel → Services… → Runtime → Torrent engine → Start** to start just the download service and engine. **Start Services** also starts the other components and can turn on HandGI's camera.
2. Open Tlamatini, then choose **Panels → Torrenter Workspace**. From XT, **Runtime → REST workspace → Open** asks you to sign in. **Access → Open downloads** uses your existing session when available.

## Download something

1. Press **Add torrent** and choose the .torrent file or paste the magnet link.
2. Press **Inspect metadata** and choose the files. A selected file takes priority over a pasted magnet. Clear the file selection before inspecting a magnet.
3. Press **Download selected files**.

Look under **Downloads → Torrenter → account folder → job ID**. Open **Verified output** for the actual path and file checksums. If Windows Downloads is unavailable, a configured Tlamatini **content_generated** folder can receive the files instead. Check **General** for delivery errors.

## While it downloads

- **Pause** and **Resume**: for a while.
- **Stop** and **Start**: keeps what is already downloaded.
- **Cancel** ends an unfinished transfer and keeps the files. To download it again, submit a new job.
- **Remove record**: takes it off the list and keeps the files.

## Permanently erase files

1. Keep the job record. Select just that job, stop the transfer and wait for delivery to finish. Choose **Erase files…** and leave the workspace open.
2. Within two minutes, open **XT → Show panel → Services… → Access → File erasure → Review erasure**. The list covers the selected working files and delivered copies Torrenter can prove it created. Check the actual destination, which may be `content_generated`. Older copies without that record and files Torrenter found already in place are kept.
3. Check the job ID, each full path and the size in bytes. Choose **Authorize erasure** only if you want to delete every listed copy. Check the result in the workspace.

Torrenter checks all listed files before deleting any. It stops if it detects a change to a file or the destination. If deletion stops partway through, some files may already be gone. Refresh the workspace and review a new preview before trying again.

## Hide XT and keep downloading

Right-click the XT icon → **Exit Tray…** → **Hide XT and keep running**. **End everything and exit** and **Stop Services** interrupt transfers. After the engine restarts, unfinished jobs that were running resume automatically if **Resume on host startup** was selected. Otherwise, use **Resume**.

## If it does not advance

- "Seeds" are computers that have the file. With 0 connected, wait or look for another torrent.
- Check that Torrenter is running: ask Tlamatini "status services".

Download only what you have the right to download.

In Tlamatini, downloads are done by the **Torrenter** agent. Tlachihuani-Controller can help you check services, restart Jobs or open the file erasure review. You authorize erasure in XT.
