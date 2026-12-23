# Stonefish Simulator Installation (Ubuntu 24.04 + ROS 2 Jazzy)

## 1. Install Core Library Dependencies
Update your system and install the required OpenGL, SDL2, and Freetype libraries:

```bash
sudo apt update
sudo apt install -y build-essential cmake git libglm-dev libsdl2-dev libfreetype6-dev
```
*(Note: Ensure your GPU drivers are installed and support OpenGL 4.3 or higher.)*

## 2. Build and Install the Stonefish C++ Library
Clone the Stonefish repository outside your ROS 2 workspace, compile it, and install it system-wide:

```bash
cd ~
git clone https://github.com
cd stonefish
mkdir build && cd build
cmake -DCMAKE_BUILD_TYPE=Release ..
make -j\$(nproc)
sudo make install
```

## 3. Install the ROS 2 Wrapper (`stonefish_ros2`)
Clone the `stonefish_ros2` package into your ROS 2 workspace and build it with `colcon`:

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
git clone https://github.com
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
```

## 4. Source Your Workspace
Add the workspace setup script to your `.bashrc` so ROS 2 recognizes the package in new terminals:

```bash
echo "source ~/ros2_ws/install/setup.bash" >> ~/.bashrc
source ~/.bashrc
```
