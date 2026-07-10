from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # 1. 巡逻任务调度节点（第一个启动）
        Node(
            package="track_line",
            executable="patrol_task_scheduler_node",
            name="patrol_task_scheduler_node",
            output="screen",
        ),

        # 2. 车道检测节点
        Node(
            package="track_line",
            executable="lane_detection_node",
            name="lane_detection_node",
            output="screen",
        ),

        # 3. 阿克曼控制节点
        Node(
            package="track_line",
            executable="ackermann_controller_node",
            name="ackermann_controller_node",
            output="screen",
        ),
    ])
