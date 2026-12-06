# PiDog Cup Game

A SunFounder PiDog V2 plays the classic shell game with a player using voice and vision. You say `"Cup game"` to start, show it an orange peel ("ball"), cover it with one of two blue plastic cups, and shuffle the cups across the floor. When you ask `"Where is the ball?"`, the dog walks over to its chosen cup, stops safely in front, and celebrates with a tail wag—or shakes its head—when you lift the cup.

Final project for ITAI 2374 (Robot Operating Systems & Platform), Houston City College.

**Team:** Group 5
* Sergio Sanchez
* Richard Fox
* Brandon Matias

**Report:** `PiDog_Cup_Game_Technical_Report.docx` · **Demo video:** [Watch live demo](https://drive.google.com/file/d/1P1zNa0neOT8rnreVYOp-BQlI2zKt8gq3/view?usp=drive_link)

## Why plain Python and not ROS 2

We kept the project as one self-contained Python program (`pidog_cup_game.py`) built on the libraries already installed on our shared SunFounder PiDog (`pidog`, `vilib`, OpenCV, `SpeechRecognition`, and `espeak-ng`). That way we didn't have to modify the shared Raspberry Pi SD card or risk breaking other group projects, while still separating sensing, decision-making, and movement cleanly.

## Files

| File | What it does |
| :--- | :--- |
| `pidog_cup_game.py` | The complete cup game program (vision tracking, voice commands, walking, and reactions). All color and distance settings are at the top. |
| `PiDog_Cup_Game_Technical_Report.pdf` | Detailed technical report covering the hardware, sensors, camera pipeline, and demo observations. |
| `PiDog_Cup_Game_Summary.pdf` | The project highlight presentation for the PiDog Cup Game Program. |
| `README.md` | Project overview, setup instructions, and how to run the game. |

## How it works

The program runs two threads at the same time—one continuously watching the floor through the camera, and one listening for your voice—so the robot never loses track of the cups while waiting for a command.

1. **Start by voice:** Say `"Cup game"`, `"Play the cup"`, or `"Let's play"`. PiDog stands up, tilts its head slightly down, and says *"Ready! Show me the ball and the two blue cups."*
2. **Spot the ball:** Place the orange peel on the floor mat. Once the camera sees it steadily for 5 frames, PiDog says *"I have seen the ball."*
3. **Lock the cup:** Cover the orange peel with one of the blue cups. Once the peel stays hidden for 6 frames, PiDog locks onto the closest blue cup and says *"Cup targeted."*
4. **Track the shuffle:** Slowly slide the two cups around. As long as the cup moves smoothly (within 220 pixels per frame), PiDog keeps following the right one.
5. **Walk & stop safely:** Say `"Where is the ball?"` or `"Find the ball"`. PiDog says *"I think it is here."*, steers left or right to keep the cup centered in view, and walks forward up to 14 steps—stopping automatically when its ultrasonic sensor reads **38 cm (~15 inches)** or closer.
6. **Check the reveal:** PiDog tilts its head down and watches for up to 12 seconds as you lift the cup. If it sees the orange peel, it says *"Yay! I found it!"* and wags its tail; if the cup is lifted and the peel isn't there, it says *"Aww, I missed."* and shakes its head.

**Ignoring background clutter.** To keep classroom chairs, shoes, and wall posters from confusing the color detector, the program ignores the top 35% of the camera view and only looks at the floor area.

**Voice overrides & safety.** You can also say `"Stop"` or `"Sit down"` at any time to pause and sit the dog down, or manually cue `"Good job"` / `"You missed"` if needed. When exiting with `Ctrl+C`, the program sits the dog down and cleanly releases the Raspberry Pi GPIO pins.

## Setup

1. Make sure the standard SunFounder PiDog libraries (`pidog`, `robot_hat`, `vilib`) are installed and working.
2. Install or verify the speech and audio packages on the Pi:
   ```bash
   pip3 install SpeechRecognition opencv-python numpy
   sudo apt-get install -y espeak-ng pulseaudio-utils
   ```
3. Make sure your microphone and Bluetooth speaker are connected and Wi-Fi is active (for Google speech recognition).
4. Copy `pidog_cup_game.py` onto the PiDog (for example, `~/pidog_cup_game/`).

## Running it

```bash
cd ~/pidog_cup_game
sudo python3 pidog_cup_game.py
```

Live camera stream while the game runs: `http://<pidog-ip>:9000/mjpg`

## Demo observations & known limitations

- **Working end-to-end:** In our recorded demo, PiDog reliably detects the orange peel, locks onto the covered cup, tracks a two-cup shuffle, steers to the right cup, and celebrates when revealed.
- **Shuffle speed:** Shuffling too fast can move a cup farther than the 220-pixel tracking limit between frames, so steady shuffles work best.
- **Close-range framing:** Stopping at 38 cm protects the cup from being knocked over, though occasionally the revealed peel sits near the edge of the downward camera view and needs a small nudge into frame.
- **Lighting & Wi-Fi:** Color ranges are tuned for indoor classroom lighting, and voice recognition relies on an active internet connection.

## AI assistance

Parts of the code comments, documentation, and technical report were organized with help from an AI assistant. Group 5 designed the game flow, tuned all color, distance, and motion settings on the physical PiDog V2, and ran all live tests.
