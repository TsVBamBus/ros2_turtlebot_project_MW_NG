import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node


def generate_launch_description():
    # Parameterdatei aus dem installierten system-Package
    config = os.path.join(get_package_share_directory('system'), 'config', 'roboter.yaml')

    return LaunchDescription([
        # 1. fahren_node zuerst (Action-Server muss vor dem Client da sein)
        Node(package='fahren', executable='fahren_node', parameters=[config], output='screen'),

        # 2. system_node 2 s spaeter
        TimerAction(period=2.0, actions=[
            Node(package='system', executable='system_node', parameters=[config], output='screen'),
        ]),

        # 3. Geschwindigkeit einmal schicken (nur zum Testen, faellt spaeter weg)
        TimerAction(period=4.0, actions=[
            ExecuteProcess(cmd=['ros2', 'topic', 'pub', '--once', '/geschwindigkeit',
                                'std_msgs/msg/Float32', '{data: 0.1}'], output='screen'),
        ]),
    ])
