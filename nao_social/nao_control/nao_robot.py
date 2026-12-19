import time

from .nao_backend import NaoBackend

# Joint angles are in radians. Signs follow Aldebaran's NAO joint reference,
# except HeadPitch, which on a real NAO V6 is positive = down, negative = up
# (the opposite of the documentation).
#   HipPitch: positive = lean forward, negative = lean back.
#   KneePitch: the sign convention is unverified, so every KneePitch value
#   below is kept small. Test leg motion on hardware at low speed first.
# The L/R mirroring in _point_joints_for_arm follows the documented joint
# ranges (e.g. LElbowRoll is always negative, RElbowRoll always positive).
# The values are starting points that have only partly been tuned on hardware.
JOINT_HOME = {
    "HeadYaw": 0.0,
    "HeadPitch": 0.0,
    "LShoulderPitch": 1.4,
    "LShoulderRoll": 0.1,
    "LElbowYaw": -1.2,
    "LElbowRoll": -0.5,
    "LWristYaw": 0.0,
    "RShoulderPitch": 1.4,
    "RShoulderRoll": -0.1,
    "RElbowYaw": 1.2,
    "RElbowRoll": 0.5,
    "RWristYaw": 0.0,
}
# Home deliberately leaves the hips and knees alone: it runs at the end of
# most scripts, and driving the legs to an assumed neutral that often is the
# unverified leg motion the posture safety check exists to prevent. A body
# posture from an emotion stays until another emotion's body cue replaces it.

# HeadPitch uses about two-thirds of the hardware range, which the robot
# reports via ALMotion.getLimits as [-0.672, 0.515].
LOOK_MAP = {
    "up":         {"HeadYaw": 0.0,  "HeadPitch": -0.42},
    "down":       {"HeadYaw": 0.0,  "HeadPitch": 0.35},
    "left":       {"HeadYaw": 0.6,  "HeadPitch": 0.0},
    "right":      {"HeadYaw": -0.6, "HeadPitch": 0.0},
    "center":     {"HeadYaw": 0.0,  "HeadPitch": 0.0},
    "upperleft":  {"HeadYaw": 0.6,  "HeadPitch": -0.42},
    "upperright": {"HeadYaw": -0.6, "HeadPitch": -0.42},
    "lowerleft":  {"HeadYaw": 0.6,  "HeadPitch": 0.35},
    "lowerright": {"HeadYaw": -0.6, "HeadPitch": 0.35},
}

# Direction -> {joint suffix: angle}, applied to the chosen arm's ShoulderPitch/
# ShoulderRoll/ElbowRoll. Roll-type joints (ShoulderRoll, ElbowRoll) mirror sign
# between the left and right arm; _point_joints_for_arm() handles that flip.
POINT_OFFSETS = {
    "up":         {"ShoulderPitch": -0.7, "ShoulderRoll": 0.1, "ElbowRoll": -0.3},
    "upperleft":  {"ShoulderPitch": -0.7, "ShoulderRoll": 0.1, "ElbowRoll": -0.3},
    "upperright": {"ShoulderPitch": -0.7, "ShoulderRoll": 0.1, "ElbowRoll": -0.3},
    "down":       {"ShoulderPitch": 1.2,  "ShoulderRoll": 0.1, "ElbowRoll": -0.8},
    "lowerleft":  {"ShoulderPitch": 1.2,  "ShoulderRoll": 0.1, "ElbowRoll": -0.8},
    "lowerright": {"ShoulderPitch": 1.2,  "ShoulderRoll": 0.1, "ElbowRoll": -0.8},
    "left":       {"ShoulderPitch": 0.3,  "ShoulderRoll": 1.0, "ElbowRoll": -0.3},
    "right":      {"ShoulderPitch": 0.3,  "ShoulderRoll": 1.0, "ElbowRoll": -0.3},
    "default":    {"ShoulderPitch": 1.3,  "ShoulderRoll": 0.1, "ElbowRoll": -0.3},
}
# With arm="both" and a "left"/"right" direction, the arm on the other side
# can't swing that way (RShoulderRoll's range, -1.326..+0.314, can't cross the
# body), so it reaches across with the elbow instead. Defined for the left
# arm reaching right; _point_joints_for_arm mirrors it for the right arm.
# Not yet tested on hardware.
POINT_OFFSETS_CROSS = {"ShoulderPitch": 0.3, "ShoulderRoll": -0.3, "ElbowRoll": -0.8, "ElbowYaw": -0.3}
# The diagonal directions reuse their vertical counterpart's offsets; which
# side is pointed at comes from the arm chosen (ARM_MAP), not the angle.

