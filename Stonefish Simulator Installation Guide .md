# Stonefish Simulator Installation Guide (Ubuntu 24.04 + ROS 2 Jazzy)

Step-by-step setup guide to install the **Stonefish** underwater robotics simulator and **`stonefish_ros2`** on **Ubuntu 24.04 LTS**, along with the Quadpod ROV scenarios and control scripts in this repository.

---

## Prerequisites & System Requirements

| Requirement | Minimum / Recommended |
| :--- | :--- |
| **OS** | Ubuntu 24.04 LTS (Noble Numbat) |
| **ROS 2** | ROS 2 Jazzy Jalisco (`ros-jazzy-desktop`) — [Official Install Guide](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debians.html) |
| **CPU** | Modern multi-core processor (for real-time physics) |
| **GPU** | Dedicated GPU supporting **OpenGL 4.3 or higher** *(required for GUI mode)* |
| **RAM** | 8 GB minimum (16 GB recommended for compiling) |

Check your OpenGL version before starting:

```bash
glxinfo | grep "OpenGL version"
```

*(If `glxinfo` is missing, install it with `sudo apt install -y mesa-utils`.)*

---

## Repository Structure

```text
stonefish-girona500-ros2/
├── scenarios/
│   ├── girona500.scn          # Open-water Quadpod ROV scenario
│   └── underwater_maze.scn    # Closed-circuit underwater maze with sonar targets & headlights
├── scripts/
│   ├── install_stonefish.sh   # Automated Stonefish + stonefish_ros2 installer
│   ├── teleop_girona500.py    # Keyboard teleoperation node
│   └── joy_girona500.py       # RadioMaster / joystick ROS 2 control bridge
└── README.md
```

---

## Option 1: Automated Installation (Recommended)

Clone this repository and run the included installer script:

```bash
git clone [https://github.com/Khusal143/stonefish-girona500-ros2.git](https://github.com/Khusal143/stonefish-girona500-ros2.git) ~/stonefish-girona500-ros2
cd ~/stonefish-girona500-ros2
chmod +x scripts/install_stonefish.sh
./scripts/install_stonefish.sh
```

> **Note:** Make sure ROS 2 Jazzy and its build tools (`python3-colcon-common-extensions`, `python3-rosdep`) are installed before running the script. Once finished, run `source ~/ros2_ws/install/setup.bash`.

---

## Option 2: Manual Step-by-Step Installation

> **Important:** Clone the core `stonefish` C++ library **outside** your ROS 2 workspace (e.g., `~/stonefish`), and make sure `stonefish` and `stonefish_ros2` are on matching versions.

### Step 1: Install System & Build Dependencies

```bash
sudo apt update
sudo apt install -y \
  build-essential cmake git pkg-config mesa-utils \
  libglm-dev libsdl2-dev libfreetype6-dev \
  python3-colcon-common-extensions python3-rosdep
```

### Step 2: Clone, Build & Install Stonefish (C++ Library)

```bash
git clone [https://github.com/patrykcieslak/stonefish.git](https://github.com/patrykcieslak/stonefish.git) ~/stonefish
mkdir -p ~/stonefish/build
cd ~/stonefish/build
cmake -DCMAKE_BUILD_TYPE=Release ..
make -j"$(nproc)"
sudo make install
sudo ldconfig
```

*(If your machine has 8 GB RAM or freezes during compilation, use `make -j4` instead of `make -j"$(nproc)"`.)*

### Step 3: Clone & Build `stonefish_ros2`

```bash
mkdir -p ~/ros2_ws/src
git clone [https://github.com/patrykcieslak/stonefish_ros2.git](https://github.com/patrykcieslak/stonefish_ros2.git) ~/ros2_ws/src/stonefish_ros2

# Install ROS 2 package dependencies
sudo rosdep init 2>/dev/null || true
rosdep update
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y

# Clear any stale CMake cache and build with explicit Stonefish path
rm -rf ~/.cmake/packages/Stonefish build/stonefish_ros2 install/stonefish_ros2
source /opt/ros/jazzy/setup.bash
colcon build --packages-select stonefish_ros2 \
  --cmake-args -DStonefish_DIR=/usr/local/lib/cmake/Stonefish
```

