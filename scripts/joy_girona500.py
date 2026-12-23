#!/usr/bin/env python3
import math
import sys

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import Joy
from std_msgs.msg import Float64MultiArray

THRUSTER_TOPIC = "/girona500/controller/thruster_setpoints"
ODOM_TOPIC = "/girona500/odometry"
JOY_TOPIC = "/joy"

# Default EdgeTX AETR axis indices (verify with `ros2 topic echo /joy`)
AXIS_SWAY_ROLL = 0    # Ch1: Right Stick X
AXIS_SURGE_PITCH = 1  # Ch2: Right Stick Y
AXIS_HEAVE = 2        # Ch3: Left Stick Y (mid-stick = 0.0)
AXIS_YAW = 3          # Ch4: Left Stick X
AXIS_ROT_SHIFT = 4    # Ch5: > 0.5 shifts Right Stick from Surge/Sway to Pitch/Roll
AXIS_SPEED_RATE = 5   # Ch6: > 0.5 enables Fast mode (0.85); otherwise Precision (0.45)

# Flip any sign to -1.0 if a stick feels reversed
SIGN_SURGE = 1.0
SIGN_SWAY = 1.0
SIGN_HEAVE = -1.0     # Stick up -> Ascend (-Z in NED)
SIGN_YAW = 1.0
SIGN_PITCH = 1.0
SIGN_ROLL = 1.0

DEADZONE = 0.09
RATE_SLOW = 0.45
RATE_FAST = 0.85


def apply_deadzone(val: float, dz: float = DEADZONE) -> float:
    if abs(val) < dz:
        return 0.0
    scaled = (abs(val) - dz) / (1.0 - dz)
    return math.copysign(scaled, val)


def signed_sqrt(force: float) -> float:
    clamped = max(-1.0, min(1.0, float(force)))
    return math.copysign(math.sqrt(abs(clamped)), clamped)


def mix_6dof(surge, sway, heave, roll, pitch, yaw):
    """Map 6-DOF wrench to [SurgeP, SurgeS, Sway, HeaveBowP, HeaveBowS, HeaveStern]."""
    f_surge_p = surge + yaw
    f_surge_s = surge - yaw
    f_sway = sway
    f_bow_p = 0.5 * heave - roll - 0.5 * pitch
    f_bow_s = 0.5 * heave + roll - 0.5 * pitch
    f_stern = 1.0 * heave + 1.0 * pitch
    return [signed_sqrt(f) for f in (f_surge_p, f_surge_s, f_sway, f_bow_p, f_bow_s, f_stern)]


class RadioMasterMazeDriver(Node):
    def __init__(self):
        super().__init__("radiomaster_maze_driver")
        self.pub = self.create_publisher(Float64MultiArray, THRUSTER_TOPIC, 10)
        self.create_subscription(Joy, JOY_TOPIC, self.joy_cb, 10)
        self.create_subscription(Odometry, ODOM_TOPIC, self.odom_cb, 10)
        self.depth = None
        self.roll_deg = 0.0
        self.pitch_deg = 0.0
        self.get_logger().info(f"RadioMaster active on {JOY_TOPIC} -> {THRUSTER_TOPIC}")

    def odom_cb(self, msg: Odometry):
        self.depth = msg.pose.pose.position.z
        q = msg.pose.pose.orientation
        sinr = 2.0 * (q.w * q.x + q.y * q.z)
        cosr = 1.0 - 2.0 * (q.x * q.x + q.y * q.y)
        sinp = max(-1.0, min(1.0, 2.0 * (q.w * q.y - q.z * q.x)))
        self.roll_deg = math.degrees(math.atan2(sinr, cosr))
        self.pitch_deg = math.degrees(math.asin(sinp))

    def get_axis(self, axes, idx: int) -> float:
        return float(axes[idx]) if idx < len(axes) else 0.0

    def joy_cb(self, msg: Joy):
        fast = self.get_axis(msg.axes, AXIS_SPEED_RATE) > 0.5
        scale = RATE_FAST if fast else RATE_SLOW

        rx = apply_deadzone(self.get_axis(msg.axes, AXIS_SWAY_ROLL)) * scale
        ry = apply_deadzone(self.get_axis(msg.axes, AXIS_SURGE_PITCH)) * scale
        ly = apply_deadzone(self.get_axis(msg.axes, AXIS_HEAVE)) * scale
        lx = apply_deadzone(self.get_axis(msg.axes, AXIS_YAW)) * scale
        rot_mode = self.get_axis(msg.axes, AXIS_ROT_SHIFT) > 0.5

        if rot_mode:
            surge, sway = 0.0, 0.0
            pitch = ry * SIGN_PITCH
            roll = rx * SIGN_ROLL
            mode_str = "ROT "
        else:
            surge = ry * SIGN_SURGE
            sway = rx * SIGN_SWAY
            pitch, roll = 0.0, 0.0
            mode_str = "MOVE"

        heave = ly * SIGN_HEAVE
        yaw = lx * SIGN_YAW

        out = Float64MultiArray()
        out.data = mix_6dof(surge, sway, heave, roll, pitch, yaw)
        self.pub.publish(out)

        d_str = f"{self.depth:4.1f}m" if self.depth is not None else " --- "
        rate_str = "FAST" if fast else "SLOW"
        sys.stdout.write(
            f"\rDepth:{d_str} R:{self.roll_deg:+4.0f}° P:{self.pitch_deg:+4.0f}° | "
            f"{mode_str}/{rate_str} | Srg:{surge:+.2f} Swy:{sway:+.2f} Hve:{heave:+.2f} Yaw:{yaw:+.2f}  "
        )
        sys.stdout.flush()

    def stop(self):
        out = Float64MultiArray()
        out.data = [0.0] * 6
        self.pub.publish(out)


def main():
    rclpy.init()
    node = RadioMasterMazeDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        print("\nAll 6 thrusters zeroed. RadioMaster stopped.")
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
