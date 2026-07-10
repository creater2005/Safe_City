import os
import launch
import launch.actions
import launch_ros.actions
from ament_index_python.packages import get_package_share_directory, get_package_prefix
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, PathJoinSubstitution, EnvironmentVariable
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    robot_name_in_model = "carlike_robot"
    urdf_tutorial_path = get_package_share_directory('carlike_robot_description')
    default_model_path = urdf_tutorial_path + '/xacro/car_description.xacro'
    models_path = os.path.join(urdf_tutorial_path, 'models')
    #default_rviz_config_path = urdf_tutorial_path + '/config/rviz/gazebo_sim.rviz'
    
    # ====================== 新增：定义你的世界文件路径 ======================
    # 假设你的世界文件在包的 worlds 目录下，名为 my_world.world
    # 如果没有 worlds 目录，请修改此路径以匹配你的实际文件结构
    world_file_path = os.path.join(urdf_tutorial_path, 'worlds', 'map.world')
    
    # 可选：如果世界文件不在标准位置，也可以直接写绝对路径（不推荐，不利于移植）
    # world_file_path = '/home/user/my_robot/worlds/custom.world'
    # ======================================================================

    declare_model_path = launch.actions.DeclareLaunchArgument(
        name='model',
        default_value=str(default_model_path),
        description='Absolute path to robot xacro file'
    )

    # ====================== 可选：添加世界文件参数 ======================
    declare_world_path = launch.actions.DeclareLaunchArgument(
        name='world',
        default_value=str(world_file_path),
        description='Absolute path to Gazebo world file'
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

    spawn_entity_node = launch_ros.actions.Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', '/robot_description',
            '-entity', robot_name_in_model,
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.05',
            '-R', '0.0',
            '-P', '0.0',
            '-Y', '0.0'
        ],
        output='screen'
    )

    # ====================== 核心修改：加载自定义世界 ======================
    launch_gazebo = launch.actions.IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            get_package_share_directory('gazebo_ros'), 
            '/launch', '/gazebo.launch.py'
        ]),
        # 将 world 参数传递给 gazebo.launch.py
        launch_arguments={
            'world': LaunchConfiguration('world'),
            # 可选：如果你希望 Gazebo GUI 显示在特定位置或设置其他参数
            # 'gui': 'true',
            # 'verbose': 'true'
        }.items()
    )
    # ======================================================================

    # rviz_node = launch_ros.actions.Node(
    #     package='rviz2',
    #     executable='rviz2',
    #     arguments=['-d', default_rviz_config_path],
    #     output='screen'
    # )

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
        declare_world_path,  # 记得把新的参数声明加入 LaunchDescription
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
        #rviz_node
    ])
