# Tlachihuani's services and its log

## Start or stop everything

Right-click the XT icon:

- **Start Services** tries to start all five parts. Starting HandGI can turn on the camera. Flow Pills opens without running a flow.
- **Stop Services** asks all five parts to stop. Active flows end. XT stays open and can still contact xaiht.org, but phone prompts need Remote-Controller running.

To hide XT and leave everything working, choose **Exit Tray…** → **Hide XT and keep running**.

## Only one part

**XT → Show panel → Services… → Runtime**. Each part has its own buttons:

- **Remote-Controller**: Start, Stop, Settings….
- **HandGI**: Start, Stop, Pause (or Turn on).
- **Flow Pills**: Open, Stop.
- **Jobs host**, **Torrent engine** and **REST workspace**: the downloads.

Or ask Tlamatini: "start Remote-Controller", "restart the Jobs service". She checks the real state afterwards.

## After turning on the computer

The services start on request. If XT opens automatically when you sign in, it only checks their status.

## If something fails

1. **XT → Show panel → Services… → See log**. Or ask Tlamatini: "read the Tlachihuani log".
2. Look for the last line with **ERROR** or **WARN**.
3. Restart only that part.
4. If the problem continues, see **Install or update** in the **start** guide before reinstalling.

If you see **Access denied**, check that you are signed in as the Windows operator selected during installation. That account can differ from the administrator who approved setup.

## Colors of the XT icon

- Color means the main service is healthy, the Jobs API and Remote-Controller are ready, and XT is idle.
- Gray can indicate startup, shutdown, partial availability or a failure. Open **Runtime** to check HandGI and Flow Pills separately.
