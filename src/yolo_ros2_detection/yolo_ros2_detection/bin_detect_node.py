#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import os
import shutil
import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont
from yolo_ros2_detection.paths import workspace_path

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
SAVE_DIR = workspace_path("Result", "bin")

class TrashCanDetector(Node):
    def __init__(self):
        super().__init__('trash_can_detection_node')

        self.model_path = str(workspace_path("model_v8", "bin.onnx"))
        self.image_topic = "/trash_yolo/image_raw"
        self.conf_threshold = 0.5

        self.chinese_classes = {
            0: "厨余垃圾桶",
            1: "可回收垃圾桶",
            2: "有害垃圾桶",
            3: "其他垃圾桶"
        }

        self.clear_save_directory()
        self.bridge = CvBridge()
        self.frame_count = 0

        try:
            self.font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 20)
        except:
            self.font = ImageFont.load_default()

        self.get_logger().info("✅ 垃圾桶模型加载成功")
        self.model = YOLO(self.model_path, task="detect")

        # 订阅原图
        self.image_sub = self.create_subscription(
            Image, self.image_topic, self.image_callback, 10
        )
        # 发布带框图像
        self.image_pub = self.create_publisher(
            Image, "/bin_detection/image_result", 10
        )
        # 发布文字结果
        self.result_pub = self.create_publisher(
            String, "/bin_detection/result_text", 10
        )
        self.default_bin_msg = "未检测到垃圾桶"

    def clear_save_directory(self):
        try:
            if os.path.exists(SAVE_DIR):
                shutil.rmtree(SAVE_DIR)
            os.makedirs(SAVE_DIR, exist_ok=True)
        except:
            pass

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            self.frame_count += 1

            img_rgb = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
            pil_img = PILImage.fromarray(img_rgb)
            draw = ImageDraw.Draw(pil_img)

            results = self.model(cv_image, conf=self.conf_threshold, device="cpu", verbose=False)
            detected = False
            res_text = self.default_bin_msg

            for result in results:
                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    cn_name = self.chinese_classes[cls_id]
                    res_text = f"检测到：{cn_name} 置信度{conf:.2f}"
                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    draw.rectangle([(x1, y1), (x2, y2)], outline=(0,255,0), width=2)
                    draw.text((x1, y1-25), f"{cn_name} {conf:.2f}", font=self.font, fill=(0,255,0))
                    self.get_logger().info(res_text)
                    detected = True

            # 发布文字结果
            self.result_pub.publish(String(data=res_text))

            result_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            # 保存图片
            save_path = os.path.join(SAVE_DIR, f"frame_{self.frame_count:04d}.jpg")
            cv2.imwrite(save_path, result_img)
            # 发布图像
            out_msg = self.bridge.cv2_to_imgmsg(result_img, encoding="bgr8")
            out_msg.header = msg.header
            self.image_pub.publish(out_msg)

        except Exception as e:
            self.get_logger().error(f"异常：{str(e)}")

def main(args=None):
    rclpy.init(args=args)
    node = TrashCanDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
