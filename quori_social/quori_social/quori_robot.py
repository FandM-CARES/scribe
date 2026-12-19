import json
import os
import subprocess
import time
from datetime import datetime

from .quori_backend import QuoriBackend


EMOTIONS = {
    "happy":      "happy",
    "confused":   "confused",
    "thinking":   "thinking",
    "scared":     "fear",
    "terrified":  "fear",
    "love":       "love",
    "looking":    "looking",
    "surprised":  "surprised",
    "default":    "default",
}

JOINT_HOME = {
    "pan_joint":  0.0,
    "tilt_joint": 0.0,
    "neck_joint": 0.04,
}

LOOK_MAP = {
    "upperleft":  {"pan_joint": 0.6, "tilt_joint": -0.698},
    "up":         {"pan_joint": 0.0, "tilt_joint": -0.698},
    "upperright": {"pan_joint": -0.6, "tilt_joint": -0.698},
    "left":       {"pan_joint": 0.5, "tilt_joint": 0.0},
    "center":     {"pan_joint": 0.0, "tilt_joint": 0.0},
    "right":      {"pan_joint": -0.5, "tilt_joint": 0.0},
    "lowerleft":  {"pan_joint": 0.6, "tilt_joint": 0.436},
    "down":       {"pan_joint": 0.0, "tilt_joint": 0.436},
    "lowerright": {"pan_joint": -0.6, "tilt_joint": 0.436},
}

POINT_MAP = {
    "up":         {"pan_joint": 0.0, "tilt_joint": -1.0},
    "down":       {"pan_joint": 0.0, "tilt_joint": 1.0},
    "left":       {"pan_joint": 1.0, "tilt_joint": 0.0},
    "right":      {"pan_joint": -1.0, "tilt_joint": 0.0},
    "upperleft":  {"pan_joint": 0.6, "tilt_joint": -0.8},
    "upperright": {"pan_joint": -0.6, "tilt_joint": -0.8},
    "lowerleft":  {"pan_joint": 0.6, "tilt_joint": 0.8},
    "lowerright": {"pan_joint": -0.6, "tilt_joint": 0.8},
    "forwards":   {"pan_joint": 0.0, "tilt_joint": 0.0},
    "default":    {"pan_joint": 0.0, "tilt_joint": 0.0},
    "upwards":    {"pan_joint": 0.0, "tilt_joint": -1.0},
    "downwards":  {"pan_joint": 0.0, "tilt_joint": 1.0},
}


AUDIO_DIR = os.path.expanduser("~/quori_audios")

# Audio routing (2026-10-01): speech is synthesized straight to a wav (no
# parallel parec/recording hack needed -- flite already writes a clean file),
# then played to a PulseAudio null sink. A module-loopback from that sink to
# the real Bluetooth speaker makes it audible live; the null sink's own
# monitor is what a screen recorder should capture, since it is unaffected by
# the Bluetooth link's per-utterance wake/cutoff. See social_robot_face_vizij
# README for the full audio setup (sinks/loopback aren't persisted across
# reboots -- see setup_quori_audio.sh).
TTS_VOICE = "slt"
PLAYBACK_SINK = "quori_voice"


class QuoriRobot:

    def __init__(self, backend: QuoriBackend):
        self._b = backend
        os.makedirs(AUDIO_DIR, exist_ok=True)

    def say_text(self, text):
        self._b.say(text)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        wav_path = os.path.join(AUDIO_DIR, f"{timestamp}.wav")
        subprocess.run(["flite", "-t", text, "-voice", TTS_VOICE, "-o", wav_path])
        subprocess.run(["paplay", f"--device={PLAYBACK_SINK}", wav_path])

    def look_in_direction(self, direction):
        direction = direction.lower()
        if direction in LOOK_MAP:
            self._b.set_joints(LOOK_MAP[direction])
        else:
            print(f"  [warn] unknown direction: {direction}")

    def point_at(self, direction, arm=None):
        direction = direction.lower()
        if direction in POINT_MAP:
            if direction in ("up", "upwards", "upperleft", "upperright"):
                self._b.set_joints([
                    {"neck_joint": -0.04, "tilt_joint": 0.1},
                    POINT_MAP[direction],
                ], delay=0.01)
            elif direction in ("down", "downwards", "lowerleft", "lowerright"):
                self._b.set_joints([
                    {"neck_joint": 0.04, "tilt_joint": -0.1},
                    POINT_MAP[direction],
                ], delay=0.01)
            else:
                self._b.set_joints(POINT_MAP[direction], delay=0.01)
            # Hold the point -- don't auto-return to JOINT_HOME. The corpus
            # scripts already include their own explicit return (a later
            # PointAt(default, ...), LookInDirection, or Home call); an
            # unconditional 0.8s auto-center here was fighting that timing,
            # snapping back to center while the script's own Pause was still
            # running (looked like the point was never actually held).
        else:
            print(f"  [warn] unknown point direction: {direction}")

    def tilt_head(self, direction, amount="small"):
        # Quori has no roll axis, so TiltHead (left, right, middle) is a no-op.
        pass

    def set_eyes(self, emotion):
        emotion = emotion.lower()
        if emotion not in EMOTIONS:
            print(f"  [warn] unknown emotion: {emotion}")
            return
        self._b.set_eyes(emotion)

    def pause(self, ms):
        time.sleep(int(ms) / 1000.0)

    def home(self):
        self._b.set_joints(JOINT_HOME)

    def run_script(self, actions):
        for action in actions:
            name = action["name"]
            args = action.get("args", [])
            if name == "SayText":
                self.say_text(*args)
            elif name == "PointAt":
                self.point_at(*args)
            elif name == "LookInDirection":
                self.look_in_direction(*args)
            elif name == "Pause":
                self.pause(*args)
            elif name == "TiltHead":
                self.tilt_head(*args)
            elif name == "SetEyes":
                self.set_eyes(*args)
            elif name == "SetJoint":
                self._b.set_joint(args[0], float(args[1]))
            elif name == "Home":
                self.home()
            else:
                print(f"  [warn] unknown action: {name}")
