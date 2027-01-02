# Connect your phone (Tlamatini-RC), one step at a time

You do this once. You need this computer, your phone and your Google account.
The easiest way: open **xaiht.org/guide** (or press **Guide me** on xaiht.org). It shows one picture at a time and goes on by itself.

## The steps

1. **On the computer, open Tlamatini**, sign in to the account you want to use and leave it open.
2. **Open XT** (Tlachihuani, the icon near the clock). Press **Show panel → Services… → Runtime → Remote-Controller → Start**.
3. **Give your Tlamatini account remote access.** In Tlamatini open **Panels → Tlachihuani · Remote-Controller**, write your Tlamatini password and press **Enable this account**.
4. **Make the key.** Sign in to xaiht.org with Google. The website administrator must approve your Google account first. Open **Tlamatini-RC**. Under **Add a computer** enter a name and press **Create key**. Copy the key. It is shown only once.
5. **Give the key to XT.** In XT: **Show panel → Services… → xaiht.org → Connect…**. Paste the key and press **Connect**. Wait until it says **Online**.
6. **Choose who can be used from the phone.** In the same place press **Accounts…**, tick your Tlamatini account and press **Save account access**.
7. **On the phone** open xaiht.org, sign in with the same Google account and open **Tlamatini-RC**. Choose your computer and your account, write "hello" and send.

The key connects XT to the website. You choose which local accounts it can reach in step 6. Keep the key private. Never send it in a chat, even to Tlamatini.

## What the messages in XT mean

- **Not connected**: there is no key. Do steps 4 and 5.
- **Connecting…**: wait a moment.
- **Offline · retrying** means XT could not complete its request. XT retries automatically. Check your connection and **See log**.
- **Access not accepted** includes a reason.
  - “waiting for Tlamatini-RC approval” means you should ask the website administrator to approve your Google account. XT keeps your key.
  - “did not accept this computer's key” means the key was removed or is incorrect. Repeat steps 4, 5 and 6.
  - “has been revoked” means access was withdrawn. Check with the administrator, then repeat steps 4, 5 and 6.
  - “Start Remote-Controller in XT” means XT needs to finish removing the old permissions before reconnecting. Repeat step 2.

## When the phone does not work

- Keep the computer awake with Tlamatini, XT and Remote-Controller running.
- The account list on the phone is empty: do steps 3 and 6 again.
- The computer appears **Offline** on the phone: look at step 5.
- To hide XT without cutting the phone use **Exit Tray… → Hide XT and keep running**.

## Several people

Each person creates a key with their own Google account and adds it with **Connect…**. Never share a key. XT keeps up to eight connections and allows up to 16 Tlamatini accounts per connection. A newer key for the same website user replaces their earlier connection once XT identifies both. Repeat step 6 with the new key.

## Stop access

- **Disconnect** (in XT): this computer forgets that key.
- **Remove** (on xaiht.org): the key stops working at once. Use it for a lost computer.
- To remove one account from this connection, untick it in **Accounts…** and press **Save account access**.
- **Erase old accounts…** appears in **Accounts…** when there is a ready account and an offline account without permission for this connection. Check the names before confirming. This permanently erases the listed accounts' remote permissions across connections, prompts, answers and schedules on this PC. Your Tlamatini chats stay intact.
