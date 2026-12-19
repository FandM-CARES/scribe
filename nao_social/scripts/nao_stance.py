#!/usr/bin/env python3
"""Manually control NAO's stand/crouch stance without ALAutonomousLife.

The chest button's stand/crouch toggle is wired through ALAutonomousLife's
own state machine -- triggering it re-enables autonomous life (breathing,
background movement) as a side effect. ALMotion.wakeUp() / ALMotion.rest()
control stiffness and posture directly and don't depend on autonomous life,
so this script always disables autonomous life first, then drives stance
with the raw ALMotion calls. Use this instead of the chest button when you
want the robot standing (or crouched) but without breathing/idle motion.

Uses the open-source `qi` bindings (pip install qi --user), not the
proprietary NAOqi SDK / Choregraphe.

Usage:
  python3 nao_stance.py stand   [--ip 192.168.1.2] [--port 9559]
  python3 nao_stance.py crouch  [--ip 192.168.1.2] [--port 9559]
  python3 nao_stance.py status  [--ip 192.168.1.2] [--port 9559]
"""
import argparse
import qi


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["stand", "crouch", "status"])
    parser.add_argument("--ip", default="192.168.1.2")
    parser.add_argument("--port", type=int, default=9559)
    args = parser.parse_args()

    app = qi.Application(url=f"tcp://{args.ip}:{args.port}")
    app.start()
    session = app.session
    life = session.service("ALAutonomousLife")
    motion = session.service("ALMotion")
    posture = session.service("ALRobotPosture")

    if args.action == "status":
        print(f"life state: {life.getState()}")
        print(f"posture:    {posture.getPosture()}")
        print(f"awake:      {motion.robotIsWakeUp()}")
        return

    if life.getState() != "disabled":
        print(f"ALAutonomousLife was '{life.getState()}', disabling it...")
        life.setState("disabled")

    if args.action == "stand":
        print("Waking up (stiffen + stand)...")
        motion.wakeUp()
    else:
        print("Resting (relax + crouch)...")
        motion.rest()

    print(f"Done. posture={posture.getPosture()} awake={motion.robotIsWakeUp()} "
          f"life={life.getState()}")


if __name__ == "__main__":
    main()