ARM_MAP = {
    "left": ["L"],
    "right": ["R"],
    "both": ["L", "R"],
}

DEFAULT_SPEED = 0.1      # fraction of max joint speed (emotions, Home)
LOOK_POINT_SPEED = 0.3   # LookInDirection and PointAt looked sluggish at 0.1
LEG_SPEED = 0.05         # hips/knees always move at this fixed, slow pace

# Emotion -> body posture (NAO has no expressive eyes, so SetEyes moves the
# head, arms and sometimes legs instead of changing LEDs). Each entry has:
#   "joints": head/arm angles, always applied;
#   "speed":  optional speed for "joints" (default DEFAULT_SPEED);
#   "body":   optional hip/knee angles, applied at LEG_SPEED and only when
#             NaoBackend.lower_body_safe() says the legs are stiff and still
#             near their startup pose (see posture_monitor.py).
EMOTION_POSTURES = {
    # Scripts often end on SetEyes(neutral) without a Home, expecting the
    # robot to return to rest, so neutral/default reset the head and arms
    # (but not the legs, as with Home).
    "default":   {"joints": dict(JOINT_HOME)},
    "neutral":   {"joints": dict(JOINT_HOME)},
    "happy":     {
        "joints": {"HeadPitch": -0.15, "LShoulderPitch": 0.9, "RShoulderPitch": 0.9},
        "body": {"LHipPitch": -0.1, "RHipPitch": -0.1,
                  "LKneePitch": -0.05, "RKneePitch": -0.05},  # stand up tall/straight
    },
    "sad":       {
        "joints": {"HeadPitch": 0.3, "LShoulderPitch": 1.6, "RShoulderPitch": 1.6},
        "speed": 0.05,  # slow, sluggish — half the default pace
        "body": {"LHipPitch": 0.15, "RHipPitch": 0.15,
                  "LKneePitch": 0.15, "RKneePitch": 0.15},  # slouch, knees soften
    },
    "angry":     {
        "joints": {"HeadPitch": 0.1, "LElbowRoll": -0.9, "RElbowRoll": 0.9},
        "body": {"LHipPitch": 0.15, "RHipPitch": 0.15},  # lean in
    },
    "surprised": {
        "joints": {"HeadPitch": -0.3, "LShoulderPitch": 0.5, "RShoulderPitch": 0.5},
        "speed": 0.2,  # quick, startled snap — double the default pace
    },
    "confused":  {"joints": {"HeadYaw": 0.3, "HeadPitch": 0.1}},
    "thinking":  {
        "joints": {
            "HeadYaw": 0.3, "HeadPitch": 0.15,
            # Right hand to chin. A rough pose that needs tuning on hardware.
            "RShoulderPitch": 0.3, "RShoulderRoll": -0.15,
            "RElbowYaw": 1.0, "RElbowRoll": 1.3, "RWristYaw": 0.5,
        },
        "body": {"LHipPitch": 0.2, "RHipPitch": 0.2,
                  "LKneePitch": 0.2, "RKneePitch": 0.2},  # stoop, deeper than sad's slouch
    },
    "love":      {
        "joints": {"HeadPitch": -0.1, "LShoulderPitch": 1.0, "RShoulderPitch": 1.0},
        "body": {"LHipPitch": 0.1, "RHipPitch": 0.1,
                  "LKneePitch": 0.1, "RKneePitch": 0.1},  # soft, leaning in gently
    },
    "looking":   {"joints": {"HeadPitch": -0.1}},
    "sleepy":    {"joints": {"HeadPitch": 0.4, "HeadYaw": 0.15}},  # droop + loll to one side
    "concerned": {"joints": {"HeadPitch": 0.15}},
    # A fast flinch with both arms raised and the hips leaning back. Meant as
    # a face shield; on hardware the arms end up pointing straight up.
    "scared":    {"joints": {"HeadPitch": -0.2,
                              "LShoulderPitch": 0.0, "RShoulderPitch": 0.0,
                              "LShoulderRoll": 0.15, "RShoulderRoll": -0.15,
                              "LElbowYaw": -1.8, "RElbowYaw": 1.8,
                              "LElbowRoll": -1.3, "RElbowRoll": 1.3,
                              "LWristYaw": -0.5, "RWristYaw": 0.5},
                  "speed": 0.25,
                  "body": {"LHipPitch": -0.15, "RHipPitch": -0.15}},
    "terrified": {"joints": {"HeadPitch": -0.2,
                              "LShoulderPitch": 0.0, "RShoulderPitch": 0.0,
                              "LShoulderRoll": 0.15, "RShoulderRoll": -0.15,
                              "LElbowYaw": -1.8, "RElbowYaw": 1.8,
                              "LElbowRoll": -1.3, "RElbowRoll": 1.3,
                              "LWristYaw": -0.5, "RWristYaw": 0.5},
                  "speed": 0.25,
                  "body": {"LHipPitch": -0.2, "RHipPitch": -0.2}},
}


