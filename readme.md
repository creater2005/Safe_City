# ROS2 智能巡逻与目标检测工作空间

这是一个基于 ROS2 Humble 的仿真巡逻与视觉检测工作空间，包含车辆模型、Gazebo 仿真、循迹控制、Velodyne 雷达仿真以及 YOLO 目标检测节点。

## 功能概览

- 车辆模型与 Gazebo 地图仿真
- 摄像头图像订阅与实时检测
- 楼宇灾害检测：坍塌、火灾、有毒气体、电力故障
- 人群检测：医疗救助人群、普通救助人群
- 垃圾桶检测：厨余、可回收、有害、其他
- 巡逻启动、循迹控制与检测结果展示

## 目录结构

```text
.
├── model_v8/                         # YOLO ONNX/PT 模型
├── Result/                           # 检测结果图片输出目录
├── script/robocom.sh                 # 一键启动脚本
├── src/
│   ├── carlike_robot_description/    # 车辆模型、Gazebo world、RViz 配置
│   ├── track_line/                   # 循迹、控制、巡逻调度节点
│   ├── velodyne_simulator/           # Velodyne 雷达仿真相关包
│   └── yolo_ros2_detection/          # YOLO 检测与监控显示节点
└── test/                             # 本地模型测试脚本与结果图片（无用了）
```

## 环境要求

- Ubuntu 22.04
- ROS2 Humble
- Gazebo Classic
- Python 3.10
- 常用 ROS 依赖：`rclpy`、`sensor_msgs`、`cv_bridge`
- Python 依赖：`ultralytics`、`onnxruntime`、`opencv-python`、`numpy`、`Pillow`

## 构建

在工作空间根目录执行：

```bash
source /opt/ros/humble/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build
source install/setup.bash
```

如果工作空间不叫 `ros2_ws`，或者不在默认位置，可以在运行前指定：

```bash
export ROS2_WS="$(pwd)"
```

检测节点会优先使用 `ROS2_WS`，否则会自动从当前包位置向上查找工作空间根目录。

## 启动

一键启动完整仿真、检测和循迹流程：

```bash
./script/robocom.sh
```

也可以手动启动：

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch yolo_ros2_detection robocom.launch.py
```

单独启动检测节点：

```bash
ros2 launch yolo_ros2_detection detection_all_launch.py
```

单独启动 Gazebo 地图：

```bash
ros2 launch carlike_robot_description gazebo_map.launch.py
```

单独启动循迹节点：

```bash
ros2 launch track_line track_line.launch.py
```

## 主要话题

- `/building_yolo/image_raw`：楼宇检测输入图像
- `/people_yolo/image_raw`：人群检测输入图像
- `/trash_yolo/image_raw`：垃圾桶检测输入图像
- `/building_detection/image_result`：楼宇检测结果图像
- `/people_detection/image_result`：人群检测结果图像
- `/bin_detection/image_result`：垃圾桶检测结果图像
- `/building_detection/result_text`：楼宇检测文字结果
- `/people_detection/result_text`：人群检测文字结果
- `/bin_detection/result_text`：垃圾桶检测文字结果
- `/patrol_start`：巡逻开始信号
- `/task_finished`：巡逻完成信号

## 模型与输出

默认模型路径：

- `model_v8/building.onnx`
- `model_v8/people.onnx`
- `model_v8/bin.onnx`

检测图片输出：

- `Result/building/`
- `Result/people/`
- `Result/bin/`

每个检测节点启动时会清理对应输出目录，然后按帧保存检测结果图片。

## 本地测试

人群模型测试：

```bash
python3 test/yolo_test.py
```

测试脚本默认读取 `Result/people/frame_0001.jpg`，并把结果图保存到 `test/people_test_result.jpg`。

## 路径说明

项目代码不依赖固定用户名目录。运行时路径按下面顺序确定：

1. 使用环境变量 `ROS2_WS`
2. 从当前 Python 包路径向上查找包含 `src/` 和 `model_v8/` 的目录
3. 使用当前命令所在目录

因此移动工作空间后，重新构建并 source `install/setup.bash` 即可运行。
