#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class FinalLineTracker(Node):
    def __init__(self):
        super().__init__('final_line_tracker')
        
        # 1. 初始化 Bridge 和订阅者
        self.bridge = CvBridge()
        self.subscription = self.create_subscription(
            Image,
            '/right/camera/image_raw',  # 修改为你的摄像头话题，例如 /camera/image_raw
            self.image_callback,
            10)
        
        # 2. 发布者：发布最终处理结果
        self.result_pub = self.create_publisher(Image, '/line_detection/final_result', 10)
        
        # 3. HSV 黑色阈值 (针对黑色胶带/线条)
        # 关键：V值(亮度)设低一点，过滤掉深灰色背景
        self.lower_black = np.array([0, 0, 0])
        self.upper_black = np.array([180, 255, 70]) 

        # 4. 形态学核
        self.kernel = np.ones((5, 5), np.uint8)

        self.get_logger().info("Final Line Tracker Node Started. Waiting for images...")

    def image_callback(self, msg):
        try:
            # 转 OpenCV 格式
            frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception as e:
            self.get_logger().error(f"CV Bridge error: {e}")
            return

        height, width, _ = frame.shape
        
        # --- 核心处理流程 ---
        
        # Step 1: 预处理
        blurred = cv2.GaussianBlur(frame, (5, 5), 0)
        hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_black, self.upper_black)

        # Step 2: 形态学闭运算 (连接断点) 和 开运算 (去噪)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel, iterations=2)

        # Step 3: 定义 ROI (感兴趣区域) —— 这是解决“右侧干扰”的关键！
        # 我们只关心图像下半部分中心的一个梯形区域
        roi_mask = np.zeros_like(mask)
        roi_vertices = np.array([[
            (int(width * 0.2), height),               # 左下角
            (int(width * 0.2), int(height * 0.5)),    # 左上角
            (int(width * 0.8), int(height * 0.5)),    # 右上角
            (int(width * 0.8), height)                 # 右下角
        ]], dtype=np.int32)
        cv2.fillPoly(roi_mask, roi_vertices, 255)
        
        # 将原始掩膜与ROI掩膜结合，只保留ROI内的黑色像素
        masked_roi = cv2.bitwise_and(mask, roi_mask)

        # Step 4: 寻找轮廓并筛选
        contours, _ = cv2.findContours(masked_roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # 准备绘图层
        # 绿色层：用于绘制原始识别到的黑色块轮廓
        green_layer = np.zeros_like(frame)
        # 红色层：用于绘制最终拟合的红线
        red_layer = np.zeros_like(frame)

        if contours:
            # 找到ROI区域内面积最大的那个轮廓（通常就是我们要的线）
            largest_contour = max(contours, key=cv2.contourArea)
            
            # 防止识别到面积过小的噪点
            if cv2.contourArea(largest_contour) > 200:
                # A. 绘制绿色轮廓 (表示识别到的黑色块)
                cv2.drawContours(green_layer, [largest_contour], -1, (0, 255, 0), 2)

                # B. 直线拟合 (fitLine)
                # 使用最小二乘法拟合轮廓中的所有点
                [vx, vy, x, y] = cv2.fitLine(largest_contour, cv2.DIST_L2, 0, 0.01, 0.01)

                # 计算红线的两个端点，使其能延伸到图像边缘
                # 直线方程: (x - x0)/vx = (y - y0)/vy
                # 为了画满整张图，我们计算它穿过ROI区域的上下边界
                if abs(vy) > 1e-6: # 避免除零错误 (垂直线)
                    # 计算与ROI顶部 (y = height * 0.5) 的交点
                    t_top = (height * 0.5 - y) / vy
                    x_top = int(x + vx * t_top)
                    
                    # 计算与图像底部 (y = height) 的交点
                    t_bottom = (height - y) / vy
                    x_bottom = int(x + vx * t_bottom)
                    
                    # 绘制红色拟合线
                    cv2.line(red_layer, (x_bottom, height), (x_top, int(height * 0.5)), (0, 0, 255), 3)
                else:
                    # 如果是接近垂直的线，简单画一条竖线
                    cv2.line(red_layer, (int(x), height), (int(x), int(height * 0.5)), (0, 0, 255), 3)

        # Step 5: 合成最终图像
        # 背景：稍微变暗的原图，便于看清线条
        darkened_bg = cv2.addWeighted(frame, 0.6, np.zeros_like(frame), 0.4, 0)
        
        # 叠加绿色轮廓和红色拟合线
        # 先叠加绿色，再叠加红色（红色在上层）
        result_image = cv2.add(darkened_bg, green_layer)
        result_image = cv2.add(result_image, red_layer)

        # Step 6: 发布结果
        try:
            self.result_pub.publish(self.bridge.cv2_to_imgmsg(result_image, "bgr8"))
        except Exception as e:
            self.get_logger().error(f"Publish error: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = FinalLineTracker()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()