def _point_joints_for_arm(prefix, offsets):
    joints = {}
    for suffix, value in offsets.items():
        if prefix == "R" and suffix in ("ShoulderRoll", "ElbowRoll", "ElbowYaw"):
            value = -value
        joints[f"{prefix}{suffix}"] = value
    return joints


class NaoRobot:

    def __init__(self, backend: NaoBackend):
        self._b = backend

    def say_text(self, text):
        self._b.say(text)

    def look_in_direction(self, direction):
        direction = direction.lower()
        if direction in LOOK_MAP:
            self._b.set_joints(LOOK_MAP[direction], LOOK_POINT_SPEED)
        else:
            print(f"  [warn] unknown direction: {direction}")

    def point_at(self, direction, arm=None):
        # PointAt.srv's `arm` is a string with no ROS default value of None —
        # an unset field arrives as "", not None — so both must map to "both".
        if not arm:
            arm = "both"
        direction = direction.lower()
        if arm not in ARM_MAP:
            print(f"  [warn] unknown point arm: {arm}")
            return
        if direction not in POINT_OFFSETS:
            print(f"  [warn] unknown point direction: {direction}")
            return
        joints = {}
        for prefix in ARM_MAP[arm]:
            # The arm on the far side can't swing across the body, so for
            # left/right it reaches across with the elbow instead.
            side = "left" if prefix == "L" else "right"
            if direction in ("left", "right") and direction != side:
                joints.update(_point_joints_for_arm(prefix, POINT_OFFSETS_CROSS))
            else:
                joints.update(_point_joints_for_arm(prefix, POINT_OFFSETS[direction]))
        self._b.set_joints(joints, LOOK_POINT_SPEED)

    def tilt_head(self, direction, amount="small"):
        # NAO's neck has no roll axis, so there's nothing to tilt (as on
        # Quori). Head gestures use LookInDirection instead.
        pass

    def set_eyes(self, emotion):
        emotion = emotion.lower()
        if emotion not in EMOTION_POSTURES:
            print(f"  [warn] unknown emotion: {emotion}")
            return
        posture = EMOTION_POSTURES[emotion]
        joints = posture.get("joints", {})
        if joints:
            self._b.set_joints(joints, posture.get("speed", DEFAULT_SPEED))
        body = posture.get("body")
        if body:
            if self._b.lower_body_safe():
                self._b.set_joints(body, LEG_SPEED)
            else:
                print(f"  [nao] skipping body posture for '{emotion}': "
                      f"legs not confirmed stiff/standing")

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
            elif name == "Home":
                self.home()
            else:
                print(f"  [warn] unknown action: {name}")
