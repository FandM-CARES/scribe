#!/usr/bin/env python3
"""Control simulated Misty in Gazebo via gz topic commands.

Usage:
  python3 misty_api.py look up
  python3 misty_api.py say "Hello"
  python3 misty_api.py eyes happy
  python3 misty_api.py point upwards left
  python3 misty_api.py tilt left small
  python3 misty_api.py pause 1500
  python3 misty_api.py wave
  python3 misty_api.py nod
  python3 misty_api.py shake
  python3 misty_api.py introduce
  python3 misty_api.py home              # reset all joints to center
  python3 misty_api.py script '{"actionList": [...]}'

Flask server (for REST API):
  python3 misty_api.py --server [--port 5000]
"""

import argparse
import json
import os
import subprocess
import sys
import time


def gz_topic(topic, msg_type, data):
    cmd = [
        "gz", "topic", "-t", topic,
        "-m", msg_type,
        "-p", data,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
    if result.returncode != 0:
        print(f"  [err] {result.stderr.strip()}")
    return result.returncode == 0


def set_joint(name, position):
    topic = f"/model/misty/joint/{name}/0/cmd_pos"
    ok = gz_topic(topic, "gz.msgs.Double", f"data: {position}")
    if ok:
        print(f"  {name} -> {position}")
    return ok


def set_joints(joints):
    for name, pos in joints.items():
        set_joint(name, pos)


# ---- Emotion-to-eye mappings (for real Misty REST API) ----
# Misty's face is an LCD screen; these map to image filenames or LED colors
EMOTIONS = {
    "happy":      "happy",
    "confused":   "confused",
    "thinking":   "thinking",
    "scared":     "fear",
    "terrified":  "fear",
    "love":       "love",
    "looking":    "looking",
    "default":    "default",
}

# For real Misty: would call Misty's REST API to set face image or LED
#   requests.post(f"http://{ip}/api/face", json={"FileName": "happy.jpg"})
# For Gazebo: just logs the emotion
def set_eyes(emotion, ip=None, port=None):
    emotion = emotion.lower()
    if emotion not in EMOTIONS:
        print(f"  [warn] unknown emotion: {emotion}")
        return
    print(f"  [Misty eyes]: {emotion}")


# ---- Action mappings ----
# Joint ranges: NECK_JOINT ±1.57, HEAD_JOINT ±0.5, ARMS ±1.57

JOINT_HOME = {
    "NECK_JOINT": 0.0,
    "HEAD_JOINT": 0.0,
    "LEFT_ARM_CONNECTOR_JOINT": 0.0,
    "RIGHT_ARM_CONNECTOR_JOINT": 0.0,
}

LOOK_MAP = {
    "upperleft":  {"NECK_JOINT": 0.6, "HEAD_JOINT": -0.8},
    "up":         {"NECK_JOINT": 0.0, "HEAD_JOINT": -1.0},
    "upperright": {"NECK_JOINT": -0.6, "HEAD_JOINT": -0.8},
    "left":       {"NECK_JOINT": 1.0, "HEAD_JOINT": 0.0},
    "center":     {"NECK_JOINT": 0.0, "HEAD_JOINT": 0.0},
    "right":      {"NECK_JOINT": -1.0, "HEAD_JOINT": 0.0},
    "lowerleft":  {"NECK_JOINT": 0.6, "HEAD_JOINT": 0.8},
    "down":       {"NECK_JOINT": 0.0, "HEAD_JOINT": 1.0},
    "lowerright": {"NECK_JOINT": -0.6, "HEAD_JOINT": 0.8},
}

POINT_MAP = {
    "up":         {"NECK_JOINT": 0.0, "HEAD_JOINT": -1.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": -1.4},
    "down":       {"NECK_JOINT": 0.0, "HEAD_JOINT": 1.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": 0.6},
    "left":       {"NECK_JOINT": 1.0, "HEAD_JOINT": 0.0, "LEFT_ARM_CONNECTOR_JOINT": -0.8, "RIGHT_ARM_CONNECTOR_JOINT": 0.0},
    "right":      {"NECK_JOINT": -1.0, "HEAD_JOINT": 0.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": -0.8},
    "upperleft":  {"NECK_JOINT": 0.6, "HEAD_JOINT": -0.8, "LEFT_ARM_CONNECTOR_JOINT": -1.4, "RIGHT_ARM_CONNECTOR_JOINT": 0.0},
    "upperright": {"NECK_JOINT": -0.6, "HEAD_JOINT": -0.8, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": -1.4},
    "lowerleft":  {"NECK_JOINT": 0.6, "HEAD_JOINT": 0.8, "LEFT_ARM_CONNECTOR_JOINT": 0.6, "RIGHT_ARM_CONNECTOR_JOINT": 0.0},
    "lowerright": {"NECK_JOINT": -0.6, "HEAD_JOINT": 0.8, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": 0.6},
    "forwards":   {"NECK_JOINT": 0.0, "HEAD_JOINT": 0.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": -0.8},
    "default":    {"NECK_JOINT": 0.0, "HEAD_JOINT": 0.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": 0.0},
    "upwards":    {"NECK_JOINT": 0.0, "HEAD_JOINT": -1.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": -1.4},
    "downwards":  {"NECK_JOINT": 0.0, "HEAD_JOINT": 1.0, "LEFT_ARM_CONNECTOR_JOINT": 0.0, "RIGHT_ARM_CONNECTOR_JOINT": 0.6},
}


# ---- Commands ----

def say_text(text, ip=None, port=None):
    print(f"  [Misty]: {text}")


def look_in_direction(direction, ip=None, port=None):
    direction = direction.lower()
    if direction in LOOK_MAP:
        set_joints(LOOK_MAP[direction])
    else:
        print(f"  [warn] unknown direction: {direction}")


def point_at(direction, arm=None, ip=None, port=None):
    direction = direction.lower()
    if direction in POINT_MAP:
        set_joints(POINT_MAP[direction])
    else:
        print(f"  [warn] unknown point direction: {direction}")


def tilt_head(direction, amount="small", ip=None, port=None):
    print("  [warn] TiltHead not supported on Misty (no roll axis)")


def pause(ms, ip=None, port=None):
    time.sleep(int(ms) / 1000.0)


ACTIONS = {
    "SayText": say_text,
    "PointAt": point_at,
    "LookInDirection": look_in_direction,
    "Pause": pause,
    "TiltHead": tilt_head,
    "SetEyes": set_eyes,
}


def run_script(actions, ip=None, port=None):
    for action in actions:
        name = action["name"]
        args = action.get("args", [])
        func = ACTIONS.get(name)
        if func:
            func(*args, ip=ip, port=port)
        else:
            print(f"  [warn] unknown action: {name}")


def say(text):
    say_text(text)


def look(direction):
    look_in_direction(direction)


def point(direction, arm=None):
    point_at(direction)


def tilt(direction, amount="small"):
    tilt_head(direction, amount)


def pause(ms):
    time.sleep(int(ms) / 1000.0)


def home():
    set_joints(JOINT_HOME)


# ---- Pre-built behaviors ----

def behave_wave():
    set_joint("LEFT_ARM_CONNECTOR_JOINT", 0.0)
    for _ in range(3):
        set_joint("RIGHT_ARM_CONNECTOR_JOINT", -1.4)
        set_joint("RIGHT_ARM_CONNECTOR_JOINT", -1.0)
    set_joint("RIGHT_ARM_CONNECTOR_JOINT", 0.0)


def behave_nod():
    for _ in range(3):
        set_joint("HEAD_JOINT", 0.8)
        time.sleep(0.15)
        set_joint("HEAD_JOINT", 0.0)
        time.sleep(0.15)


def behave_shake():
    actions = [
        {"name": "LookInDirection", "args": ["left"]},
        {"name": "Pause", "args": ["300"]},
        {"name": "LookInDirection", "args": ["right"]},
        {"name": "Pause", "args": ["300"]},
        {"name": "LookInDirection", "args": ["left"]},
        {"name": "Pause", "args": ["300"]},
        {"name": "LookInDirection", "args": ["right"]},
        {"name": "Pause", "args": ["300"]},
        {"name": "LookInDirection", "args": ["center"]},
    ]
    run_script(actions)


def behave_introduce():
    actions = [
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "SayText", "args": ["Hello, my name is Misty."]},
        {"name": "Pause", "args": ["500"]},
        {"name": "PointAt", "args": ["default", "right"]},
    ]
    run_script(actions)


def behave_surprised():
    actions = [
        {"name": "LookInDirection", "args": ["up"]},
        {"name": "PointAt", "args": ["upwards", "left"]},
        {"name": "Pause", "args": ["1000"]},
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "PointAt", "args": ["default", "left"]},
    ]
    run_script(actions)


# ---- CLI ----

def print_usage():
    print(__doc__)
    print("Directions (look):", ", ".join(LOOK_MAP.keys()))
    print("Directions (point):", ", ".join(POINT_MAP.keys()))
    print("Emotions:", ", ".join(EMOTIONS.keys()))
    print()
    print("Behaviors: wave, nod, shake, introduce, surprised, home")


def run_cli(args):
    if not args or args[0] in ("-h", "--help", "help"):
        print_usage()
        return

    cmd = args[0]

    if cmd == "say":
        text = " ".join(args[1:]) if len(args) > 1 else "Hello"
        say(text)

    elif cmd == "eyes":
        emotion = args[1].lower() if len(args) > 1 else "default"
        set_eyes(emotion)

    elif cmd == "look":
        direction = args[1].lower() if len(args) > 1 else "center"
        look(direction)

    elif cmd == "point":
        direction = args[1].lower() if len(args) > 1 else "forwards"
        point(direction)

    elif cmd == "tilt":
        direction = args[1].lower() if len(args) > 1 else "left"
        amount = args[2].lower() if len(args) > 2 else "small"
        tilt(direction, amount)

    elif cmd in ("pause", "wait", "sleep"):
        ms = args[1] if len(args) > 1 else "1000"
        pause(ms)

    elif cmd == "home":
        home()

    elif cmd == "wave":
        behave_wave()

    elif cmd == "nod":
        behave_nod()

    elif cmd == "shake":
        behave_shake()

    elif cmd == "introduce":
        behave_introduce()

    elif cmd == "surprised":
        behave_surprised()

    elif cmd == "script":
        raw = " ".join(args[1:])
        if not raw:
            raw = sys.stdin.read()
        script = json.loads(raw)
        run_script(script.get("actionList", []))

    else:
        print(f"Unknown command: {cmd}")
        print()
        print_usage()


# ---- Flask REST API server ----

def run_server(port=5000):
    try:
        from flask import Flask, request, make_response
        from flask_restful import Resource, Api, reqparse
    except ImportError:
        print("Flask and flask-restful required. Install with: pip install flask flask-restful")
        sys.exit(1)

    app = Flask(__name__)
    api = Api(app)

    connected_ip = None
    connected_port = None

    class Endpoint(Resource):
        @staticmethod
        def respond(*args):
            response = make_response(*args)
            response.headers.add("Access-Control-Allow-Origin", "null")
            response.headers.add("Access-Control-Allow-Headers", "*")
            response.headers.add("Access-Control-Allow-Methods", "*")
            return response
        def options(self):
            return Endpoint.respond()

    class Connect_Endpoint(Endpoint):
        def post(self):
            parser = reqparse.RequestParser()
            parser.add_argument("ip", required=True, type=str, help="Robot ip address")
            parser.add_argument("port", required=False, default=9559, type=int, help="Robot port number")
            args = parser.parse_args()

            nonlocal connected_ip, connected_port
            connected_ip = args["ip"]
            connected_port = args["port"]

            print(f"API: CONFIGURED CONNECTION to {connected_ip}:{connected_port}")
            return Endpoint.respond({"message": f"Connected to {connected_ip}:{connected_port}"}, 200)

    class Command_Endpoint(Endpoint):
        def post(self):
            if request.headers.get("Content-Type") != "application/json":
                return Endpoint.respond({"message": "command(s) failed: expected JSON"}, 400)

            data = request.get_json()
            action_list = data.get("actionList", [])

            print(f"API: ENACTING COMMAND CHAIN -> {action_list}")
            run_script(action_list, ip=connected_ip, port=connected_port)

            return Endpoint.respond({"message": "Enacted command chain"}, 200)

    api.add_resource(Command_Endpoint, "/api/behavior")
    api.add_resource(Connect_Endpoint, "/api/connect")

    print(f"Starting Misty Gazebo API server on port {port}...")
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Misty II Gazebo API", add_help=False)
    parser.add_argument("--server", action="store_true", help="Run Flask REST API server")
    parser.add_argument("--port", type=int, default=5000, help="Port for Flask server")
    parser.add_argument("args", nargs=argparse.REMAINDER)
    ns, unknown = parser.parse_known_args()

    if ns.server:
        run_server(port=ns.port)
    else:
        run_cli(ns.args + unknown)
