#!/usr/bin/env python3
"""Disable NAO's ALAutonomousLife (breathing, background movement, etc.)
so the robot only moves in response to explicit commands from our
controller. Uses the open-source `qi` bindings (pip install qi --user),
not the proprietary NAOqi SDK / Choregraphe.

ALAutonomousLife's "solitary" state (NAOqi's out-of-the-box default)
actively drives idle joint motion -- including breathing animation --
independent of ALMotion.setBreathEnabled, and can compete with or
override externally-commanded joint positions. Setting it to "disabled"
stops all of that and leaves the robot in a pure puppet/motion-only mode.

NOTE: this call causes a brief, real transition movement on the robot
as it settles out of autonomous life (commonly a move to a neutral/crouch
posture) -- stand near it / be ready to support it the first time you run
this on a given power-on.

Usage:
  python3 disable_autonomous_life.py [--ip 192.168.1.2] [--port 9559] [--enable]
"""
import argparse
import qi


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ip", default="192.168.1.2")
    parser.add_argument("--port", type=int, default=9559)
    parser.add_argument("--enable", action="store_true",
                         help="re-enable autonomous life (solitary) instead of disabling it")
    args = parser.parse_args()

    app = qi.Application(url=f"tcp://{args.ip}:{args.port}")
    app.start()
    life = app.session.service("ALAutonomousLife")

    before = life.getState()
    target = "solitary" if args.enable else "disabled"
    print(f"ALAutonomousLife state before: {before}")
    if before == target:
        print(f"Already '{target}', nothing to do.")
        return
    life.setState(target)
    print(f"ALAutonomousLife state after: {life.getState()}")


if __name__ == "__main__":
    main()
