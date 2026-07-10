#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from cv_bridge import CvBridge
import cv2
import numpy as np

class AckermannLineController(Node):
    def __init__(self):
        super().__init__('ackermann_line_controller')

        self.bridge = CvBridge()
        self.task_finished = False
        self.patrol_started = False  # 新增：是否允许启动

        # 订阅图像
        self.sub = self.create_subscription(
            Image, '/line_detection/final_result', self.image_callback, 10)
        
        # 订阅停止信号
        self.task_sub = self.create_subscription(
            Bool, '/task_finished', self.task_callback, 10)
        
        # ✅ 新增：订阅启动信号
        self.start_sub = self.create_subscription(
            Bool, '/patrol_start', self.start_callback, 10)

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # 控制参数
        self.max_steer_angle = 0.4
        self.base_speed = 0.3
        self.kp = 0.0003
        self.width = None
        self.height = None

        self.get_logger().info("✅ 循线控制器已启动，等待开始信号")

    def start_callback(self, msg: Bool):
        if msg.data and not self.task_finished:
            self.patrol_started = True
            self.get_logger().info("✅ 收到启动信号 → 开始巡逻")

    def task_callback(self, msg: Bool):
        if msg.data:
            self.task_finished = True
            self.patrol_started = False
            self.get_logger().warn("🛑 巡逻结束，已停车")

    def image_callback(self, msg):
        # 停止优先级最高
        if self.task_finished:
            twist = Twist()
            twist.linear.x = 0.0
            twist.angular.z = 0.0
            self.cmd_pub.publish(twist)
            return

        # 未收到启动信号 → 不动
        if not self.patrol_started:
            return

        # 正常循线
        try:
            img = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except Exception as e:
            self.get_logger().error(f"CV Bridge error: {e}")
            return

        if self.width is None:
            self.height, self.width, _ = img.shape

        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        lower_red1 = np.array([0, 100, 100])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 100, 100])
        upper_red2 = np.array([180, 255, 255])

        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = cv2.bitwise_or(mask1, mask2)

        contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            self.get_logger().warn("No line")
            return

        line_cnt = max(contours, key=cv2.contourArea)
        if len(line_cnt) >= 2:
            [vx, vy, x0, y0] = cv2.fitLine(line_cnt, cv2.DIST_L2, 0, 0.01, 0.01)
            if abs(vy) > 1e-6:
                t = (self.height - y0) / vy
                x_bottom = int(x0 + vx * t)
            else:
                x_bottom = int(x0)

            image_center_x = self.width // 2
            error_px = x_bottom - image_center_x
            steer = -self.kp * error_px
            steer = float(np.clip(steer, -self.max_steer_angle, self.max_steer_angle))

            twist = Twist()
            twist.linear.x = self.base_speed
            twist.angular.z = steer
            self.cmd_pub.publish(twist)

def main(args=None):
    rclpy.init(args=args)
    node = AckermannLineController()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
