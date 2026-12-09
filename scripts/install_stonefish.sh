#!/usr/bin/env bash
set -e

echo "[1/4] Installing build tools and Stonefish dependencies..."
sudo apt update
sudo apt install -y build-essential cmake git pkg-config mesa-utils \
                    libglm-dev libsdl2-dev libfreetype6-dev

echo "[2/4] Cloning, building, and installing Stonefish 1.6..."
if [ ! -d "$HOME/stonefish" ]; then
    git clone https://github.com/patrykcieslak/stonefish.git "$HOME/stonefish"
fi
mkdir -p "$HOME/stonefish/build"
cd "$HOME/stonefish/build"
cmake ..
make -j"$(nproc)"
sudo make install
sudo ldconfig

echo "[3/4] Cloning stonefish_ros2 and installing ROS 2 dependencies..."
mkdir -p "$HOME/ros2_ws/src"
if [ ! -d "$HOME/ros2_ws/src/stonefish_ros2" ]; then
    git clone https://github.com/patrykcieslak/stonefish_ros2.git "$HOME/ros2_ws/src/stonefish_ros2"
fi
sudo rosdep init 2>/dev/null || true
rosdep update
cd "$HOME/ros2_ws"
rosdep install --from-paths src --ignore-src -r -y

echo "[4/4] Building stonefish_ros2..."
rm -rf "$HOME/.cmake/packages/Stonefish" \
       "$HOME/ros2_ws/build/stonefish_ros2" \
       "$HOME/ros2_ws/install/stonefish_ros2"
source /opt/ros/jazzy/setup.bash
colcon build --packages-select stonefish_ros2 \
             --cmake-args -DStonefish_DIR=/usr/local/lib/cmake/Stonefish

echo "Installation complete. Run: source ~/ros2_ws/install/setup.bash"
