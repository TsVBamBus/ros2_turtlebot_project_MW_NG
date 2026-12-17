from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # motoren starten(gleicher befehl nur mit /home/ubuntu statt ~)
        ExecuteProcess(
            cmd=['bash', '/home/ubuntu/start_turtlebot.sh'],
            output='screen',
        ),
        # camera node starten im home weil da auch die .npz datei liegt
        Node(
            package='sensorik',
            executable='camera_node',
            name='camera_node',
            output='screen',
            cwd='/home/ubuntu',
        ),
    ])