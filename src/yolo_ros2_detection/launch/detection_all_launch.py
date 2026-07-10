from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # 楼宇灾害检测
        Node(
            package="yolo_ros2_detection",
            executable="building_disaster_node",
            name="building_disaster_detection_node",
            output="screen",
        ),

        # 垃圾桶检测
        Node(
            package="yolo_ros2_detection",
            executable="bin_detect_node",
            name="trash_can_detection_node",
            output="screen",
        ),

        # 人群识别
        Node(
            package="yolo_ros2_detection",
            executable="people_detection_node",
            name="people_detection_node",
            output="screen",
        ),

        # 全景+检测监控界面启动
        Node(
            package="yolo_ros2_detection",
            executable="detection_display_node",
            name="detection_display_node",
            output="screen",
        ),
    ])
