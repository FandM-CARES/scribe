#!/usr/bin/env python3
import sys
import rclpy
from rclpy.node import Node
from social_robot_interfaces.srv import (
    Say, LookInDirection, PointAt, TiltHead, SetEyes, Pause, RunBehavior,
)

NS = "/social_robot"

ACTIONS = {
    "say":   (Say,            f"{NS}/say",        {"text": 0}),
    "look":  (LookInDirection, f"{NS}/look",       {"direction": 0}),
    "point": (PointAt,         f"{NS}/point",      {"direction": 0, "arm": 1}),
    "tilt":  (TiltHead,        f"{NS}/tilt",       {"direction": 0, "amount": 1}),
    "eyes":  (SetEyes,         f"{NS}/set_eyes",   {"emotion": 0}),
    "pause": (Pause,           f"{NS}/pause",      {"milliseconds": 0}),
}

BEHAVIORS = {
    "home":      (RunBehavior, f"{NS}/run_behavior", "home"),
    "wave":      (RunBehavior, f"{NS}/run_behavior", "wave"),
    "nod":       (RunBehavior, f"{NS}/run_behavior", "nod"),
    "shake":     (RunBehavior, f"{NS}/run_behavior", "shake"),
    "introduce": (RunBehavior, f"{NS}/run_behavior", "introduce"),
    "surprised": (RunBehavior, f"{NS}/run_behavior", "surprised"),
    "greet_alissa": (RunBehavior, f"{NS}/run_behavior", "greet_alissa"),
}

INT_TYPES = {"int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64", "byte"}
FLOAT_TYPES = {"float32", "float64"}


def _call(node, srv_type, service_name, request, timeout=5.0):
    cli = node.create_client(srv_type, service_name)
    if not cli.wait_for_service(timeout_sec=timeout):
        print(f"Service {service_name} not available", file=sys.stderr)
        return None
    future = cli.call_async(request)
    rclpy.spin_until_future_complete(node, future, timeout_sec=timeout + 5.0)
    if future.result() is not None:
        return future.result()
    print(f"Error: {future.exception()}", file=sys.stderr)
    return None


def _run_action(node, srv_type, service_name, fields, args):
    req = srv_type.Request()
    for field, idx in fields.items():
        val = args[idx] if idx < len(args) else None
        if val is None:
            continue
        ros2_type = type(req)._fields_and_field_types.get(field, "string")
        if ros2_type in INT_TYPES:
            val = int(val)
        elif ros2_type in FLOAT_TYPES:
            val = float(val)
        elif isinstance(val, str):
            try:
                val = float(val)
            except ValueError:
                pass
        setattr(req, field, val)
    res = _call(node, srv_type, service_name, req)
    if res and getattr(res, "success", True):
        print("  ok")
        return 0
    return 1


def _run_behavior(node, behavior_name):
    req = RunBehavior.Request()
    req.name = behavior_name
    res = _call(node, RunBehavior, f"{NS}/run_behavior", req)
    if res and getattr(res, "success", True):
        print("  ok")
        return 0
    return 1


def print_usage():
    print("usage: social_robot <command> [args...]")
    print()
    print("Actions:")
    for name in ACTIONS:
        print(f"  {name:<30} {name}")
    print()
    print("Behaviors:")
    for name in BEHAVIORS:
        print(f"  {name:<30} Run the {name} behavior")
    print()
    print("Script:")
    print("  script <file>            Run actions from a JSON script file")
    print()


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help", "help"):
        print_usage()
        return

    cmd = args[0]
    cmd_args = args[1:]

    if cmd not in ACTIONS and cmd not in BEHAVIORS and cmd != "script":
        print(f"Unknown command: {cmd}", file=sys.stderr)
        print_usage()
        sys.exit(1)

    rclpy.init()
    node = Node("social_robot_cli")
    rc = 1

    if cmd in ACTIONS:
        srv_type, service_name, fields = ACTIONS[cmd]
        rc = _run_action(node, srv_type, service_name, fields, cmd_args)
    elif cmd in BEHAVIORS:
        _, _, behavior_name = BEHAVIORS[cmd]
        rc = _run_behavior(node, behavior_name)
    elif cmd == "script":
        from .script_processor import run_script
        rc = 0 if run_script(node, cmd_args[0]) else 1

    node.destroy_node()
    rclpy.shutdown()
    sys.exit(rc)


if __name__ == "__main__":
    main()
