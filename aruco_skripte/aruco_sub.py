import rclpy
from rclpy.node import Node
from interface_package.msg import ArucoMarker


class ArucoEmpfaenger(Node):
    def __init__(self):
        super().__init__("aruco_empfaenger")
        self.abo_marker = self.create_subscription(
            ArucoMarker, "/aruco/marker", self.marker_erhalten, 10)

    def marker_erhalten(self, nachricht):
        if not nachricht.erkannt:
            self.get_logger().info("Kein Marker erkannt")
            return

        self.get_logger().info(
            f"Marker erkannt: ID {nachricht.id}, "
            f"Abstand {nachricht.abstand * 100:.1f} cm, "
            f"Winkel {nachricht.winkel:.1f} Grad")


def main():
    rclpy.init()
    node = ArucoEmpfaenger()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()