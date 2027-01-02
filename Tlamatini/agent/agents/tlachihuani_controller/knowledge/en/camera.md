# HandGI's camera

Open it: **XT → Show panel → Services… → Runtime → HandGI → Camera…**.

## Start and stop

- **Start** turns HandGI and the camera on.
- **Pause hand control** stops actions while the camera keeps running. **Ctrl+Alt+H** toggles hand control on and off.
- **Turn the camera off** stops capture and leaves HandGI open. Choose **Turn the camera on** to resume.
- **Stop** closes HandGI and the camera.

## Choices

- **Show the picture like a mirror**: easier to follow. Left and right hands keep their names.
- **Show the volume on the screen when a sign changes it**.
- **Show the gesture and FPS banner**: a small box at the bottom left says what each hand is doing. Green: recognized. Red: the action could not be done. Amber: paused or being corrected. Blue: only practice.
- **Turn hand control on as soon as HandGI starts**.

For a new user in 1.15.1, hand control starts paused and the banner starts hidden.

## If it does not work

- **No camera found**: connect it and press **Look for cameras again**.
- **The camera is in use**: close the program using it (a video call, the Camera app) and try again.
- **Windows blocks it**: Windows Settings → Privacy & security → Camera, and allow desktop apps.
- **It does not recognize your hand**: more light, one hand at a time, the wrist inside the picture, and look at **Try it…**.
- **Slow recognition** can improve if you close busy programs. Automatic selection prefers compatible NVIDIA hardware, checks other graphics chips against the processor when needed and can run on the processor alone.

HandGI filters widespread bright or dark specks during recognition. The preview stays unchanged. If the picture is dark, add light in front of your hand.

HandGI never saves or sends pictures of you.
