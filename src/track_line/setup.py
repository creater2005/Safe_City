from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'track_line'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),

                (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*.py'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='maintainer',
    maintainer_email='maintainer@example.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'lane_detection_node = track_line.lane_detection:main',
            'ackermann_controller_node = track_line.ackermann_controller:main',
            'patrol_task_scheduler_node = track_line.patrol_task_scheduler:main',
            'odom_position_recorder_node = track_line.odom_position_recorder:main',

        ],
    },
)
