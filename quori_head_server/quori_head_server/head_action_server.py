import time
import rclpy
from rclpy.action import ActionServer
from rclpy.node import Node
from std_msgs.msg import Float64
from quori_head_interfaces.action import HeadMove

DIRECTIONS = {
    'up':              {'pan': 0.0,   'tilt': -0.6},
    'down':            {'pan': 0.0,   'tilt': 0.6},
    'upper_right':     {'pan': 0.7,   'tilt': -0.6},
    'upper_left':      {'pan': -0.7,  'tilt': -0.6},
    'right':           {'pan': 0.7,   'tilt': 0.0},
    'left':            {'pan': -0.7,  'tilt': 0.0},
    'down_right':      {'pan': 0.7,   'tilt': 0.6},
    'down_left':       {'pan': -0.7,  'tilt': 0.6},
    'center':          {'pan': 0.0,   'tilt': 0.0},
}


class HeadMoveActionServer(Node):

    def __init__(self):
        super().__init__('head_move_action_server')
        self._pan_pub = self.create_publisher(Float64, '/sim/pan_joint_pos_cmd', 10)
        self._tilt_pub = self.create_publisher(Float64, '/sim/tilt_joint_pos_cmd', 10)

        self._current_pan = 0.0
        self._current_tilt = 0.0

        self._action_server = ActionServer(
            self, HeadMove, 'head_move', self.execute_callback)

    def execute_callback(self, goal_handle):
        direction = goal_handle.request.direction.lower().replace(' ', '_')

        if direction not in DIRECTIONS:
            goal_handle.abort()
            result = HeadMove.Result()
            result.success = False
            result.message = f'Unknown direction: {direction}'
            return result

        target = DIRECTIONS[direction]
        pan_start = self._current_pan
        tilt_start = self._current_tilt
        pan_target = target['pan']
        tilt_target = target['tilt']

        feedback = HeadMove.Feedback()
        steps = 50
        delay = 0.02

        for i in range(1, steps + 1):
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                result = HeadMove.Result()
                result.success = False
                result.message = 'Cancelled'
                return result

            t = i / steps
            smooth = t * t * (3 - 2 * t)

            pan = Float64()
            pan.data = pan_start + (pan_target - pan_start) * smooth
            self._pan_pub.publish(pan)

            tilt = Float64()
            tilt.data = tilt_start + (tilt_target - tilt_start) * smooth
            self._tilt_pub.publish(tilt)

            feedback.progress = float(t)
            goal_handle.publish_feedback(feedback)
            time.sleep(delay)

        self._current_pan = pan_target
        self._current_tilt = tilt_target

        goal_handle.succeed()
        result = HeadMove.Result()
        result.success = True
        result.message = f'Moved head to {direction}'
        return result


def main(args=None):
    rclpy.init(args=args)
    node = HeadMoveActionServer()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
