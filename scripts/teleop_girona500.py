#!/usr/bin/env python3
import math
import select
import sys
import termios
import time
import tty

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

TOPIC = "/girona500/controller/thruster_setpoints"
ODOM_TOPIC = "/girona500/odometry"
PUBLISH_RATE_HZ = 20.0
HOLD_TIMEOUT = 0.65   # Set to None for latching cruise-control mode

HELP_TEXT = """
Quadpod ROV 6-DOF (6-Thruster) Teleop  ->  {topic}
------------------------------------------------------------------
  Translation (Left hand):          Rotation (Right hand):
    W / S  : Surge Fwd / Back         I / K  : Pitch Up / Down
    A / D  : Sway Left / Right        J / L  : Yaw Left / Right
    Q / E  : Heave Ascend / Dive      U / O  : Roll Left / Right

  V         : Flip Q/E vertical direction live
  + (=) / - : Adjust thrust scale (0.1 to 1.0)
  Space / X : Stop all thrusters
  Ctrl+C    : Zero thrusters and quit
------------------------------------------------------------------
""".format(topic=TOPIC)


def signed_sqrt(force: float) -> float:
    """Convert normalized desired force (-1..1) to quadratic thruster setpoint."""
    clamped = max(-1.0, min(1.0, float(force)))
    return math.copysign(math.sqrt(abs(clamped)), clamped)


def mix_6dof(surge, sway, heave, roll, pitch, yaw, heave_sign=1.0):
    """Map 6-DOF wrench to [SurgeP, SurgeS, Sway, HeaveBowP, HeaveBowS, HeaveStern]."""
    h = heave * heave_sign
    f_surge_p = surge + yaw
    f_surge_s = surge - yaw
    f_sway = sway
    # Force-balanced tripod (x_bow = +0.38, x_stern = -0.38)
    f_bow_p = 0.5 * h - roll - 0.5 * pitch
    f_bow_s = 0.5 * h + roll - 0.5 * pitch
    f_stern = 1.0 * h + 1.0 * pitch

    forces = [f_surge_p, f_surge_s, f_sway, f_bow_p, f_bow_s, f_stern]
    return [signed_sqrt(f) for f in forces]


class Quadpod6DofTeleop(Node):
    def __init__(self):
        super().__init__("quadpod_6dof_teleop")
        self.pub = self.create_publisher(Float64MultiArray, TOPIC, 10)
        self.create_subscription(Odometry, ODOM_TOPIC, self.odom_cb, 10)
        self.speed = 0.7
        self.heave_sign = 1.0
        self.depth = None
        self.roll_deg = 0.0
        self.pitch_deg = 0.0
        self.setpoints = [0.0] * 6
        self.last_cmd_time = time.monotonic()

    def odom_cb(self, msg: Odometry):
        self.depth = msg.pose.pose.position.z
        q = msg.pose.pose.orientation
        sinr = 2.0 * (q.w * q.x + q.y * q.z)
        cosr = 1.0 - 2.0 * (q.x * q.x + q.y * q.y)
        sinp = max(-1.0, min(1.0, 2.0 * (q.w * q.y - q.z * q.x)))
        self.roll_deg = math.degrees(math.atan2(sinr, cosr))
        self.pitch_deg = math.degrees(math.asin(sinp))

    def publish_setpoints(self, values=None):
        if values is not None:
            self.setpoints = [float(v) for v in values]
        msg = Float64MultiArray()
        msg.data = self.setpoints
        self.pub.publish(msg)

    def handle_key(self, raw_key: str):
        key = raw_key.lower()
        s = self.speed

        dof_map = {
            "w": ( s, 0, 0, 0, 0, 0),
            "s": (-s, 0, 0, 0, 0, 0),
            "a": (0, -s, 0, 0, 0, 0),
            "d": (0,  s, 0, 0, 0, 0),
            "q": (0, 0, -s, 0, 0, 0),
            "e": (0, 0,  s, 0, 0, 0),
            "u": (0, 0, 0, -s, 0, 0),
            "o": (0, 0, 0,  s, 0, 0),
            "i": (0, 0, 0, 0,  s, 0),
            "k": (0, 0, 0, 0, -s, 0),
            "j": (0, 0, 0, 0, 0, -s),
            "l": (0, 0, 0, 0, 0,  s),
        }

        if key in dof_map:
            self.setpoints = mix_6dof(*dof_map[key], heave_sign=self.heave_sign)
            self.last_cmd_time = time.monotonic()
        elif key == "v":
            self.heave_sign *= -1.0
        elif key in (" ", "x"):
            self.setpoints = [0.0] * 6
            self.last_cmd_time = time.monotonic()
        elif key in ("+", "="):
            self.speed = min(1.0, round(self.speed + 0.1, 2))
        elif key in ("-", "_"):
            self.speed = max(0.1, round(self.speed - 0.1, 2))

    def print_status(self):
        d_str = f"{self.depth:5.2f}m" if self.depth is not None else "  --- "
        sys.stdout.write(
            f"\rDepth:{d_str} | Roll:{self.roll_deg:+5.1f}° Pitch:{self.pitch_deg:+5.1f}° | "
            f"Spd:{self.speed:.1f} HSign:{self.heave_sign:+.0f}   "
        )
        sys.stdout.flush()


def read_latest_key(timeout: float):
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if not ready:
        return None
    key = sys.stdin.read(1)
    while select.select([sys.stdin], [], [], 0.0)[0]:
        key = sys.stdin.read(1)
    return key


def main():
    rclpy.init()
    node = Quadpod6DofTeleop()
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
            elif HOLD_TIMEOUT is not None and any(v != 0.0 for v in node.setpoints):
                if (time.monotonic() - node.last_cmd_time) > HOLD_TIMEOUT:
                    node.setpoints = [0.0] * 6

            node.publish_setpoints()
            node.print_status()
            rclpy.spin_once(node, timeout_sec=0.0)

    except KeyboardInterrupt:
        pass
    finally:
        node.publish_setpoints([0.0] * 6)
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        print("\nAll 6 thrusters zeroed. Teleop stopped.")
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
