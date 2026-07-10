#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String, Bool
from cv_bridge import CvBridge
import cv2
import numpy as np
from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont

class DetectionDisplayNode(Node):
    def __init__(self):
        super().__init__('detection_display_node')
        self.bridge = CvBridge()

        # 话题
        self.front_img_topic = "/left/camera/image_raw"
        self.building_img_topic = "/building_detection/image_result"
        self.people_img_topic = "/people_detection/image_result"
        self.bin_img_topic = "/bin_detection/image_result"
        self.building_text_topic = "/building_detection/result_text"
        self.people_text_topic = "/people_detection/result_text"
        self.bin_text_topic = "/bin_detection/result_text"
        self.task_topic = "/task_finished"

        # 缓存
        self.front_img = None
        self.building_img = None
        self.people_img = None
        self.bin_img = None
        self.building_text = "未检测到灾害"
        self.people_text = "未检测到救助人群"
        self.bin_text = "未检测到垃圾桶"
        self.patrol_finish = False
        self.patrol_running = False

        # 发布启动信号
        self.patrol_pub = self.create_publisher(Bool, "/patrol_start", 10)

        # 订阅
        self.create_subscription(Image, self.front_img_topic, self.img_front, 10)
        self.create_subscription(Image, self.building_img_topic, self.img_building, 10)
        self.create_subscription(Image, self.people_img_topic, self.img_people, 10)
        self.create_subscription(Image, self.bin_img_topic, self.img_bin, 10)
        self.create_subscription(String, self.building_text_topic, self.txt_building, 10)
        self.create_subscription(String, self.people_text_topic, self.txt_people, 10)
        self.create_subscription(String, self.bin_text_topic, self.txt_bin, 10)
        self.create_subscription(Bool, self.task_topic, self.callback_task, 10)

        # 字体
        try:
            self.font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 30)
            self.state_font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 40)
        except:
            self.font = ImageFont.load_default()
            self.state_font = ImageFont.load_default()

        self.timer = self.create_timer(1/30, self.render)
        cv2.namedWindow("智能检测监控中心", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("智能检测监控中心", 1280, 900)
        self.get_logger().info("✅ 监控启动 | 按 S 键开始巡逻")

    def callback_task(self, msg: Bool):
        self.patrol_finish = msg.data
        if msg.data:
            self.patrol_running = False

    def img_front(self, msg):
        try:
            self.front_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().debug(f"前摄像头图像接收失败: {str(e)}")

    def img_building(self, msg):
        try:
            self.building_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().debug(f"楼宇图像接收失败: {str(e)}")

    def img_people(self, msg):
        try:
            self.people_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().debug(f"人群图像接收失败: {str(e)}")

    def img_bin(self, msg):
        try:
            self.bin_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().debug(f"垃圾桶图像接收失败: {str(e)}")

    def txt_building(self, msg):
        self.building_text = msg.data

    def txt_people(self, msg):
        self.people_text = msg.data

    def txt_bin(self, msg):
        self.bin_text = msg.data

    def render(self):
        try:
            # 精确尺寸计算
            small_h = 360
            small_w1 = 427  # 楼宇
            small_w2 = 426  # 人群
            small_w3 = 427  # 垃圾桶
            top_h, top_w = 420, 1280

            # 创建空白图
            blank1 = np.zeros((small_h, small_w1, 3), dtype=np.uint8)
            blank2 = np.zeros((small_h, small_w2, 3), dtype=np.uint8)
            blank3 = np.zeros((small_h, small_w3, 3), dtype=np.uint8)
            blank_top = np.zeros((top_h, top_w, 3), dtype=np.uint8)

            # 处理顶部大图
            top = self.front_img if self.front_img is not None else blank_top
            top = cv2.resize(top, (top_w, top_h))

            # 处理三个小图
            building_small = self.building_img if self.building_img is not None else blank1
            building_small = cv2.resize(building_small, (small_w1, small_h))
            
            people_small = self.people_img if self.people_img is not None else blank2
            people_small = cv2.resize(people_small, (small_w2, small_h))
            
            bin_small = self.bin_img if self.bin_img is not None else blank3
            bin_small = cv2.resize(bin_small, (small_w3, small_h))

            # 拼接图像
            bottom = np.hstack((building_small, people_small, bin_small))
            combined = np.vstack((top, bottom))
            total_h = combined.shape[0]

            # 绘制文字
            rgb = cv2.cvtColor(combined, cv2.COLOR_BGR2RGB)
            img = PILImage.fromarray(rgb)
            draw = ImageDraw.Draw(img)

            draw.text((top_w//2 - 70, 15), "实时监控", font=self.state_font, fill=(0,255,0))

            if self.patrol_finish:
                draw.text((30, 15), "巡逻结束", font=self.state_font, fill=(255,0,0))
            elif self.patrol_running:
                draw.text((30, 15), "正在巡逻", font=self.state_font, fill=(0,255,0))
            else:
                draw.text((30,15), "等待启动", font=self.state_font, fill=(255,255,0))

            draw.text((850, 15), "按 S 开始巡逻", font=self.font, fill=(255,255,0))

            # ✅ 已完成垃圾桶和楼宇文字上下对调
            draw.rectangle([(0, total_h-120), (1280, total_h)], fill=(0,0,0))
            
            # 第一行：垃圾桶检测 + 人群检测（左右分布）
            draw.text((30, total_h-100), "垃圾桶："+self.bin_text, font=self.font, fill=(0,255,255))
            draw.text((640, total_h-100), "人群："+self.people_text, font=self.font, fill=(0,255,255))
            
            # 第二行：楼宇检测（独占一行，左对齐）
            draw.text((30, total_h-50), "楼宇："+self.building_text, font=self.font, fill=(0,255,255))

            final = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            cv2.imshow("智能检测监控中心", final)

            # 按键处理
            key = cv2.waitKey(1) & 0xFF
            if key == ord('s') or key == ord('S'):
                if not self.patrol_finish and not self.patrol_running:
                    self.patrol_running = True
                    self.patrol_pub.publish(Bool(data=True))
                    self.get_logger().info("▶ 已发布开始巡逻信号")
            elif key == 27:  # ESC键退出
                raise KeyboardInterrupt

        except Exception as e:
            self.get_logger().error(f"渲染异常: {str(e)}")

def main(args=None):
    rclpy.init(args=args)
    node = DetectionDisplayNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("正在退出...")
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