### Step 4: Source the Workspace

Run this in every new terminal, or append both lines to `~/.bashrc`:

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
```

To add them permanently:

```bash
echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

### Step 5: Optional Packages (Camera/Sonar Viewer & Joystick)

Install these if you want to view the live camera/FLS sonar feeds or fly with a RadioMaster/USB controller:

```bash
sudo apt install -y ros-jazzy-rqt-image-view ros-jazzy-joy joystick
```

---

## Verify Installation & Quick Launch

1. **Launch the simulator** (clone this repo first if you used Option 2):

   ```bash
   cd ~/stonefish-girona500-ros2
   source /opt/ros/jazzy/setup.bash
   source ~/ros2_ws/install/setup.bash

   ros2 run stonefish_ros2 stonefish_simulator \
     ~/stonefish/Tests/Data \
     "$(pwd)/scenarios/underwater_maze.scn" \
     100.0 1280 720 medium
   ```

   *(Swap `underwater_maze.scn` for `girona500.scn` to launch the open-water scenario.)*

2. **Verify active ROS 2 topics** in a second terminal:

   ```bash
   ros2 topic list | grep girona500
   ```

   You should see topics for `/girona500/odometry`, `/girona500/controller/thruster_setpoints`, `/girona500/camera/...`, and `/girona500/fls/...`.

3. **Run controls (pick one):**

   * **Keyboard teleop:**
     ```bash
     python3 ~/stonefish-girona500-ros2/scripts/teleop_girona500.py
     ```
   * **RadioMaster (USB HID mode via top USB-C port):**
     ```bash
     # Terminal A
     ros2 run joy joy_node --ros-args -p device_id:=0 -p deadzone:=0.05
     # Terminal B
     python3 ~/stonefish-girona500-ros2/scripts/joy_girona500.py
     ```

4. **View live Camera & Sonar feeds:**

   ```bash
   ros2 run rqt_image_view rqt_image_view /girona500/camera/image_color &
   ros2 run rqt_image_view rqt_image_view /girona500/fls/display &
   ```

---

## Troubleshooting

| Issue | Fix |
| :--- | :--- |
| **`Could not find a package configuration file provided by "Stonefish"`** | Run `rm -rf ~/.cmake/packages/Stonefish` and rebuild with `--cmake-args -DStonefish_DIR=/usr/local/lib/cmake/Stonefish`. |
| **`error while loading shared libraries: libStonefish.so`** | Refresh the shared library cache with `sudo ldconfig`. |
| **Build errors in `stonefish_ros2`** | Ensure both `~/stonefish` and `~/ros2_ws/src/stonefish_ros2` are checked out to the **same release version/branch**, then rebuild both. |
| **Black window or OpenGL crash** | Confirm `glxinfo \| grep "OpenGL version"` is **4.3+**. On weak GPUs or virtual machines, change `medium` to `low` in the launch command (native GPU drivers are strongly recommended). |
| **SDL2 CMake trailing space error** | Open `/usr/lib/x86_64-linux-gnu/cmake/SDL2/sdl2-config.cmake` with `sudo` and remove any trailing space right after `-lSDL2`. |
| **Scenario XML parser error** | Inspect the parser log with `cat ~/.ros/log/stonefish_ros2_parser.log` to see the exact failing tag. |

### Clean Uninstall

If you need to wipe Stonefish completely before a fresh reinstall:

```bash
cd ~/stonefish/build && sudo xargs rm < install_manifest.txt
sudo rm -rf /usr/local/include/Stonefish /usr/local/lib/cmake/Stonefish /usr/local/share/Stonefish
rm -rf ~/.cmake/packages/Stonefish ~/stonefish/build
rm -rf ~/ros2_ws/build/stonefish_ros2 ~/ros2_ws/install/stonefish_ros2
sudo ldconfig
```

---

## References

* [Stonefish Simulator (GitHub)](https://github.com/patrykcieslak/stonefish)
* [Stonefish Documentation](https://stonefish.readthedocs.io/)
* [stonefish_ros2 (GitHub)](https://github.com/patrykcieslak/stonefish_ros2)
* [stonefish_ros2 Documentation](https://stonefish-ros2.readthedocs.io/)
