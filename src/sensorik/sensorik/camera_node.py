import rclpy
from rclpy.node import Node

from interface_package.msg import ArucoMarker
from sensorik.aruco_erkennung import ArucoErkennung


class CameraNode(Node):#ROS2-Node, der die ArUco-Erkennung aufruft und die Ergebnisse publiziert
    

    def __init__(self):
        super().__init__('camera_node')

        self.qos = 10
        self.af = 0.1 #Auswertungswartezeit in Sekunden (10 Hz)
        self.logik = ArucoErkennung()

        self.letzte_ids = set() #um sich gegebenfalls letzten Marker zu merken

        # Publisher auf /aruco/marker, Warteschlange 10 Nachrichten.
        self.pub_marker = self.create_publisher(
            ArucoMarker, '/aruco/marker', self.qos)

        self.timer = self.create_timer(self.af, self.timer_callback)

        self.get_logger().info('camera_node gestartet')

    def timer_callback(self):
        # Ein Zeitstempel fuer das ganze Bild, vor erkenne(), weil dort zuerst das Bild gelesen wird
        stempel = self.get_clock().now().to_msg()
        ergebnisse = self.logik.erkenne()

        # Kein Kamerabild: nichts senden, nur warnen.
        if ergebnisse is None:
            self.get_logger().warn('Kein Bild bekommen')
            return

        aktuelle_ids = set()
        for marker in ergebnisse:
            aktuelle_ids.add(marker["id"])
        
        verlorene_ids = self.letzte_ids - aktuelle_ids

        for marker_id in verlorene_ids:
            self.sende(stempel, False, marker_id, 0.0, 0.0)

        self.letzte_ids = aktuelle_ids

        # Keine Marker erkannt: Nachricht mit erkannt=False senden.
        if len(ergebnisse) == 0:
            self.sende(stempel, False, -1, 0.0, 0.0)
            return

        # Pro Marker eine Nachricht.
        for m in ergebnisse:
            self.sende(stempel, True, m['id'], m['abstand'], m['winkel'])

    def sende(self, stempel, erkannt, marker_id, abstand, winkel):
        nachricht = ArucoMarker()
        nachricht.header.stamp = stempel
        nachricht.erkannt = erkannt
        nachricht.id = marker_id
        nachricht.abstand = abstand
        nachricht.winkel = winkel
        self.pub_marker.publish(nachricht)


def main():
    rclpy.init()
    node = CameraNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Kamera freigeben und Node sauber beenden.
        node.logik.schliessen()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()