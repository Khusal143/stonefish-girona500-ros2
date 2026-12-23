# Stonefish Girona500 ROS 2 Simulation

Clean Ubuntu 24.04 + ROS 2 Jazzy setup for the Stonefish 1.6 underwater simulator, featuring a 4-thruster Girona500 scenario and terminal keyboard teleop.

## 1. Install Stonefish & stonefish_ros2
```bash
./scripts/install_stonefish.sh
```

## 2. Launch the Simulation
```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run stonefish_ros2 stonefish_simulator \
  ~/stonefish/Tests/Data \
  "$(pwd)/scenarios/girona500.scn" \
  100.0 1280 720 medium
```

## 3. Drive with Keyboard Teleop
In a second terminal:
```bash
source /opt/ros/jazzy/setup.bash
python3 scripts/teleop_girona500.py
```
Controls: `W`/`S` (surge), `A`/`D` (yaw), `Q`/`E` (ascend/dive), `+`/`-` (thrust), `Space` (stop).
