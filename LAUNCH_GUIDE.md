# Quadpod ROV — Launch & Controls Guide

Quick-reference guide for launching all **Stonefish** simulation worlds, **ROS 2 Jazzy** joystick/keyboard controllers, live camera & sonar viewers, and diagnostic commands for the **Quadpod ROV**.

> **Prerequisite:** Complete the installation steps in the main installation guide (`README.md`) first.  
> **Always source ROS 2** in every new terminal (unless already added to `~/.bashrc`):
> ```bash
> source /opt/ros/jazzy/setup.bash
> source ~/ros2_ws/install/setup.bash
> ```

---

## Quick-Start (3-Terminal Launch)

For a full underwater maze run with your **RadioMaster** controller and live sensor feeds:

1. **Terminal 1 — Simulator:**
   ```bash
   source /opt/ros/jazzy/setup.bash && source ~/ros2_ws/install/setup.bash
   ros2 run stonefish_ros2 stonefish_simulator \
     ~/stonefish/Tests/Data \
     ~/stonefish-girona500-ros2/scenarios/underwater_maze.scn \
     100.0 1280 720 medium
   ```
2. **Terminal 2 — ROS 2 Joystick Driver:**
   ```bash
   source /opt/ros/jazzy/setup.bash
   ros2 run joy joy_node --ros-args -p device_id:=0 -p deadzone:=0.05
   ```
3. **Terminal 3 — Quadpod RadioMaster Bridge:**
   ```bash
   source /opt/ros/jazzy/setup.bash
   python3 ~/stonefish-girona500-ros2/scripts/joy_girona500.py
   ```

*(Swap Terminals 2 & 3 for `python3 ~/stonefish-girona500-ros2/scripts/teleop_girona500.py` if flying by keyboard.)*

---

## 1. Simulation Environments

### A. Underwater Maze (Full Demo — Headlights + Sonar Targets)
Closed-circuit S-maze with seabed road, dual 5600 K LED spotlights, front RGB camera, FLS sonar, and 7 acoustic/visual obstacles:

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run stonefish_ros2 stonefish_simulator \
  ~/stonefish/Tests/Data \
  ~/stonefish-girona500-ros2/scenarios/underwater_maze.scn \
  100.0 1280 720 medium
```

### B. Open-Water Test World (`girona500.scn`)
Bright daytime open ocean with the 4-pipe Quadpod ROV, camera, FLS sonar, and two static test targets (`TargetPillar` and `TargetCrate`):

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run stonefish_ros2 stonefish_simulator \
  ~/stonefish/Tests/Data \
  ~/stonefish-girona500-ros2/scenarios/girona500.scn \
  100.0 1280 720 medium
```

### C. Empty Ocean (Environment Only — No ROV)
Minimal ocean and sandy seabed without any robot *(requires `scenarios/empty_ocean.scn`)*:

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run stonefish_ros2 stonefish_simulator \
  ~/stonefish/Tests/Data \
  ~/stonefish-girona500-ros2/scenarios/empty_ocean.scn \
  100.0 1280 720 medium
```

### D. Headless / No-GPU Mode (Physics Only)
Run without opening a rendering window (useful for lightweight testing):

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run stonefish_ros2 stonefish_simulator_nogpu \
  ~/stonefish/Tests/Data \
  ~/stonefish-girona500-ros2/scenarios/underwater_maze.scn \
  100.0
```

### Simulator Launch Arguments

| Argument | Example Value | Description |
| :--- | :--- | :--- |
| `data_path` | `~/stonefish/Tests/Data` | Directory containing Stonefish meshes (`.obj`) |
| `description_path` | `.../underwater_maze.scn` | Path to the XML scenario file |
| `rate` | `100.0` | Physics simulation rate in Hz |
| `width` `height` | `1280 720` | Simulator window resolution in pixels |
| `rendering_quality` | `medium` | Graphics preset: `low`, `medium`, or `high` |

---

## 2. RadioMaster / USB Joystick Controls

### Hardware Prep
1. Power on the RadioMaster (Pocket, Boxer, TX16S, Zorro, etc.) and select a **SIM / ROV** model with **Internal RF** and **External RF** set to **OFF**.
2. Confirm in **MDL → MIXES** that `CH1`–`CH4` are mapped (`CH1` = Ail, `CH2` = Ele, `CH3` = Thr, `CH4` = Rud at `100%`).
3. Plug a USB-C **data cable** into the **top USB-C port** (bottom port is charging-only) and choose **USB Joystick (HID)**.

### Verify Detected Joystick
```bash
ls -l /dev/input/js*
source /opt/ros/jazzy/setup.bash
ros2 run joy joy_enumerate_devices
```

