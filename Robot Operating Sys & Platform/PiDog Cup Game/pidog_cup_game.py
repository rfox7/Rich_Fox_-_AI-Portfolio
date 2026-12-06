#!/usr/bin/env python3
"""
PiDog Cup Game
--------------
Our group's interactive shell game for the SunFounder PiDog.
We use voice commands to start the game, show the robot an orange peel ("ball"),
cover it with one of two blue cups, shuffle the cups, and let our PiDog
track, walk to, and verify the winning cup.
"""

import os
import time
import math
import subprocess
import tempfile
import threading
import cv2
import numpy as np
import speech_recognition as sr
from pidog import Pidog
from vilib import Vilib

# --- Tunable Color & Movement Settings ---
# These HSV color ranges let our robot spot the blue cups and orange peel
# reliably under indoor classroom lighting.
BLUE_LOWER = np.array([90, 55, 40])
BLUE_UPPER = np.array([138, 255, 255])

ORANGE_LOWER = np.array([5, 120, 90])
ORANGE_UPPER = np.array([22, 255, 255])

# Minimum pixel areas so tiny specks of color don't fool the camera
MIN_CUP_AREA = 200
MIN_ORANGE_AREA = 60

# Head angle and walking settings we tuned for our demo space
HEAD_PITCH_VIEW = -12
WALK_SPEED = 100
STOP_DIST_CM = 38.0      # Stop ~38 cm (~15 inches) in front so we don't knock the cup over
MAX_APPROACH_STEPS = 14  # Safety cap on how many steps PiDog takes toward a cup

# Lock to make sure our robot doesn't try to speak two sentences at once
tts_lock = threading.Lock()


