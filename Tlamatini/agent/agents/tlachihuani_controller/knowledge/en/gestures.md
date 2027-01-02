# Your own gesture (Dynamics)

A **gesture** has 1 to 100 stages. It can close, minimize, maximize, restore, move or resize the active window, open Start, press **Page Up** or **Page Down**, or send **Alt+Tab** or **Ctrl+Tab**.
Open it: **XT → Show panel → Services… → Runtime → HandGI → Signs…**; **Dynamics** is the second half of the page.

## Gestures included in 1.15.1

Seven gestures start enabled for a new user. Hand control starts paused. In a one-hand sequence the other hand is **Indifferent**.

- **Minimize Window** uses the right hand. Present → Open hand → Closed fist.
- **Maximize-Window** uses the right hand. Present → Closed fist → Open hand.
- **Open Start** uses the left hand. Present → Closed fist → Open hand.
- **Move Window** uses the right hand. Claw open → Claw closed with **Lock**.
- **Prev Page**: left back of the hand, then open hand.
- **Next Page**: right back of the hand, then open hand.
- **Resize Window** starts with both hands Present. Make **Front Left Hand Frame** and **Back Right Hand Frame** together, both with **Lock**.

An eighth gesture, **Move Window 2**, starts off. It uses the right hand. Open hand → Claw closed with **Lock**.

## Make one

1. **New gesture**. Write a name and choose the action.
2. Choose a sign or condition for both **Left hand** and **Right hand**. Choose **Indifferent** for an unused hand. Press **Add stage**.
3. The first stage is the start. Leave it selected and add the next stage to connect them automatically. Repeat as needed. Check **Finish stage** on the last one. Use **Connect** to link existing stages and **Set as start** to change the start.
4. Choose a time limit from 0.1 to 300 seconds. Try 1.5 seconds to begin.
5. Press **Accept**. The gesture is saved switched **off**.
6. Press **Practice**. If the camera is off, press **Start camera** in that window. Do the gesture. Practice never touches your windows. Press **Done**.
7. Switch the gesture **On** and press **Turn on hand control**.

Good first stage: **Present** for the hand you will use. HandGI waits until it sees that hand.

## Special choices for a hand

- **Lock** (finish stage): while you keep the sign, your hand holds the window and it follows. It is for **Move window** and **Resize window**.
- **Present** means the hand is tracked, with or without a recognized sign.
- **Not present**: the hand is out of view.
- **Indifferent**: that hand does not matter.

Every path from start to finish needs at least one named sign.

## Ask Tlamatini to make it

Try asking Tlamatini to create a gesture that closes a window when your right hand opens and then makes a fist. A new gesture starts off. If you have a gesture file, use **⋯ → Import gesture…**.

## If it does not work

- Nothing happens: is hand control on? Is the gesture **On**?
- If multiple gestures can finish together, HandGI blocks the action. Edit or disable one of them. A right-hand Close gesture can overlap **Minimize Window**.
- It never finishes: give it more time, or lower **Sign confidence** a little.
- To repeat it: relax the hand for a quarter of a second, or lower it, and start again.

## Alt+Tab holding a key

Choose **Alt+Tab** or **Ctrl+Tab**. In the finish stage tick the matching **Alt** or **Ctrl** on one hand. Keep that hand in its sign or **Present** condition while repeating the other hand’s sign to advance. Release the holding condition to choose. A **Present** hold ends when you remove that hand from view.

HandGI can also learn a **new sign of your own**: the guide **teach** explains it.
