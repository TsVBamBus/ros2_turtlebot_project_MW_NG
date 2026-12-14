from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # Motoren/Bringup: startet das vorhandene Skript auf dem Pi
        ExecuteProcess(
            cmd=['bash', '/home/ubuntu/start_turtlebot.sh'],
            output='screen',
        ),
        # Kamera + ArUco: laeuft im Home-Ordner, dort liegt kamera_kalibrierung.npz
        Node(
            package='sensorik',
            executable='camera_node',
            name='camera_node',
            output='screen',
            cwd='/home/ubuntu',
        ),
    ])