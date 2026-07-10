from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():

    # ===================== 你只需要改这里 =====================
    # 第一个要启动的 launch（来自 第一个包）
    PKG1 = "carlike_robot_description"
    LAUNCH1 = "gazebo_map.launch.py"

    # 第二个要启动的 launch（来自 第二个包）
    PKG2 = "yolo_ros2_detection"
    LAUNCH2 = "detection_all_launch.py"

    # 第三个要启动的 launch（新增）
    PKG3 = "track_line"
    LAUNCH3 = "track_line.launch.py"
    # ==========================================================

    # 先启动：PKG1 / LAUNCH1
    first_launch = IncludeLaunchDescription(
        PathJoinSubstitution([
            FindPackageShare(PKG1),
            "launch",
            LAUNCH1
        ])
    )

    # 后启动：PKG2 / LAUNCH2
    second_launch = IncludeLaunchDescription(
        PathJoinSubstitution([
            FindPackageShare(PKG2),
            "launch",
            LAUNCH2
        ])
    )

    # 最后启动：PKG3 / LAUNCH3（新增）
    third_launch = IncludeLaunchDescription(
        PathJoinSubstitution([
            FindPackageShare(PKG3),
            "launch",
            LAUNCH3
        ])
    )

    # 按顺序：先1 → 再2 → 最后3
    return LaunchDescription([
        first_launch,
        second_launch,
        third_launch,
    ])
