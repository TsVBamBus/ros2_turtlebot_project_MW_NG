import time

from geometry_msgs.msg import Twist
from interface_package.msg import ArucoMarker
from interface_package.action import FahrenRohr, Folgen, Wenden
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.task import Future
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Float32, Empty
from action_msgs.msg import GoalStatus

from system.sollwerte import Sollwerte
from system.system_logik import SystemLogik
from system.zustand import Zustand


class SystemNode(Node):
    
    def __init__(self):
        super().__init__('system_node')

        # Parameter (Standardwert steht hier, ueberschreibbar in system/config/roboter.yaml)
        self.id_rohr_hinten = self.declare_parameter('id_rohr_hinten', 2).value
        self.id_rohr_vorne = self.declare_parameter('id_rohr_vorne', 3).value
        self.id_robot_hinten = self.declare_parameter('id_robot_hinten', 0).value
        self.id_robot_vorne = self.declare_parameter('id_robot_vorne', 1).value

        self.abstand_rohrende_marker = self.declare_parameter('abstand_rohrende_marker', 0.3).value  # [m] 30cm Abstand zum Marker bevor fahren beendet wird

        self.logik = SystemLogik(id_rohr_hinten=self.id_rohr_hinten, id_rohr_vorne=self.id_rohr_vorne, id_robot_hinten=self.id_robot_hinten, id_robot_vorne=self.id_robot_vorne)
        self.sollwerte = Sollwerte()

        self.client_fahren = ActionClient(self, FahrenRohr, "fahren_rohr")
        self.client_folgen = ActionClient(self, Folgen, "folgen")
        self.client_wenden = ActionClient(self, Wenden, "wenden")
        self.aktives_ziel = None                # ClientGoalHandle der laufenden Action

        self.pub_cmd_vel = self.create_publisher(Twist, "cmd_vel", 10)
        self.pub_soll_geschwindigkeit = self.create_publisher(Float32, "soll_geschwindigkeit", 10)
        self.pub_soll_abstand = self.create_publisher(Float32, "soll_abstand", 10)

        self.sub_geschwindigkeit = self.create_subscription(Float32, "geschwindigkeit", self.geschwindigkeit_callback, 10)
        self.sub_abstand = self.create_subscription(Float32, "abstand", self.abstand_callback, 10)
        self.sub_aruco = self.create_subscription(ArucoMarker, "/aruco/marker", self.aruco_callback, 10) 
        self.sub_fahren_cmd = self.create_subscription(Twist, "fahren_cmd", self.fahren_cmd_callback, 10)
        self.sub_reset = self.create_subscription(Empty, "reset", self.reset_callback, 10)

        self.get_logger().info('system_node gestartet')
        self.wechsle_zu(Zustand.INIT)

    def geschwindigkeit_callback(self, msg: Float32):
        v = self.sollwerte.neue_geschwindigkeit(msg.data)
        self.pub_soll_geschwindigkeit.publish(Float32(data=v))


    def abstand_callback(self, msg: Float32):
       d = self.sollwerte.neuer_abstand(msg.data)
       self.pub_soll_abstand.publish(Float32(data=d))


    def aruco_callback(self, msg: ArucoMarker):
        alter_zustand = self.logik.zustand
        self.logik.marker_empfangen(msg.id, msg.erkannt, msg.abstand)
        if self.logik.zustand != alter_zustand:
            self.wechsle_zu(self.logik.zustand)


    def fahren_cmd_callback(self, msg: Twist):
        if self.logik.zustand in (Zustand.FAHREN, Zustand.WENDEN, Zustand.FOLGEN, Zustand.INIT):
            self.pub_cmd_vel.publish(msg)  

    def reset_callback(self, msg: Empty):
        if not self.logik.zuruecksetzen():
            self.get_logger().error(f"Reset nicht erfolgreich. Zustand: {self.logik.zustand.name}")
            return
        self.get_logger().warn(f"Reset wird durchgeführt, Zustand auf INIT gesetzt")
        self.wechsle_zu(Zustand.INIT)

    def wechsle_zu(self, zustand: Zustand):
        if self.aktives_ziel is not None:
            self.aktives_ziel.cancel_goal_async()
            self.aktives_ziel = None
        self.pub_cmd_vel.publish(Twist()) #beim wechseln zwischen Zuständen kurz anhalten

        if zustand in (Zustand.FAHREN, Zustand.WENDEN, Zustand.FOLGEN, Zustand.INIT):
            self.starte_action(zustand) 

        if zustand == Zustand.FEHLER:
            self.get_logger().error(f"Fehler: {self.logik.fehler_grund}" " Reset: ros2 topic pub --once -w 1 /reset std_msgs/msg/Empty")


    def starte_action(self, zustand: Zustand):
        if zustand == Zustand.FAHREN:
            goal = FahrenRohr.Goal()
            goal.marker_id = self.logik.id_ziel_rohr
            goal.abstand_aruco = self.abstand_rohrende_marker

            future = self.client_fahren.send_goal_async(goal)
            future.add_done_callback(self.fahren_angenommen_callback) #goal_callback noch nicht implementiert --> Standart ACCEPT

        elif zustand in (Zustand.WENDEN, Zustand.INIT):
            goal = Wenden.Goal()    # Standart-Goal mit 2*PI

            future = self.client_wenden.send_goal_async(goal)
            future.add_done_callback(self.wenden_angenommen_callback)
        
        elif zustand == Zustand.FOLGEN:
            goal = Folgen.Goal()
            goal.marker_id = self.logik.id_robot_hinten

            future = self.client_folgen.send_goal_async(goal) 
            future.add_done_callback(self.folgen_angenommen_callback)

    def fahren_angenommen_callback(self, future: Future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("FahrenRohr wurde abgelehnt")
            return

        self.aktives_ziel = goal_handle
        ergebnis_future = goal_handle.get_result_async()
        ergebnis_future.add_done_callback(self.fahren_fertig_callback)


    def fahren_fertig_callback(self, ergebnis: Future):
        self.get_logger().info('fahren fertig')
        antwort = ergebnis.result()
        if antwort.status != GoalStatus.STATUS_SUCCEEDED:
            return

        # andere antwort.status abfragen und behandeln

        self.aktives_ziel = None
        alter_zustand = self.logik.zustand
        self.logik.fahren_fertig()
        if self.logik.zustand != alter_zustand:
            self.wechsle_zu(self.logik.zustand)

            #Potentielle Fehlerquelle
 

    def wenden_angenommen_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("Wenden wurde abgelehnt")
            return

        self.aktives_ziel = goal_handle
        ergebnis_future = goal_handle.get_result_async()
        ergebnis_future.add_done_callback(self.wenden_fertig_callback)

    def wenden_fertig_callback(self, ergebnis: Future):
        antwort = ergebnis.result()
        if antwort.status == GoalStatus.STATUS_CANCELED:
            return

        erfolgreich = antwort.status == GoalStatus.STATUS_SUCCEEDED and antwort.result.success

        self.aktives_ziel = None
        alter_zustand = self.logik.zustand
        self.logik.wenden_fertig(erfolgreich, antwort.result.neue_marker_id)
        if self.logik.zustand != alter_zustand:
            self.wechsle_zu(self.logik.zustand)

    def folgen_angenommen_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("Folgen wurde abgelehnt")
            return
        self.aktives_ziel = goal_handle


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = SystemNode()
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        node.pub_cmd_vel.publish(Twist())   # 1. Stopp senden
        time.sleep(0.2)                     # 2. kurz warten
        node.destroy_node()                 # 3. Node abbauen
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
