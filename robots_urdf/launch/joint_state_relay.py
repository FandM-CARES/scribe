#!/usr/bin/env python3
import math
import time
import rclpy
from rclpy.node import Node as RosNode
from sensor_msgs.msg import JointState
from gz.msgs10 import double_pb2, model_pb2
from gz.transport13 import Node as GzNode

JOINT_TOPICS = {
    'head_yaw_joint': '/model/misty/head_yaw_joint/cmd',
    'head_pitch_joint': '/model/misty/head_pitch_joint/cmd',
    'head_roll_joint': '/model/misty/head_roll_joint/cmd',
    'left_arm_joint': '/model/misty/left_arm_joint/cmd',
    'right_arm_joint': '/model/misty/right_arm_joint/cmd',
}

P_GAIN = 3.0
MAX_VEL = 2.0
TIMEOUT = 0.5
DEADBAND = 0.02

class JointStateRelay(RosNode):
    def __init__(self):
        super().__init__('joint_state_relay')
        self.target = {}
        self.current = {}
        self.last_cmd_time = 0.0

        self.gz_node = GzNode()
        self.gz_pubs = {}
        for jname, topic in JOINT_TOPICS.items():
            self.gz_pubs[jname] = self.gz_node.advertise(topic, double_pb2.Double)

        self.gz_node.subscribe(
            model_pb2.Model, '/world/default/model/misty/joint_state', self.jointstate_cb)

        self.sub = self.create_subscription(
            JointState, '/joint_states', self.ros_jointstate_cb, 10)

        self.timer = self.create_timer(0.02, self.control_loop)
        self.get_logger().info('Relay started')

    def jointstate_cb(self, msg):
        for joint in msg.joint:
            if joint.name in JOINT_TOPICS and joint.HasField('axis1'):
                self.current[joint.name] = joint.axis1.position

    def ros_jointstate_cb(self, msg):
        now = time.time()
        for name, pos in zip(msg.name, msg.position):
            if name in JOINT_TOPICS:
                self.target[name] = pos
        self.last_cmd_time = now

    def control_loop(self):
        if time.time() - self.last_cmd_time > TIMEOUT:
            self.target.clear()
        for jname, topic in JOINT_TOPICS.items():
            target = self.target.get(jname)
            if target is None:
                continue
            current = self.current.get(jname, 0.0)
            error = target - current
            error = math.atan2(math.sin(error), math.cos(error))
            if abs(error) < DEADBAND:
                continue
            vel = max(-MAX_VEL, min(MAX_VEL, error * P_GAIN))
            cmd = double_pb2.Double()
            cmd.data = vel
            self.gz_pubs[jname].publish(cmd)

def main():
    rclpy.init()
    node = JointStateRelay()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
