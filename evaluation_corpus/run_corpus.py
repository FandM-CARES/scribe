#!/usr/bin/env python3
"""Run every entry in corpus.json through a live social_robot controller
node's services, reporting pass/fail per entry. Assumes a controller node
(misty_social, quori_social, or nao_social, backend:=print) is
already running and advertising /social_robot/*."""
import json
import sys
import rclpy
from rclpy.node import Node
from social_robot_interfaces.srv import (
    Say, LookInDirection, PointAt, TiltHead, SetEyes, Pause,
)

ACTION_MAP = {
    "SayText":         (Say, "/social_robot/say", {"text": 0}),
    "LookInDirection": (LookInDirection, "/social_robot/look", {"direction": 0}),
    "PointAt":         (PointAt, "/social_robot/point", {"direction": 0, "arm": 1}),
    "TiltHead":        (TiltHead, "/social_robot/tilt", {"direction": 0, "amount": 1}),
    "SetEyes":         (SetEyes, "/social_robot/set_eyes", {"emotion": 0}),
    "Pause":           (Pause, "/social_robot/pause", {"milliseconds": 0}),
}


INT_TYPES = {"int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64", "byte"}
FLOAT_TYPES = {"float32", "float64"}


def fill_request(srv_type, fields, args):
    req = srv_type.Request()
    for field, idx in fields.items():
        if idx >= len(args):
            continue
        val = args[idx]
        ros2_type = type(req)._fields_and_field_types.get(field, "string")
        if ros2_type in INT_TYPES:
            val = int(val)
        elif ros2_type in FLOAT_TYPES:
            val = float(val)
        setattr(req, field, val)
    return req


def main():
    corpus_path = sys.argv[1] if len(sys.argv) > 1 else "corpus.json"
    corpus = json.load(open(corpus_path))

    rclpy.init()
    node = Node("corpus_runner")
    clients = {name: node.create_client(srv, path) for name, (srv, path, _) in ACTION_MAP.items()}
    for name, cli in clients.items():
        if not cli.wait_for_service(timeout_sec=5.0):
            print(f"FATAL: service for {name} not available", file=sys.stderr)
            sys.exit(1)

    results = []
    for entry in corpus:
        label = entry["label"]
        ok = True
        errors = []
        for action in entry["action_script"]:
            name = action["name"]
            args = action.get("args", [])
            if name not in ACTION_MAP:
                errors.append(f"unmapped action {name}")
                ok = False
                continue
            srv_type, path, fields = ACTION_MAP[name]
            req = fill_request(srv_type, fields, args)
            future = clients[name].call_async(req)
            rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
            if future.result() is None:
                errors.append(f"{name}{args} -> no response: {future.exception()}")
                ok = False
            elif not future.result().success:
                errors.append(f"{name}{args} -> fail: {future.result().message}")
                ok = False
        results.append({"label": label, "ok": ok, "errors": errors})

    n_ok = sum(1 for r in results if r["ok"])
    print(f"\n{n_ok}/{len(results)} entries executed with all actions succeeding")
    for r in results:
        if not r["ok"]:
            print(f"  FAILED: {r['label']}: {r['errors']}")

    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
