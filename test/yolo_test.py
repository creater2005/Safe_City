#!/usr/bin/env python3
import cv2
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from pathlib import Path

# 配置
WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = str(WORKSPACE_ROOT / "model_v8" / "people.onnx")
IMG_PATH = str(WORKSPACE_ROOT / "Result" / "people" / "frame_0001.jpg")
SAVE_RESULT = str(Path(__file__).resolve().parent / "people_test_result.jpg")
CONF = 0.5

# 类别对应
CLASS_MAP = {
    0: "医疗人员",
    1: "普通人员"
}

# 加载字体
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 20)
except:
    font = ImageFont.load_default()

def main():
    # 加载模型
    model = YOLO(MODEL_PATH, task="detect")
    img = cv2.imread(IMG_PATH)
    if img is None:
        raise FileNotFoundError(f"测试图片不存在或无法读取: {IMG_PATH}")
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    draw = ImageDraw.Draw(pil_img)

    # 推理
    results = model(img, conf=CONF, device="cpu", verbose=False)

    med_num = 0
    nor_num = 0
    print("===== 人群检测结果 =====")

    for res in results:
        for box in res.boxes:
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            x1,y1,x2,y2 = map(int, box.xyxy[0])
            name = CLASS_MAP[cls]

            if cls == 0:
                med_num += 1
            else:
                nor_num += 1

            print(f"类别：{name}  置信度：{conf:.2f}")
            # 画框写字
            draw.rectangle([(x1,y1),(x2,y2)], outline=(0,0,255), width=2)
            draw.text((x1, y1-25), f"{name} {conf:.2f}", font=font, fill=(0,0,255))

    print(f"\n统计：医疗人员 {med_num} 人，普通人员 {nor_num} 人")
    print(f"总人数：{med_num+nor_num} 人")

    # 修复在这里！！！
    out_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    cv2.imwrite(SAVE_RESULT, out_img)
    print(f"结果图已保存：{SAVE_RESULT}")

if __name__ == "__main__":
    main()
