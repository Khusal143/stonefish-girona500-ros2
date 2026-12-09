#!/usr/bin/env python3
import select
import sys
import termios
import time
import tty

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

TOPIC = "/girona500/controller/thruster_setpoints"
PUBLISH_RATE_HZ = 20.0
HOLD_TIMEOUT = 0.65   # Auto-stop after key release (set to None for cruise-control mode)
HEAVE_SIGN = 1.0      # Flip to -1.0 if Q (ascend) and E (dive) act reversed

HELP_TEXT = """
Girona500 4-Thruster Teleop  ->  {topic}
----------------------------------------------------------
  W / S       : Surge Forward / Backward
  A / D       : Yaw Left / Right
  Q / E       : Ascend / Dive
  + (=) / -   : Increase / Decrease thrust (0.1 to 1.0)
  Space / X   : Emergency Stop (zero all thrusters)
  Ctrl+C      : Stop thrusters and quit
----------------------------------------------------------
""".format(topic=TOPIC)


class GironaTeleop(Node):
    def __init__(self):
        super().__init__("girona500_teleop")
        self.pub = self.create_publisher(Float64MultiArray, TOPIC, 10)
        self.speed = 0.5
        # [Surge_Port, Surge_Starboard, Heave_Stern, Heave_Bow]
        self.setpoints = [0.0, 0.0, 0.0, 0.0]
        self.last_cmd_time = time.monotonic()

    def publish_setpoints(self, values=None):
        if values is not None:
            self.setpoints = [float(v) for v in values]
        msg = Float64MultiArray()
        msg.data = self.setpoints
        self.pub.publish(msg)

    def handle_key(self, raw_key: str):
        key = raw_key.lower()
        s = self.speed

        if key == "w":
            self.setpoints = [s, s, 0.0, 0.0]
        elif key == "s":
            self.setpoints = [-s, -s, 0.0, 0.0]
        elif key == "a":
            self.setpoints = [-s, s, 0.0, 0.0]
        elif key == "d":
            self.setpoints = [s, -s, 0.0, 0.0]
        elif key == "q":
            # In NED, negative heave pushes upward (-Z)
            self.setpoints = [0.0, 0.0, -s * HEAVE_SIGN, -s * HEAVE_SIGN]
        elif key == "e":
            # In NED, positive heave pushes downward (+Z)
            self.setpoints = [0.0, 0.0, s * HEAVE_SIGN, s * HEAVE_SIGN]
        elif key in (" ", "x"):
            self.setpoints = [0.0, 0.0, 0.0, 0.0]
        elif key in ("+", "="):
            self.speed = min(1.0, round(self.speed + 0.1, 2))
            return
        elif key in ("-", "_"):
            self.speed = max(0.1, round(self.speed - 0.1, 2))
            return
        else:
            return

        self.last_cmd_time = time.monotonic()

    def print_status(self):
        sp, ss, hs, hb = self.setpoints
        sys.stdout.write(
            f"\rSpeed: {self.speed:.1f} | "
            f"Port: {sp:+.2f}  Stbd: {ss:+.2f}  Stern: {hs:+.2f}  Bow: {hb:+.2f}   "
        )
        sys.stdout.flush()


def read_latest_key(timeout: float):
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if not ready:
        return None
    key = sys.stdin.read(1)
    # Drain queued OS key-repeat bytes so releasing a key stops promptly
    while select.select([sys.stdin], [], [], 0.0)[0]:
        key = sys.stdin.read(1)
    return key


def main():
    rclpy.init()
    node = GironaTeleop()
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    period = 1.0 / PUBLISH_RATE_HZ

    print(HELP_TEXT)

    try:
        tty.setcbreak(fd)
        node.print_status()

        while rclpy.ok():
            key = read_latest_key(period)
            if key is not None:
                node.handle_key(key)
            elif HOLD_TIMEOUT is not None and any(self_v != 0.0 for self_v in node.setpoints):
                if (time.monotonic() - node.last_cmd_time) > HOLD_TIMEOUT:
                    node.setpoints = [0.0, 0.0, 0.0, 0.0]

            node.publish_setpoints()
            node.print_status()
            rclpy.spin_once(node, timeout_sec=0.0)

    except KeyboardInterrupt:
        pass
    finally:
        # Always zero thrusters and restore terminal before exiting
        node.publish_setpoints([0.0, 0.0, 0.0, 0.0])
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        print("\nThrusters zeroed. Teleop stopped.")
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
