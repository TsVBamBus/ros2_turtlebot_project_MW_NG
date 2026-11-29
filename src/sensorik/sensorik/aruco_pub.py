import rclpy
from rclpy.node import Node
from interface_package.msg import ArucoMarker

from aruco_logic import ArucoErkennung


class ArucoNode(Node):
    def __init__(self):
        super().__init__("aruco_node")
        self.pub_marker = self.create_publisher(ArucoMarker, "/aruco/marker", 10)

        self.erkennung = ArucoErkennung()
        self.timer = self.create_timer(1, self.pruefe_bild)

    def pruefe_bild(self):
        ergebnisse = self.erkennung.erkenne()
        if ergebnisse is None:
            self.get_logger().warn("Kein Bild bekommen")
            return

        if len(ergebnisse) == 0:
            self.sende(False, -1, 0.0, 0.0)
            return

        for m in ergebnisse:
            self.sende(True, m["id"], m["abstand"], m["winkel"])

    def sende(self, erkannt, marker_id, abstand, winkel):
        nachricht = ArucoMarker()
        nachricht.header.stamp = self.get_clock().now().to_msg()
        nachricht.erkannt = erkannt
        nachricht.id = marker_id
        nachricht.abstand = abstand
        nachricht.winkel = winkel
        self.pub_marker.publish(nachricht)


def main():
    rclpy.init()
    node = ArucoNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.erkennung.schliessen()
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()


if __name__ == "__main__":
    main()