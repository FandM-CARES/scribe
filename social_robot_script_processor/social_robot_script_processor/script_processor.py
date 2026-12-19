#!/usr/bin/env python3
import json
import sys
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger
from social_robot_interfaces.srv import (
    Say, LookInDirection, PointAt, TiltHead, SetEyes, Pause, SetJoint,
)

NS = "/social_robot"

ACTION_MAP = {
    "SayText":          (Say,            f"{NS}/say",        {"text": 0}),
    "LookInDirection":  (LookInDirection, f"{NS}/look",       {"direction": 0}),
    "PointAt":          (PointAt,         f"{NS}/point",      {"direction": 0, "arm": 1}),
    "TiltHead":         (TiltHead,        f"{NS}/tilt",       {"direction": 0, "amount": 1}),
    "SetEyes":          (SetEyes,         f"{NS}/set_eyes",   {"emotion": 0}),
    "Pause":            (Pause,           f"{NS}/pause",      {"milliseconds": 0}),
    "SetJoint":         (SetJoint,        f"{NS}/set_joint",  {"joint": 0, "position": 1}),
    "Home":             (Trigger,         f"{NS}/home",       {}),
}

INT_TYPES = {"int8", "int16", "int32", "int64", "uint8", "uint16", "uint32", "uint64", "byte"}
FLOAT_TYPES = {"float32", "float64"}


def _fill_request(srv_type, fields, args):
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
    return req


def run_script(node, path):
    with open(path) as f:
        script = json.load(f)

    actions = script.get("actionList", [])
    if not actions:
        print("No actionList found in script", file=sys.stderr)
        return False

    clients = {}
    for action in actions:
        name = action["name"]
        if name in clients:
            continue
        if name not in ACTION_MAP:
            print(f"No mapping for action: {name}", file=sys.stderr)
            return False
        srv_type, service_name, _ = ACTION_MAP[name]
        clients[name] = node.create_client(srv_type, service_name)

    for action in actions:
        name = action["name"]
        args = action.get("args", [])
        srv_type, service_name, fields = ACTION_MAP[name]
        cli = clients[name]

        if not cli.wait_for_service(timeout_sec=3.0):
            print(f"Service {service_name} not available", file=sys.stderr)
            return False

        req = _fill_request(srv_type, fields, args)
        future = cli.call_async(req)
        rclpy.spin_until_future_complete(node, future, timeout_sec=10.0)

        if future.result() is not None:
            res = future.result()
            status = f"ok ({res.message})" if res.success else f"fail: {res.message}"
            print(f"  {name} {args} -> {status}")
        else:
            print(f"  {name} {args} -> error: {future.exception()}", file=sys.stderr)
            return False

        if name != "Pause":
            time.sleep(0.15)

    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: script_processor <script.json>", file=sys.stderr)
        sys.exit(1)

    rclpy.init()
    node = Node("script_processor")
    ok = run_script(node, sys.argv[1])
    node.destroy_node()
    rclpy.shutdown()
    sys.exit(0 if ok else 1)


def run_action_main():
    if len(sys.argv) < 2:
        print("Usage: run_action <ActionName> [arg1 arg2 ...]", file=sys.stderr)
        print("Actions: " + ", ".join(ACTION_MAP.keys()), file=sys.stderr)
        sys.exit(1)

    name = sys.argv[1]
    args = sys.argv[2:]

    if name not in ACTION_MAP:
        print(f"Unknown action: {name}", file=sys.stderr)
        sys.exit(1)

    rclpy.init()
    node = Node("run_action")
    srv_type, service_name, fields = ACTION_MAP[name]
    cli = node.create_client(srv_type, service_name)

    if not cli.wait_for_service(timeout_sec=3.0):
        print(f"Service {service_name} not available", file=sys.stderr)
        node.destroy_node()
        rclpy.shutdown()
        sys.exit(1)

    req = _fill_request(srv_type, fields, args)
    future = cli.call_async(req)
    rclpy.spin_until_future_complete(node, future, timeout_sec=10.0)

    if future.result() is not None:
        res = future.result()
        status = f"ok ({res.message})" if res.success else f"fail: {res.message}"
        print(f"  {name} {args} -> {status}")
    else:
        print(f"  {name} {args} -> error: {future.exception()}", file=sys.stderr)

    node.destroy_node()
    rclpy.shutdown()
    sys.exit(0)


class ScriptListener(Node):

    def __init__(self):
        super().__init__("script_listener")
        topic = self.declare_parameter("topic", "~/run_script").value
        self._svc_clients = {}
        self.create_subscription(String, topic, self._cb, 10)
        self.get_logger().info(f"listening on {topic}")

    def _get_client(self, name):
        if name not in self._svc_clients:
            if name not in ACTION_MAP:
                self.get_logger().warn(f"unknown action: {name}")
                return None
            srv_type, service_name, _ = ACTION_MAP[name]
            self._svc_clients[name] = self.create_client(srv_type, service_name)
        return self._svc_clients.get(name)

    def _cb(self, msg: String):
        try:
            data = json.loads(msg.data)
        except json.JSONDecodeError as e:
            self.get_logger().warn(f"invalid JSON: {e}")
            return
        actions = data if isinstance(data, list) else data.get("actionList", [])
        if not actions:
            self.get_logger().warn("no actionList in message")
            return
        import threading
        threading.Thread(target=self._execute, args=(actions,), daemon=True).start()

    def _execute(self, actions: list):
        for action in actions:
            name = action["name"]
            args = action.get("args", [])
            cli = self._get_client(name)
            if cli is None:
                continue
            srv_type, service_name, fields = ACTION_MAP[name]
            if not cli.wait_for_service(timeout_sec=3.0):
                self.get_logger().warn(f"service not available: {service_name}")
                continue
            req = _fill_request(srv_type, fields, args)
            future = cli.call_async(req)
            rclpy.spin_until_future_complete(self, future, timeout_sec=10.0)
            if future.result() is not None:
                res = future.result()
                self.get_logger().info(f"{name} {args} -> {'ok' if res.success else 'fail'}")
            else:
                self.get_logger().warn(f"{name} -> error: {future.exception()}")
            if name != "Pause":
                time.sleep(0.15)


def listener_main():
    rclpy.init()
    node = ScriptListener()
    executor = rclpy.executors.MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        executor.remove_node(node)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
