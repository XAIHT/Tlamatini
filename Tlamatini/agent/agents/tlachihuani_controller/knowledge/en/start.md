# What Tlachihuani is and where each thing is

Tlachihuani is the companion program of Tlamatini on this computer. It has five parts:

- **Remote-Controller**: use this Tlamatini from your phone (Tlamatini-RC). Guide: phone.
- **HandGI**: control Windows with your hands in front of the camera. Guides: signs, gestures, windows, teach, camera.
- **Flow Pills**: run Tlamatini's flows in their own window. Guide: flows.
- **Torrenter** (the Jobs service): downloads. Guide: downloads.
- **The Tlachihuani service** reports its status, health and recent events. XT starts and stops the parts. See the **services** guide.

## XT, the icon near the clock

**XT** is Tlachihuani's icon at the bottom right of the screen, beside the clock. If you don't see it, press the small arrow **^**. If it is not there, open **Tlachihuani XT** from the Start menu or the desktop.

Right-click the icon:

- **Show panel**: the main window. Its **Services…** button opens everything else.
- **Remote-Controller…**: devices and permissions.
- **Flow Pills…**: the flows window.
- **Start Services** / **Stop Services**: start or end all five parts.
- **Exit Tray…**: **Hide XT and keep running** keeps the phone and your flows working. **End everything and exit** ends it all.

## Where to go

- Connect the phone: **Show panel → Services… → xaiht.org**
- Hand signs: **Show panel → Services… → Runtime → HandGI → Signs…**
- Flows: **Flow Pills…**
- Something failed: **Show panel → Services… → See log**

## Install or update

1. Download the ZIP and its `.zip.sha256` file from [Releases](https://github.com/XAIHT/Tlachihuani/releases). Verify the ZIP's SHA-256 against that file and choose **Extract All**.
2. If updating, save your work and choose **Exit Tray… → End everything and exit**. Remove the old wizard installation with its own **Uninstaller.exe** or Windows Installed apps. Keep your data.
3. Sign in as the same Windows operator and run the new **Installer.exe**. Review the version, operator and destination, then choose **Install**.

The services start on request. The XT version appears beside **Service overview**.

## What Tlamatini can do for you here

Ask her in the chat, for example: "is my phone connected?", "start HandGI", "make a gesture that closes the window", "make a pill that writes a summary and open it in Flow Pills".

Enter computer keys in XT and keep passwords out of chat. You grant access yourself. Gestures created through Tlachihuani-Controller start switched off.