### Launch Driver & ROV Bridge
Run these in **two separate terminals** so you can monitor status and errors:

**Terminal A — Start `joy_node`:**
```bash
source /opt/ros/jazzy/setup.bash
ros2 run joy joy_node --ros-args -p device_id:=0 -p deadzone:=0.05
```
*(If multiple controllers are plugged in, switch `device_id` to `1` or select by name using `-p device_name:="<name>"`. Default `autorepeat_rate` is `20.0` Hz.)*

**Terminal B — Start `joy_girona500.py`:**
```bash
source /opt/ros/jazzy/setup.bash
python3 ~/stonefish-girona500-ros2/scripts/joy_girona500.py
```

### Default Stick & Switch Mapping (Mode 2, EdgeTX AETR)

| Control | Normal Mode (`MOVE`) | Ch5 Active (`ROT`) |
| :--- | :--- | :--- |
| **Right Stick Up / Down** (`axes[1]`) | Surge Forward / Back | Pitch Nose Up / Down |
| **Right Stick Left / Right** (`axes[0]`) | Sway Left / Right | Roll Left / Right |
| **Left Stick Up / Down** (`axes[2]`) | Heave Ascend / Dive | Heave Ascend / Dive |
| **Left Stick Left / Right** (`axes[3]`) | Yaw Left / Right | Yaw Left / Right |
| **Ch5 Switch** (`axes[4] > 0.5`) | Toggles Right Stick between `MOVE` and `ROT` | — |
| **Ch6 Switch** (`axes[5] > 0.5`) | `FAST` (`0.85`) when active; `SLOW` (`0.45`) otherwise | — |

*(For a standard **Xbox / gamepad** controller, you can also run `ros2 run joy joy_node` or `ros2 run joy game_controller_node`, inspect live stick indices with `ros2 topic echo /joy`, and update the `AXIS_*` constants at the top of `scripts/joy_girona500.py` if any axis is swapped.)*

---

## 3. Keyboard Teleop Controls

If you are not using a joystick, run:

```bash
source /opt/ros/jazzy/setup.bash
python3 ~/stonefish-girona500-ros2/scripts/teleop_girona500.py
```

### Key Mapping

| Key | Action | Key | Action |
| :--- | :--- | :--- | :--- |
| `W` / `S` | Surge Forward / Back | `I` / `K` | Pitch Nose Up / Down |
| `A` / `D` | Sway Left / Right | `J` / `L` | Yaw Left / Right |
| `Q` / `E` | Heave Ascend / Dive | `U` / `O` | Roll Left / Right |
| `V` | Flip `Q` / `E` vertical direction live | `+` (`=`) / `-` | Increase / decrease thrust scale |
| `Space` / `X` | Stop all thrusters | `Ctrl+C` | Zero thrusters and quit |

---

## 4. Camera & FLS Sonar Live Viewers

Install the viewer once if needed:
```bash
sudo apt install -y ros-jazzy-rqt-image-view
```

Open both live feeds (in a new terminal while Stonefish is running):
```bash
source /opt/ros/jazzy/setup.bash
ros2 run rqt_image_view rqt_image_view /girona500/camera/image_color &
ros2 run rqt_image_view rqt_image_view /girona500/fls/display &
```

---

## 5. Verification & Troubleshooting Commands

### Check Active ROS 2 Topics & Nodes
```bash
ros2 topic list | grep girona500
ros2 topic info /girona500/controller/thruster_setpoints
ros2 topic echo /girona500/controller/thruster_states --once
ros2 topic echo /girona500/odometry --once
ros2 topic echo /joy
```
*(When the simulator and a controller are both running properly, `thruster_setpoints` should show `Publisher count: 1` and `Subscription count: 1`.)*

### Toggle Ocean Currents (Optional Services)
```bash
ros2 service call /stonefish_simulator/enable_currents std_srvs/srv/Trigger
ros2 service call /stonefish_simulator/disable_currents std_srvs/srv/Trigger
```

### Fix Common Joystick & Launch Issues
| Issue | Command / Fix |
| :--- | :--- |
| **`/dev/input/js0` not listed** | `sudo modprobe joydev && ls -l /dev/input/js*` (and confirm top USB-C port + data cable) |
| **Permission denied on joystick** | `sudo usermod -aG input $USER && newgrp input` |
| **Scenario XML parser error** | `cat ~/.ros/log/stonefish_ros2_parser.log` |
| **Check OpenGL version (4.3+ needed)** | `glxinfo \| grep "OpenGL version"` |
