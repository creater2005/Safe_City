#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Image
from geometry_msgs.msg import Point, Twist
from std_msgs.msg import Bool  # 新增：任务完成信号
import math
import threading
from std_srvs.srv import Empty

class PatrolTaskScheduler(Node):
    def __init__(self):
        super().__init__('patrol_task_scheduler')

        # 通用参数
        self.declare_parameter('dist_threshold', 0.6)
        self.declare_parameter('odom_topic', '/odom')
        self.declare_parameter('camera_topic', '/left/camera/image_raw')
        self.declare_parameter('cmd_vel_topic', '/cmd_vel')

        # 三个巡线拍摄点 [x,y]
        self.declare_parameter('point1', [5.1, 4.5])
        self.declare_parameter('point2', [0.5, 9.2])
        self.declare_parameter('point3', [-4.0,5.0])

        # 三个YOLO识别专属图像话题
        self.declare_parameter('trash_img_topic', '/trash_yolo/image_raw')
        self.declare_parameter('people_img_topic', '/people_yolo/image_raw')
        self.declare_parameter('building_img_topic', '/building_yolo/image_raw')

        # 读取参数
        self.dist_th = self.get_parameter('dist_threshold').value
        self.odom_topic = self.get_parameter('odom_topic').value
        self.cam_topic = self.get_parameter('camera_topic').value
        self.cmd_vel_topic = self.get_parameter('cmd_vel_topic').value

        p1 = self.get_parameter('point1').value
        p2 = self.get_parameter('point2').value
        p3 = self.get_parameter('point3').value

        self.target1 = Point(x=p1[0], y=p1[1], z=0.0)
        self.target2 = Point(x=p2[0], y=p2[1], z=0.0)
        self.target3 = Point(x=p3[0], y=p3[1], z=0.0)

        self.topic_trash = self.get_parameter('trash_img_topic').value
        self.topic_people = self.get_parameter('people_img_topic').value
        self.topic_building = self.get_parameter('building_img_topic').value

        # 状态定义
        self.STATE_WAIT_START = 0
        self.STATE_GO_P1 = 1
        self.STATE_GO_P2 = 2
        self.STATE_GO_P3 = 3
        self.STATE_BACK_HOME = 4
        self.STATE_FINISH = 5
        self.cur_state = self.STATE_WAIT_START

        self.start_pos = None
        self.home_recorded = False

        # 点位触发标记
        self.p1_done = False
        self.p2_done = False
        self.p3_done = False

        # 图像缓存
        self.latest_img = None
        self.img_lock = threading.Lock()

        # 订阅
        self.odom_sub = self.create_subscription(Odometry, self.odom_topic, self.odom_cb, 10)
        self.img_sub = self.create_subscription(Image, self.cam_topic, self.img_cb, 10)

        # 发布器
        self.vel_pub = self.create_publisher(Twist, self.cmd_vel_topic, 10)
        self.pub_trash = self.create_publisher(Image, self.topic_trash, 10)
        self.pub_people = self.create_publisher(Image, self.topic_people, 10)
        self.pub_building = self.create_publisher(Image, self.topic_building, 10)
        # ✅ 新增：任务完成信号发布器
        self.task_finish_pub = self.create_publisher(Bool, '/task_finished', 10)

        # 重置任务服务
        self.reset_srv = self.create_service(Empty, '/reset_patrol_task', self.reset_cb)

        self.get_logger().info("===== 巡线任务调度节点启动 =====")
        self.get_logger().info(f"点位1(垃圾桶):{p1}")
        self.get_logger().info(f"点位2(人群):{p2}")
        self.get_logger().info(f"点位3(楼宇):{p3}")

    def img_cb(self, msg):
        with self.img_lock:
            self.latest_img = msg

    def get_dist(self, p1:Point, p2:Point):
        return math.hypot(p1.x-p2.x, p1.y-p2.y)

    def stop_car(self):
        # ✅ 发布任务完成信号
        finish_msg = Bool()
        finish_msg.data = True
        self.task_finish_pub.publish(finish_msg)
        
        # 发布零速度
        stop_twist = Twist()
        for _ in range(5):
            self.vel_pub.publish(stop_twist)
        self.get_logger().info("✅ 已发送停止信号 + 停车指令")

    def send_img(self, pub):
        with self.img_lock:
            if self.latest_img is None:
                self.get_logger().warn("暂无图像数据，无法发送")
                return
            pub.publish(self.latest_img)
            self.get_logger().info("图像已下发对应YOLO识别节点")

    def odom_cb(self, msg:Odometry):
        if self.cur_state == self.STATE_FINISH:
            return

        now_p = msg.pose.pose.position

        # 首次开机记录起点
        if not self.home_recorded:
            self.start_pos = Point(x=now_p.x+0.5,y=now_p.y,z=0.0)
            self.home_recorded = True
            self.cur_state = self.STATE_GO_P1
            self.get_logger().info(f"记录起点成功: x={self.start_pos.x:.2f}, y={self.start_pos.y:.2f}")
            self.get_logger().info("开始前往【垃圾桶识别点位】")
            return

        # 状态1：去点位1
        if self.cur_state == self.STATE_GO_P1:
            if self.get_dist(now_p, self.target1) < self.dist_th and not self.p1_done:
                self.get_logger().info("抵达点位1 → 触发垃圾桶识别")
                self.send_img(self.pub_trash)
                self.p1_done = True
                self.cur_state = self.STATE_GO_P2
                self.get_logger().info("前往【人群识别点位】")

        # 状态2：去点位2
        elif self.cur_state == self.STATE_GO_P2:
            if self.get_dist(now_p, self.target2) < self.dist_th and not self.p2_done:
                self.get_logger().info("抵达点位2 → 触发人群识别")
                self.send_img(self.pub_people)
                self.p2_done = True
                self.cur_state = self.STATE_GO_P3
                self.get_logger().info("前往【楼宇识别点位】")

        # 状态3：去点位3
        elif self.cur_state == self.STATE_GO_P3:
            if self.get_dist(now_p, self.target3) < self.dist_th and not self.p3_done:
                self.get_logger().info("抵达点位3 → 触发楼宇识别")
                self.send_img(self.pub_building)
                self.p3_done = True
                self.cur_state = self.STATE_BACK_HOME
                self.get_logger().info("全部拍摄完成，返回起点")

        # 状态4：返回起点
        elif self.cur_state == self.STATE_BACK_HOME:
            if self.get_dist(now_p, self.start_pos) < self.dist_th:
                self.cur_state = self.STATE_FINISH
                self.stop_car()
                self.get_logger().info("===== 全程巡线任务全部完成 =====")

    def reset_cb(self, req, resp):
        self.cur_state = self.STATE_WAIT_START
        self.home_recorded = False
        self.p1_done = False
        self.p2_done = False
        self.p3_done = False
        self.start_pos = None
        # 重置任务信号
        finish_msg = Bool()
        finish_msg.data = False
        self.task_finish_pub.publish(finish_msg)
        self.get_logger().info("巡线任务已重置，可重新开始")
        return resp

def main():
    rclpy.init()
    node = PatrolTaskScheduler()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.stop_car()
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__=="__main__":
    main()