def speak_bt(text: str):
    """
    Converts text to speech and plays it over our Bluetooth speaker.
    We write a quick temporary WAV file with espeak-ng and play it via paplay.
    """
    print(f"[PiDog Says]: {text}", flush=True)
    with tts_lock:
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
                wav_path = tf.name
            subprocess.run(
                ["espeak-ng", "-s", "155", "-p", "45", "-w", wav_path, text],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            subprocess.run(
                ["paplay", wav_path],
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception as e:
            print(f"[TTS Warning]: {e}", flush=True)
        finally:
            if "wav_path" in locals() and os.path.exists(wav_path):
                os.remove(wav_path)


class CupGameController:
    """
    Manages our PiDog's hardware, camera tracking, and voice commands
    using a simple 6-step game state machine.
    """

    def __init__(self):
        # Wake up PiDog, stand up, and tilt the head slightly down toward the floor
        self.dog = Pidog()
        time.sleep(0.5)
        self.dog.do_action("stand", speed=85)
        self.dog.wait_all_done()
        self.dog.head_move([[0, 0, HEAD_PITCH_VIEW]], immediately=True, speed=80)
        self.dog.wait_head_done()

        # Start the camera stream so we can read live frames
        Vilib.camera_start(vflip=False, hflip=False)
        Vilib.display(local=False, web=True)
        time.sleep(1.5)

        # Our 6-stage game flow:
        # IDLE -> WAIT_ORANGE -> WAIT_COVER -> TRACKING -> REVEALING -> CHECK_RESULT
        self.state = "IDLE"
        self.last_orange_xy = None
        self.target_cup_xy = None
        self.frame_w = 640
        self.frame_h = 480
        self.running = True
        self.lock = threading.Lock()  # Keeps our vision and voice threads in sync

    def _detect_objects(self, frame):
        """
        Looks at a single camera frame and finds up to two blue cups
        plus the orange peel.
        """
        self.frame_h, self.frame_w = frame.shape[:2]
        # We ignore the top 35% of the image so wall posters, chairs, or shirts
        # don't trigger false blue/orange detections.
        floor_y_min = int(self.frame_h * 0.35)

        blurred = cv2.GaussianBlur(frame, (7, 7), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        kernel = np.ones((5, 5), np.uint8)

        # 1. Find the blue cups in the lower 65% of the frame
        mask_blue = cv2.inRange(hsv, BLUE_LOWER, BLUE_UPPER)
        mask_blue[:floor_y_min, :] = 0
        mask_blue = cv2.morphologyEx(mask_blue, cv2.MORPH_OPEN, kernel)
        mask_blue = cv2.morphologyEx(mask_blue, cv2.MORPH_CLOSE, kernel)
        cnts_blue, _ = cv2.findContours(mask_blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        cups = []
        for c in cnts_blue:
            area = cv2.contourArea(c)
            if area >= MIN_CUP_AREA:
                M = cv2.moments(c)
                if M["m00"] > 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    cups.append({"xy": (cx, cy), "area": area})
        # Keep only the two largest blue shapes (our two cups)
        cups.sort(key=lambda item: item["area"], reverse=True)
        cups = cups[:2]

        # 2. Find the orange peel in the lower 65% of the frame
        mask_orange = cv2.inRange(hsv, ORANGE_LOWER, ORANGE_UPPER)
        mask_orange[:floor_y_min, :] = 0
        mask_orange = cv2.morphologyEx(mask_orange, cv2.MORPH_OPEN, kernel)
        cnts_orange, _ = cv2.findContours(mask_orange, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        orange_xy = None
        if cnts_orange:
            biggest = max(cnts_orange, key=cv2.contourArea)
            if cv2.contourArea(biggest) >= MIN_ORANGE_AREA:
                M = cv2.moments(biggest)
                if M["m00"] > 0:
                    orange_xy = (int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"]))

        return cups, orange_xy

    def vision_loop(self):
        """
        Runs continuously in a background thread so our robot never loses
        sight of the cups while waiting for voice commands.
        """
        orange_seen_frames = 0
        orange_gone_frames = 0

        while self.running:
            frame = getattr(Vilib, "img", None)
            if frame is None:
                time.sleep(0.03)
                continue

            cups, orange_xy = self._detect_objects(frame)

            with self.lock:
                st = self.state

            # Stage 1: Wait until we clearly see the orange peel for 5 frames
            if st == "WAIT_ORANGE":
                if orange_xy is not None:
                    orange_seen_frames += 1
                    self.last_orange_xy = orange_xy
                    if orange_seen_frames >= 5:
                        with self.lock:
                            self.state = "WAIT_COVER"
                        orange_gone_frames = 0
                        threading.Thread(
                            target=speak_bt, args=("I have seen the ball.",), daemon=True
                        ).start()
                else:
                    orange_seen_frames = 0

            # Stage 2: Watch for the peel to disappear under a cup, then lock onto the closest cup
            elif st == "WAIT_COVER":
                if orange_xy is not None:
                    self.last_orange_xy = orange_xy
                    orange_gone_frames = 0
                else:
                    orange_gone_frames += 1
                    if orange_gone_frames >= 6 and len(cups) >= 1 and self.last_orange_xy is not None:
                        ox, oy = self.last_orange_xy
                        best_cup = min(
                            cups,
                            key=lambda c: math.hypot(c["xy"][0] - ox, c["xy"][1] - oy)
                        )
                        with self.lock:
                            self.target_cup_xy = best_cup["xy"]
                            self.state = "TRACKING"
                        print(f"[Locked]: Winning cup at {self.target_cup_xy}", flush=True)
                        threading.Thread(
                            target=speak_bt, args=("Cup targeted.",), daemon=True
                        ).start()

            # Stage 3: Follow the winning cup as we slowly shuffle the cups
            elif st == "TRACKING":
                if cups and self.target_cup_xy is not None:
                    tx, ty = self.target_cup_xy
                    nearest = min(
                        cups,
                        key=lambda c: math.hypot(c["xy"][0] - tx, c["xy"][1] - ty)
                    )
                    # Only update if the cup moved smoothly (< 220 px) so we don't jump to the wrong cup
                    if math.hypot(nearest["xy"][0] - tx, nearest["xy"][1] - ty) < 220:
                        with self.lock:
                            self.target_cup_xy = nearest["xy"]

            time.sleep(0.025)

    def reveal_and_walk(self):
        """
        Walks our PiDog toward the tracked cup using camera steering and
        the ultrasonic sensor, then checks if the orange peel appears when lifted.
        """
        with self.lock:
            self.state = "REVEALING"
            target_xy = self.target_cup_xy

        speak_bt("I think it is here.")

        if target_xy is None:
            speak_bt("I lost sight of the cups. Let's try again.")
            with self.lock:
                self.state = "IDLE"
            return

        # Walk toward the winning cup, stopping at ~38 cm
        for _ in range(MAX_APPROACH_STEPS):
            frame = getattr(Vilib, "img", None)
            if frame is not None:
                cups, _ = self._detect_objects(frame)
                if cups:
                    tx, ty = target_xy
                    nearest = min(cups, key=lambda c: math.hypot(c["xy"][0] - tx, c["xy"][1] - ty))
                    if math.hypot(nearest["xy"][0] - tx, nearest["xy"][1] - ty) < 240:
                        target_xy = nearest["xy"]

            # Use the ultrasonic sensor to stop before bumping the cup
            try:
                dist_cm = self.dog.ultrasonic.read()
                if 0 < dist_cm <= STOP_DIST_CM:
                    print(f"[Arrived]: Ultrasonic {dist_cm:.1f} cm", flush=True)
                    break
            except Exception:
                pass

            # Steer left, right, or straight forward based on where the cup sits in the frame
            offset_x = target_xy[0] - (self.frame_w / 2.0)
            deadzone = self.frame_w * 0.32
            if offset_x < -deadzone:
                self.dog.do_action("turn_left", step_count=1, speed=WALK_SPEED)
                self.dog.wait_all_done()
            elif offset_x > deadzone:
                self.dog.do_action("turn_right", step_count=1, speed=WALK_SPEED)
                self.dog.wait_all_done()
            else:
                self.dog.do_action("forward", step_count=2, speed=WALK_SPEED)
                self.dog.wait_all_done()

        # Stop and look down slightly so we can see the peel once the cup is lifted
        self.dog.body_stop()
        self.dog.head_move([[0, 0, -22]], immediately=True, speed=80)
        self.dog.wait_head_done()

        with self.lock:
            self.state = "CHECK_RESULT"
        print("[Waiting]: Lift the cup to reveal...", flush=True)

        # Watch for up to 12 seconds to see if we guessed right
        start_wait = time.time()
        orange_confirm = 0
        cup_lifted_without_ball = 0
        found = None

        while time.time() - start_wait < 12.0 and self.running:
            with self.lock:
                if self.state != "CHECK_RESULT":
                    return
            frame = getattr(Vilib, "img", None)
            if frame is not None:
                cups, orange_xy = self._detect_objects(frame)
                if orange_xy is not None:
                    orange_confirm += 1
                    if orange_confirm >= 4:
                        found = True
                        break
                else:
                    orange_confirm = 0
                    # If the cup is gone and we still don't see the peel, we missed
                    if len(cups) == 0:
                        cup_lifted_without_ball += 1
                        if cup_lifted_without_ball >= 18:
                            found = False
                            break
            time.sleep(0.05)

        # Celebrate on a win, or shake head on a miss
        if found is True:
            speak_bt("Yay! I found it!")
            self.dog.do_action("wag_tail", speed=100)
            time.sleep(2.0)
            self.dog.body_stop()
        elif found is False:
            speak_bt("Aww, I missed.")
            self.dog.head_move([[-20, 0, -25]], immediately=True, speed=70)
            self.dog.wait_head_done()
            time.sleep(0.4)
            self.dog.head_move([[20, 0, -25]], immediately=True, speed=70)
            self.dog.wait_head_done()
            self.dog.head_move([[0, 0, HEAD_PITCH_VIEW]], immediately=True, speed=70)
            self.dog.wait_head_done()

        with self.lock:
            self.state = "IDLE"

    def voice_loop(self):
        """
        Listens for our spoken commands on the main thread and triggers
        the matching game state or reaction.
        """
        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 650
        recognizer.dynamic_energy_threshold = False

        print("\n=== PiDog Cup Game Ready ===", flush=True)
        print("1. Say: 'Cup game'", flush=True)
        print("2. Show orange peel -> 'I have seen the ball.'", flush=True)
        print("3. Cover with blue cup -> 'Cup targeted.'", flush=True)
        print("4. Shuffle slowly, then say: 'Where is the ball?'", flush=True)
        print("5. Lift the cup -> PiDog says 'Yay! I found it!' or 'Aww, I missed.'\n", flush=True)

        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            while self.running:
                try:
                    audio = recognizer.listen(source, timeout=1.5, phrase_time_limit=6.0)
                    heard = recognizer.recognize_google(audio).lower().strip()
                    print(f"[Heard]: \"{heard}\"", flush=True)

                    # Start a new round
                    if "cup game" in heard or "play the cup" in heard or "let's play" in heard or "lets play" in heard:
                        with self.lock:
                            self.state = "WAIT_ORANGE"
                            self.last_orange_xy = None
                            self.target_cup_xy = None
                        self.dog.do_action("stand", speed=85)
                        self.dog.wait_all_done()
                        self.dog.head_move([[0, 0, HEAD_PITCH_VIEW]], immediately=True, speed=80)
                        self.dog.wait_head_done()
                        speak_bt("Ready! Show me the ball and the two blue cups.")

                    # Tell PiDog to walk to the cup it tracked
                    elif "where is" in heard or "where's" in heard or "find the ball" in heard:
                        with self.lock:
                            can_reveal = self.state in ("TRACKING", "WAIT_COVER")
                        if can_reveal:
                            self.reveal_and_walk()
                        else:
                            speak_bt("Say cup game first.")

                    # Helpful voice overrides in case we want to cue the reaction manually
                    elif "you missed" in heard or "wrong" in heard or "not there" in heard:
                        with self.lock:
                            self.state = "IDLE"
                        speak_bt("Aww, I missed.")

                    elif "you found" in heard or "good job" in heard or "yay" in heard:
                        with self.lock:
                            self.state = "IDLE"
                        speak_bt("Yay! I found it!")
                        self.dog.do_action("wag_tail", speed=100)
                        time.sleep(2.0)
                        self.dog.body_stop()

                    # Pause and sit down
                    elif "stop" in heard or "sit down" in heard:
                        with self.lock:
                            self.state = "IDLE"
                        self.dog.do_action("sit", speed=85)
                        self.dog.wait_all_done()
                        speak_bt("Stopping cup game.")

                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    continue
                except Exception as e:
                    print(f"[Voice Loop Info]: {e}", flush=True)
                    time.sleep(0.3)

    def shutdown(self):
        """
        Cleanly sits PiDog down and releases GPIO pins so the next run
        doesn't hit a 'GPIO busy' error.
        """
        self.running = False
        try:
            self.dog.do_action("sit", speed=80)
            self.dog.wait_all_done()
            self.dog.close()
        except Exception:
            pass
        try:
            import lgpio
            from robot_hat.pin import Pin
            if getattr(Pin, "_chip", None) is not None:
                lgpio.gpiochip_close(Pin._chip)
                Pin._chip = None
        except Exception:
            pass


if __name__ == "__main__":
    game = CupGameController()
    t_vis = threading.Thread(target=game.vision_loop, daemon=True)
    t_vis.start()
    try:
        game.voice_loop()
    except KeyboardInterrupt:
        print("\nExiting Cup Game...", flush=True)
    finally:
        game.shutdown()