from interface_package.action import FahrenRohr, Folgen, Wenden
from interface_package.msg import ArucoMarker
import rclpy
from rclpy.action import CancelResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.node import Node
from sensor_msgs.msg import Imu
from std_msgs.msg import Float32
from geometry_msgs.msg import Twist

from fahren.fahren_logik import FahrenLogik


class FahrenNode(Node):
    
    def __init__(self):
        super().__init__('fahren_node')
        self.logik = FahrenLogik()

        self.fahren_cmd = self.create_publisher(Twist, "fahren_cmd", 10)

        self.sub_soll_geschwindigkeit = self.create_subscription(Float32, "soll_geschwindigkeit", self.soll_geschwindigkeit_callback, 10)
        self.sub_soll_abstand = self.create_subscription(Float32, "soll_abstand", self.soll_abstand_callback, 10)
        self.sub_aruco = self.create_subscription(ArucoMarker, "aruco_marker", self.aruco_callback, 10)
        self.sub_imu = self.create_subscription(Imu, "imu", self.imu_callback, 10)

        # TODO: ActionServer(self, FahrenRohr, ...), ActionServer(self, Folgen, ...),
        #       ActionServer(self, Wenden, ...)
        self.server_fahren = None
        self.server_folgen = None
        self.server_wenden = None

        self.get_logger().info('fahren_node gestartet')

    def soll_geschwindigkeit_callback(self, msg: Float32):
        return

    def soll_abstand_callback(self, msg: Float32):
        return

    def aruco_callback(self, msg: ArucoMarker):
        return

    def imu_callback(self, msg: Imu):
        return
    
    def fahren_execute(self, goal_handle: ServerGoalHandle):
        return

    def folgen_execute(self, goal_handle: ServerGoalHandle):
        return

    def wenden_execute(self, goal_handle: ServerGoalHandle):
        return

    def cancel_callback(self, goal_handle: ServerGoalHandle):
        return

    def sende_cmd(self, v: float, omega: float):
        return


def main():
    rclpy.init()
    node = FahrenNode()
    # TODO: MultiThreadedExecutor verwenden, damit Callbacks während der Actions laufen
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
