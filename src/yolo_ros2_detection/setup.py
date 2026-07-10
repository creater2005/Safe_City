from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'yolo_ros2_detection'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        
        # ========== 自动安装 launch 文件 ==========
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*.py'))),
        
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='maintainer',
    maintainer_email='maintainer@example.com',
    description='YOLO ROS2 Detection: Building & Trash Can',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'building_disaster_node = yolo_ros2_detection.building_disaster_node:main',
            'bin_detect_node = yolo_ros2_detection.bin_detect_node:main',
            'detection_display_node = yolo_ros2_detection.detection_display_node:main',
            'people_detection_node = yolo_ros2_detection.people_detection_node:main',
        ],
    },
)
