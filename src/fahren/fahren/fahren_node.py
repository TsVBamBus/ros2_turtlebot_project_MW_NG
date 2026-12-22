import time
from interface_package.action import FahrenRohr, Folgen, Wenden
from interface_package.msg import ArucoMarker
import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.action import ActionServer, CancelResponse
from rclpy.action.server import ServerGoalHandle
from rclpy.node import Node
from sensor_msgs.msg import Imu
from std_msgs.msg import Float32
from geometry_msgs.msg import Twist

from fahren.fahren_logik import FahrenLogik


class FahrenNode(Node):

    def __init__(self):
        super().__init__("fahren_node")
        self.logik = FahrenLogik()

        # Parameter (Standardwert steht hier, ueberschreibbar in system/config/roboter.yaml)
        self.time_hz = self.declare_parameter('schleifen_periode', 0.05).value  # [s] Schleifenperiode (20 Hz)

        # Werte an die Logik geben
        self.logik.toleranz_abstand = self.declare_parameter('toleranz_abstand', 0.02).value
        self.logik.omega_max = self.declare_parameter('omega_max', 1.0).value
        self.logik.laengs.kp = self.declare_parameter('kp_laengs', 0.5).value
        self.logik.laengs.grenzwinkel = self.declare_parameter('grenzwinkel', 0.785398).value
        self.logik.quer.kp = self.declare_parameter('kp_quer', 1.0).value
        self.max_alter = self.declare_parameter('max_alter', 0.5).value  # wie alt darf die letzte Aruco Messung sein
        self.zeit_letztes_bild = 0.0 #erstmal auf null setzten


        gruppe = ReentrantCallbackGroup()  # -->für parallel Callbacks

        self.fahren_cmd = self.create_publisher(Twist, "fahren_cmd", 10)

        self.sub_soll_geschwindigkeit = self.create_subscription(
            Float32,
            "soll_geschwindigkeit",
            self.soll_geschwindigkeit_callback,
            10,
            callback_group=gruppe,
        )
        self.sub_soll_abstand = self.create_subscription(
            Float32,
            "soll_abstand",
            self.soll_abstand_callback,
            10,
            callback_group=gruppe,
        )
        self.sub_aruco = self.create_subscription(
            ArucoMarker, "/aruco/marker", self.aruco_callback, 10, callback_group=gruppe
        )
        self.sub_imu = self.create_subscription(
            Imu, "imu", self.imu_callback, 10, callback_group=gruppe
        )

        self.server_fahren = ActionServer(
            self,
            FahrenRohr,
            "fahren_rohr",
            execute_callback=self.fahren_execute,
            cancel_callback=self.cancel_callback,
            callback_group=gruppe,
        )
        self.server_folgen = ActionServer(
            self,
            Folgen,
            "folgen",
            execute_callback=self.folgen_execute,
            cancel_callback=self.cancel_callback,
            callback_group=gruppe,
        )
        self.server_wenden = ActionServer(
            self,
            Wenden,
            "wenden",
            execute_callback=self.wenden_execute,
            cancel_callback=self.cancel_callback,
            callback_group=gruppe,
        )

        self.get_logger().info("fahren_node gestartet")

    def soll_geschwindigkeit_callback(self, msg: float):
        self.logik.setze_geschwindigkeit(msg.data)

    def soll_abstand_callback(self, msg: float):
        self.logik.setze_abstand(msg.data)

    def aruco_callback(self, msg: ArucoMarker):
        self.zeit_letztes_bild = time.time() #Zeitstempel der letzten Aruco Messung speichern
        self.logik.marker_empfangen(msg.id, msg.erkannt, msg.abstand, msg.winkel)

    def imu_callback(self, msg: Imu):
        q = msg.orientation
        self.logik.setze_orientierung(q.x, q.y, q.z, q.w)

    def fahren_execute(self, goal_handle: ServerGoalHandle):
        self.logik.starte_fahren(goal_handle.request.marker_id, goal_handle.request.abstand_aruco) 
        feedback = FahrenRohr.Feedback()

        self.get_logger().info("fahren_action gestartet")

        while rclpy.ok():
            if goal_handle.is_cancel_requested:
                self.sende_cmd(0.0, 0.0)
                goal_handle.canceled()
                return FahrenRohr.Result(success=False)
            
            #if self.kamera_veraltet():#robo stoppen und abort wenn keine bilder mehr kommen
             #   self.get_logger().error('Keine Kamerabilder mehr, Fahren abgebrochen')
              #  self.sende_cmd(0.0, 0.0)
               # goal_handle.abort()
                #return FahrenRohr.Result(success=False)
            
            if self.logik.fahren_fertig():
                break

            v, omega = self.logik.fahrbefehl()
            self.sende_cmd(v, omega)
            feedback.v_ist = v
            goal_handle.publish_feedback(feedback)
            time.sleep(self.time_hz)

        self.sende_cmd(0.0, 0.0)
        goal_handle.succeed()
        self.get_logger().info("fahren_action erfolgreich beendet")
        return FahrenRohr.Result(success=True)

    def folgen_execute(self, goal_handle: ServerGoalHandle):
        self.logik.starte_folgen(goal_handle.request.marker_id)
        feedback = Folgen.Feedback()

        self.get_logger().info("folgen_action gestartet")

        while rclpy.ok():
            if goal_handle.is_cancel_requested:
                self.sende_cmd(0.0, 0.0)
                goal_handle.canceled()

                self.get_logger().info("folgen_action erfolgreich")

                return Folgen.Result(success=True)  #Folgen Action kann nur abgebrochen werden

            v, omega = self.logik.folgebefehl(self.time_hz)
            self.sende_cmd(v, omega)
            feedback.abstand_ist = self.logik.abstand_robot
            goal_handle.publish_feedback(feedback)
            time.sleep(self.time_hz)

        self.sende_cmd(0.0, 0.0)
        goal_handle.abort()

        self.get_logger().info("folgen_action gestoppt")

        return Folgen.Result(success=False)

    def wenden_execute(self, goal_handle: ServerGoalHandle):
        # Wende mit dem gewünschten Suchwinkel starten
        self.logik.starte_wenden(goal_handle.request.winkel)

        feedback = Wenden.Feedback()
        result = Wenden.Result()
        result.success = False
        result.neue_marker_id = -1

        self.get_logger().info("wenden_action gestartet")

        while rclpy.ok():

            # Prüfen, ob die Action abgebrochen wurde
            if goal_handle.is_cancel_requested:
                self.sende_cmd(0.0, 0.0)
                self.logik.wenden.aktiv = False
                goal_handle.canceled()
                return result

            #if self.kamera_veraltet():#robo stoppen und abort wenn keine bilder mehr kommen
             #   self.get_logger().error('Keine Kamerabilder mehr, Wenden abgebrochen')
              #  self.sende_cmd(0.0, 0.0)
               # self.logik.wenden.aktiv = False
                #goal_handle.abort()
                #return result
            
            # Prüfen, ob ein neuer Marker gefunden und ausgerichtet wurde
            if self.logik.wenden_fertig():
                self.sende_cmd(0.0, 0.0)

                result.success = True
                result.neue_marker_id = self.logik.neue_marker_id()

                self.logik.wenden.aktiv = False
                goal_handle.succeed()
                return result

            # Prüfen, ob die Suche nach 360 Grad erfolglos war
            if self.logik.wenden_suche_erschoepft():
                self.sende_cmd(0.0, 0.0)

                self.logik.wenden.aktiv = False
                goal_handle.abort()
                return result

            # Drehgeschwindigkeit berechnen und senden
            v, omega = self.logik.wendebefehl()
            self.sende_cmd(v, omega)

            # Verbleibenden Suchwinkel als Feedback senden
            feedback.restwinkel = float(self.logik.restwinkel())
            goal_handle.publish_feedback(feedback)

            time.sleep(self.time_hz)

        # ROS2 wird beendet
        self.sende_cmd(0.0, 0.0)
        self.logik.wenden.aktiv = False
        goal_handle.abort()

        self.get_logger().info("wenden_action beendet")

        return result

    def cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT

    def sende_cmd(self, v, omega):
        msg = Twist()
        msg.linear.x = v
        msg.angular.z = omega
        self.fahren_cmd.publish(msg)

    def kamera_veraltet(self):
        return time.time() - self.zeit_letztes_bild > self.max_alter


def main():
    rclpy.init()
    node = FahrenNode()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
