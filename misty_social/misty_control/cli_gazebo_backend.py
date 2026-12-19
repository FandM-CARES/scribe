import subprocess

from .misty_backend import MistyBackend


def _gz_topic(topic, msg_type, data):
    cmd = ["gz", "topic", "-t", topic, "-m", msg_type, "-p", data]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
    if result.returncode != 0:
        print(f"  [err] {result.stderr.strip()}")
    return result.returncode == 0


JOINT_TOPIC = "/model/misty/joint/{}/0/cmd_pos"


class CliGazeboBackend(MistyBackend):

    def set_joint(self, name, position):
        topic = JOINT_TOPIC.format(name)
        ok = _gz_topic(topic, "gz.msgs.Double", f"data: {position}")
        if ok:
            print(f"  {name} -> {position}")
        return ok

    def say(self, text):
        print(f"  [Misty]: {text}")

    def set_eyes(self, emotion):
        print(f"  [Misty eyes]: {emotion}")
