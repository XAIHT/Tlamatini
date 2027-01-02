# Move and resize windows with your hands

## Move a window with the claw

The supplied settings enable **Move Window**. Check **Gestures → Dynamics** if you have changed them.

1. Click the window you want to move.
2. Raise your right hand: thumb and index finger apart, the other three fingers up. That is **Claw open**.
3. Bring your thumb and index fingertips together promptly, keeping the other three fingers up. The supplied sequence allows 0.3 seconds for the transition to **Claw closed**.
4. Move your hand. The window follows it.
5. Separate the fingers to let go.

Hand control must be on (**Turn on hand control**, or **Ctrl+Alt+H**).

## Resize a window with both hands

It is already there as **Resize Window**.

1. Click the window.
2. Show both hands, then point your index fingers toward each other and fold the last three fingers. For the supplied gesture, face your left palm toward the camera with the thumb down and the back of your right hand toward the camera with the thumb up.
3. The window takes the size between your hands. Move them apart or together.
4. Relax the hands to let go.

For a custom gesture, choose opposite corners, either **Front Left Hand Frame** with **Back Right Hand Frame**, or **Back Left Hand Frame** with **Front Right Hand Frame**.

## Make your own

In **Gestures → Dynamics → New gesture** choose **Move window** and, in the finish stage, tick **Lock** on the hand that holds. For **Resize window** use two opposite frames and tick **Lock** on both.

**Lock** means: while you keep that sign, your hand holds the window and the window follows it. When you relax the hand, it lets go.

## Make it feel better

**Dynamics → Edit**, choose the finish stage and press **Left settings…** or **Right settings…**. Change one thing at a time:

- The window shakes when your hand is still: raise **Noise multiplier**.
- It is slow to follow: raise **Speed response**, and set **Inertia** to 0.
- If a brief tracking loss ends the hold, raise **Lost in view** for Move or **Resize tracking gap** for Resize.
- Your hand cannot reach the edge of the screen: raise the horizontal or vertical travel.

Press **Accept** in both windows. **Reset all** restores all groups for the selected hand and stage.

## Real millimetres

In the **Metric** group write the width and height of your screen in millimetres. After that you can set steps and speed limits in millimetres. Leave them at 0 if you don't need them.

## Other gestures for windows

**Close window** sends Alt+F4 to the window in front. If the program asks whether to save, answer it. **Minimize**, **Maximize** and **Restore** work on the window in front too.
