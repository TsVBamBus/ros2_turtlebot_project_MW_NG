import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node


def generate_launch_description():
    # config datei für die Parameter laden
    config = os.path.join(get_package_share_directory('system'), 'config', 'roboter.yaml')

    return LaunchDescription([
        Node(package='fahren', executable='fahren_node', parameters=[config], output='screen'),

        TimerAction(period=2.0, actions=[#System node erst später damit fahren node sicher läuft
            Node(package='system', executable='system_node', parameters=[config], output='screen'),
        ]),

        #befehl für die geschwqindigkeit, damit der Roboter sich bewegt (sonst fährt er nicht los)
        TimerAction(period=4.0, actions=[
            ExecuteProcess(cmd=['ros2', 'topic', 'pub', '--once', 'geschwindigkeit',
                                'std_msgs/msg/Float32', '{data: 0.1}'], output='screen'),
        ]),
    ])
