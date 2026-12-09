import math


class WendenLogik:

    def __init__(self, k: float, omega_max: float, toleranz: float):
        self.k = k
        self.omega_max = omega_max
        self.toleranz = toleranz
        self.ziel = 0.0
        self.gierwinkel = 0.0
        self.letzter_gierwinkel = 0.0
        self.gedrehter_winkel = 0.0
        self.aktiv = False
        self.alte_marker_id = -1
        self.neue_marker_id = -1
        self.marker_winkel = 0.0
        self.marker_erkannt = False
        self.imu_bereit = False

    def setze_orientierung(self, x: float, y: float, z: float, w: float):
        neuer_winkel = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))

        if self.aktiv:
            delta = self.normalisiere_winkel(neuer_winkel - self.letzter_gierwinkel)
            self.gedrehter_winkel += delta

        self.gierwinkel = neuer_winkel
        self.letzter_gierwinkel = neuer_winkel
        self.imu_bereit = True
        
    def starte(self, winkel: float, alte_marker_id: int):
        if not self.imu_bereit:
            raise RuntimeError("Noch keine IMU-Daten empfangen")

        self.gedrehter_winkel = 0.0
        self.letzter_gierwinkel = self.gierwinkel
        self.ziel = abs(winkel)

        self.alte_marker_id = alte_marker_id
        self.neue_marker_id = -1
        self.marker_erkannt = False
        self.marker_winkel = 0.0

        self.aktiv = True

    def marker_empfangen(self, id, erkannt, winkel):

        if not self.aktiv:
            return

        if not erkannt:
            if id == self.neue_marker_id or id == -1:
                self.marker_erkannt = False
            return

        if id == self.alte_marker_id:
            return

        if self.neue_marker_id == -1:
            self.neue_marker_id = id

        if id == self.neue_marker_id:
            self.marker_erkannt = True
            self.marker_winkel = winkel

    def restwinkel(self):
        return max(0.0, self.ziel - abs(self.gedrehter_winkel))

    def fahrbefehl(self):
        if not self.aktiv:
            return 0.0

        # Noch keinen neuen Marker gefunden
        if self.neue_marker_id == -1:
            if self.fertig():
                return 0.0

            return min(0.2, self.omega_max)

        # Neuen Marker gefunden
        if not self.marker_erkannt:
            return 0.0

        # Marker ausrichten
        if abs(self.marker_winkel) <= self.toleranz:
            return 0.0

        omega = -self.k * self.marker_winkel

        return min(max(omega, -self.omega_max), self.omega_max)

    def fertig(self):
        if not self.aktiv:
            return False

        if self.neue_marker_id == -1:
            return False

        if not self.marker_erkannt:
            return False

        return abs(self.marker_winkel) <= self.toleranz

    def normalisiere_winkel(self, winkel: float):
        return math.atan2(math.sin(winkel), math.cos(winkel))

    def suche_erschoepft(self):
        return (
            self.aktiv
            and self.neue_marker_id == -1
            and self.restwinkel() <= self.toleranz
        )
