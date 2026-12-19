from .misty_backend import MistyBackend


class PrintMistyBackend(MistyBackend):
    """Dry-run backend: logs what would be sent to the robot instead of
    sending it. No Misty hardware or Gazebo dependency needed — lets action
    scripts be exercised end-to-end without a physical robot or simulator,
    same role as nao_social's PrintNaoBackend."""

    def set_joint(self, name, position):
        print(f"  [misty:print] set_joint {name} -> {position:.3f}")
        return True

    def say(self, text):
        print(f"  [misty:print] say: {text}")

    def set_eyes(self, emotion):
        print(f"  [misty:print] set_eyes: {emotion}")
