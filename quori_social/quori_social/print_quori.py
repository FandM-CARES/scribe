from .quori_backend import QuoriBackend


class PrintQuoriBackend(QuoriBackend):
    """Dry-run backend: logs what would be sent to the robot instead of
    sending it. No Quori hardware or Gazebo dependency needed -- same role
    as misty_social's and nao_social's print backends."""

    def set_joint(self, name, position):
        print(f"  [quori:print] set_joint {name} -> {position:.3f}")
        return True

    def say(self, text):
        print(f"  [quori:print] say: {text}")

    def set_eyes(self, emotion):
        print(f"  [quori:print] set_eyes: {emotion}")
