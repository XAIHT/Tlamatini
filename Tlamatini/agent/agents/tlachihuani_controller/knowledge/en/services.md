# Tlachihuani's services and its log

## Start or stop everything

Right-click the XT icon:

- **Start Services** starts the five parts. HandGI turns the camera on and Flow Pills opens its window.
- **Stop Services** ends the five parts at once, flows and phone included.

To close XT and leave everything working: **Exit Tray…** → **Hide XT and keep running**.

## Only one part

**XT → Show panel → Services… → Runtime**. Each part has its own buttons:

- **Remote-Controller**: Start, Stop, Settings….
- **HandGI**: Start, Stop, Pause (or Turn on).
- **Flow Pills**: Open, Stop.
- **Jobs host**, **Torrent engine** and **REST workspace**: the downloads.

Or ask Tlamatini: "start Remote-Controller", "restart the Jobs service". She checks the real state afterwards.

## After turning on the computer

The services stay stopped until you press **Start Services**. XT can open by itself when you sign in, but it never starts a service.

## If something fails

1. **XT → Show panel → Services… → See log**. Or ask Tlamatini: "read the Tlachihuani log".
2. Look for the last line with **ERROR** or **WARN**.
3. Restart only that part.
4. If it goes on, install the latest version again. Your settings stay.

**Access denied** when you start a service: only the Windows account that installed Tlachihuani can do it.

## Colors of the XT icon

- In color: the main services are ready.
- Gray: they are stopped.
