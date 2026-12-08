import threading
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
        super().__init__('fahren_node')
        self.logik = FahrenLogik()

        # Parameter (Standardwert steht hier, ueberschreibbar in system/config/roboter.yaml)
        self.id_rohrende = self.declare_parameter('id_rohrende', 4).value
        self.schleifen_periode = self.declare_parameter('schleifen_periode', 0.05).value  # [s] Pruefschleife in fahren_execute (20 Hz)
        self.watchdog_periode = self.declare_parameter('watchdog_periode', 0.1).value     # [s] Watchdog-Timer (10 Hz)
        self.max_alter = self.declare_parameter('max_alter', 0.5).value                   # [s] aelter -> Messung veraltet, Stopp

        # Werte an die Logik geben (FahrenLogik selbst bleibt unveraendert)
        self.logik.toleranz_abstand = self.declare_parameter('toleranz_abstand', 0.02).value
        self.logik.omega_max = self.declare_parameter('omega_max', 1.0).value
        self.logik.laengs.kp = self.declare_parameter('kp_laengs', 0.5).value
        self.logik.laengs.grenzwinkel = self.declare_parameter('grenzwinkel', 0.785398).value
        self.logik.quer.kp = self.declare_parameter('kp_quer', 1.0).value

        self.lock = threading.Lock()    # schuetzt self.logik und die Variablen hier drunter
        self.fahren_aktiv = False       # True, solange ein FahrenRohr-Goal laeuft
        self.letzter_stempel = None     # [s] Header-Stempel der letzten Messung (fuer dt)
        self.zeit_letzte_messung = None # [s] Ankunftszeit der letzten Messung (fuer Watchdog)
        self.letztes_v = 0.0            # zuletzt gesendetes v, fuer das Feedback

        gruppe = ReentrantCallbackGroup() # -->für parallel Callbacks

        self.fahren_cmd = self.create_publisher(Twist, "fahren_cmd", 10)

        self.sub_soll_geschwindigkeit = self.create_subscription(Float32, "soll_geschwindigkeit", self.soll_geschwindigkeit_callback, 10, callback_group=gruppe)
        self.sub_soll_abstand = self.create_subscription(Float32, "soll_abstand", self.soll_abstand_callback, 10, callback_group=gruppe)
        self.sub_aruco = self.create_subscription(ArucoMarker, "/aruco/marker", self.aruco_callback, 10, callback_group=gruppe)
        self.sub_imu = self.create_subscription(Imu, "imu", self.imu_callback, 10, callback_group=gruppe)

        self.server_fahren = ActionServer(self, FahrenRohr, "fahren_rohr", execute_callback=self.fahren_execute, cancel_callback=self.cancel_callback, callback_group=gruppe)
        self.server_folgen = ActionServer(self, Folgen, "folgen", execute_callback=self.folgen_execute, cancel_callback=self.cancel_callback, callback_group=gruppe)
        self.server_wenden = ActionServer(self, Wenden, "wenden", execute_callback=self.wenden_execute, cancel_callback=self.cancel_callback, callback_group=gruppe)

        self.watchdog = self.create_timer(self.watchdog_periode, self.watchdog_callback, callback_group=gruppe)

        self.get_logger().info('fahren_node gestartet')


    def soll_geschwindigkeit_callback(self, msg: float):
        with self.lock:
            self.logik.setze_geschwindigkeit(msg.data)


    def soll_abstand_callback(self, msg: float):
        with self.lock:
            self.logik.setze_abstand(msg.data)


    def aruco_callback(self, msg: ArucoMarker):
        # Ereignisgesteuert: jede neue Messung des Zielmarkers = ein Reglerschritt
        with self.lock:
            if not self.fahren_aktiv or msg.id != self.logik.marker_id:
                return
            stempel = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            if self.letzter_stempel is None:
                dt = 0.0
            else:
                dt = stempel - self.letzter_stempel
            self.letzter_stempel = stempel
            self.zeit_letzte_messung = self.get_clock().now().nanoseconds * 1e-9
            self.logik.marker_empfangen(msg.id, msg.erkannt, msg.abstand, msg.winkel)
            v, omega = self.logik.fahrbefehl(dt)
            self.letztes_v = v
            self.sende_cmd(v, omega)


    def watchdog_callback(self):
        # Stopp, wenn zu lange keine Messung des Zielmarkers kam
        with self.lock:
            if not self.fahren_aktiv:
                return
            jetzt = self.get_clock().now().nanoseconds * 1e-9
            if self.zeit_letzte_messung is None or jetzt - self.zeit_letzte_messung > self.max_alter:
                self.letztes_v = 0.0
                self.sende_cmd(0.0, 0.0)


    def imu_callback(self, msg: Imu):
        q = msg.orientation
        with self.lock:
            self.logik.setze_orientierung(q.x, q.y, q.z, q.w)


    #def fahren_goal_callback(self, goal_request):
        #TODO: goal_callback implementieren um die SystemNode zu vervollständigen
    #    return GoalRequest.ACCEPT
    
    def fahren_execute(self, goal_handle: ServerGoalHandle):
        # Rechnet nicht selbst (das macht aruco_callback), prueft nur Abbruch und Ziel
        with self.lock:
            self.logik.starte_fahren(self.id_rohrende, goal_handle.request.abstand_aruco)
            self.letzter_stempel = None
            self.zeit_letzte_messung = None
            self.letztes_v = 0.0
            self.fahren_aktiv = True
        feedback = FahrenRohr.Feedback()
        abgebrochen = False

        while rclpy.ok():
            if goal_handle.is_cancel_requested:
                abgebrochen = True
                break
            with self.lock:
                fertig = self.logik.fahren_fertig()
                feedback.v_ist = self.letztes_v
            if fertig:
                break
            goal_handle.publish_feedback(feedback)
            time.sleep(self.schleifen_periode)  # sleep ausserhalb vom Lock

        with self.lock:
            self.fahren_aktiv = False  # zuerst ausschalten, damit danach kein Callback mehr faehrt
            self.sende_cmd(0.0, 0.0)

        if abgebrochen:
            goal_handle.canceled()
            return FahrenRohr.Result(success=False)
        goal_handle.succeed()
        return FahrenRohr.Result(success=True)


    def folgen_execute(self, goal_handle: ServerGoalHandle):
        return


    def wenden_execute(self, goal_handle: ServerGoalHandle):
        return


    def cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT


    def sende_cmd(self, v, omega):
        msg = Twist()
        msg.linear.x = v
        msg.angular.z = omega
        self.fahren_cmd.publish(msg)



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


if __name__ == '__main__':
    main()
