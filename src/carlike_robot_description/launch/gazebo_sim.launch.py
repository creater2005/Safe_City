import os
import launch
import launch.actions
import launch_ros.actions
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, EnvironmentVariable

def generate_launch_description():
    robot_name_in_model = "carlike_robot"
    urdf_tutorial_path = get_package_share_directory('carlike_robot_description')
    default_model_path = urdf_tutorial_path + '/xacro/car_description.xacro'
    default_rviz_config_path = urdf_tutorial_path + '/config/rviz/gazebo_sim.rviz'
    models_path = os.path.join(urdf_tutorial_path, 'models')
    
    declare_model_path = launch.actions.DeclareLaunchArgument(
        name='model',
        default_value=str(default_model_path),
        description='Absolute path to robot xacro file'
    )

    robot_description = launch_ros.parameter_descriptions.ParameterValue(
        Command(['xacro ', LaunchConfiguration('model')]),
        value_type=str
    )

    robot_state_publisher_node = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen'
    )

    joint_state_publisher_node = launch_ros.actions.Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        output='screen'
    )

    # ====================== 核心修改：添加初始位姿参数 ======================
    spawn_entity_node = launch_ros.actions.Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', '/robot_description',
            '-entity', robot_name_in_model,
            # 初始位置（单位：米）
            '-x', '0.0',    # X轴：向前为正
            '-y', '0.0',    # Y轴：向左为正
            '-z', '0.05',   # Z轴：向上为正（设为0.05避免陷入地面）
            # 初始角度（单位：弧度）
            '-R', '0.0',    # Roll：绕X轴旋转（地面机器人保持0）
            '-P', '0.0',    # Pitch：绕Y轴旋转（地面机器人保持0）
            '-Y', '1.5708'     # Yaw：绕Z轴旋转（0=朝X轴正方向，逆时针为正）
        ],
        output='screen'
    )
    # ======================================================================

    launch_gazebo = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('gazebo_ros'), 
            '/launch', '/gazebo.launch.py'
        ])
    )
    
    rviz_node = launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', default_rviz_config_path],
        output='screen'
    )

    load_joint_state_broadcaster = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'joint_state_broadcaster'],
        output='screen'
    )

    load_ackermann_controller = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'ackermann_steering_controller'],
        output='screen'
    )

    return launch.LaunchDescription([
        declare_model_path,
        launch.actions.SetEnvironmentVariable(
            'GAZEBO_MODEL_PATH',
            [models_path, ':', EnvironmentVariable('GAZEBO_MODEL_PATH', default_value='')],
        ),
        joint_state_publisher_node,
        robot_state_publisher_node,
        spawn_entity_node,
        launch_gazebo,
        load_joint_state_broadcaster,
        launch.actions.RegisterEventHandler(
            event_handler=launch.event_handlers.OnProcessExit(
                target_action=load_joint_state_broadcaster,
                on_exit=[load_ackermann_controller]
            )     
        ),
        rviz_node
    ])
