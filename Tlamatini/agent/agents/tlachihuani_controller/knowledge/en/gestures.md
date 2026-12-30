# Your own gesture (Dynamics)

A **gesture** is two or more signs one after another, for example open hand and then fist. It can close, minimize, maximize, restore, move or resize the window, open Start, press **Page Up** or **Page Down**, or send **Alt+Tab** or **Ctrl+Tab**.
Open it: **XT → Show panel → Services… → Runtime → HandGI → Signs…**; **Dynamics** is the second half of the page.

## Already there

- **Minimize Window**: right open hand, then fist.
- **Maximize-Window**: right fist, then open hand.
- **Open Start**: left fist, then open hand.
- **Move Window**: right claw open, then claw closed.
- **Prev Page**: left back of the hand, then open hand.
- **Next Page**: right back of the hand, then open hand.
- **Resize Window**: both hands make a frame.

## Make one

1. **New gesture**. Write a name and choose the action.
2. For each sign choose it for **Left hand** or **Right hand** and press **Add stage**. For a hand you don't use choose **Indifferent**.
3. Choose the first stage and press **Set as start**. Join the stages in order with **Connect**. In the last one tick **Finish stage**.
4. Set the time limit: 1.5 seconds is comfortable.
5. Press **Accept**. The gesture is saved switched **off**.
6. Press **Practice**. If the camera is off, press **Start camera** in that window. Do the gesture. Practice never touches your windows. Press **Done**.
7. Switch the gesture **On** and press **Turn on hand control**.

Good first stage: **Present** for the hand you will use. HandGI waits until it sees that hand.

## Special choices for a hand

- **Lock** (finish stage): while you keep the sign, your hand holds the window and it follows. It is for **Move window** and **Resize window**.
- **Present**: the hand is in view, with any sign.
- **Not present**: the hand is out of view.
- **Indifferent**: that hand does not matter.

At least one stage needs a real sign.

## Ask Tlamatini to make it

"Make a gesture: right open hand, then right fist, closes the window." She writes the gesture and always leaves it switched off. With an older Tlachihuani she saves a file; add it with **⋯ → Import gesture…**.

## If it does not work

- Nothing happens: is hand control on? Is the gesture **On**?
- "More than one gesture matched": two gestures that are on use the same signs. Switch one off. A Close gesture with open hand and fist is the same as **Minimize Window**.
- It never finishes: give it more time, or lower **Sign confidence** a little.
- To repeat it: relax the hand for a quarter of a second, or lower it, and start again.

## Alt+Tab holding a key

In the finish stage tick **Alt** (or **Ctrl**) on the hand that stays still. Each time the other hand makes its sign, you go one step further. Relax the still hand to choose.

HandGI can also learn a **new sign of your own**: the guide **teach** explains it.
