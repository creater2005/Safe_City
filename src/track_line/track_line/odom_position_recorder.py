#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry

class Odom1HzRecorder(Node):
    def __init__(self):
        super().__init__('odom_1hz_recorder')

        # 仅保留 X Y 坐标
        self.current_x = 0.0
        self.current_y = 0.0

        # 订阅里程计
        self.odom_sub = self.create_subscription(
            Odometry,
            '/odom',
            self.odom_callback,
            10
        )

        # 1秒执行一次
        self.create_timer(1.0, self.timer_callback)

        self.get_logger().info("===== 1秒自动记录 X/Y 坐标 已启动 =====")

    def odom_callback(self, msg):
        # 仅更新 X Y
        self.current_x = msg.pose.pose.position.x
        self.current_y = msg.pose.pose.position.y

    def timer_callback(self):
        # 仅打印 X Y
        self.get_logger().info(
            f"[1秒更新] x={self.current_x:.3f} m  y={self.current_y:.3f} m"
        )

def main(args=None):
    rclpy.init(args=args)
    node = Odom1HzRecorder()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
