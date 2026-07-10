#!/bin/bash

# 加载 ROS2 环境（根据你用的版本替换：humble / iron / rolling 等）
source /opt/ros/humble/setup.bash

# 加载当前脚本所在工作空间
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
source "${WS_DIR}/install/setup.bash"

# 启动 YOLO 节点
ros2 launch yolo_ros2_detection robocom.launch.py 2>&1 | grep -v "deprecated\|TwistStamped\|ackermann_steering_controller.*WARN"
