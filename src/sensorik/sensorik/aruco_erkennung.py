import math
import cv2
import numpy as np


class ArucoErkennung:
    #Sucht ArUco-Marker im Kamerabild und berechnet Abstand und Winkel. Reine Logik ohne ROS. Laeuft auf dem Pi (OpenCV 4.10).
    

    def __init__(self, kalibrierdatei: str = 'kamera_kalibrierung.npz'):
        # Kantenlaenge des schwarzen Quadrats je Marker-ID, in Metern.
        self.marker_groessen = {
            0: 0.172,
            1: 0.067,
            2: 0.0945,
            3: 0.0945,
            4: 0.114,
            13: 0.05,
            69: 0.075,
        }
        self.anzahl_marker = len(self.marker_groessen)
        self.offset = 0.0  # Linse und Gehäuse haben eine gewisse Dicke, daher ist der Abstand zum Marker etwas kleiner als der Abstand zur Kamera. In Metern.

        # 3D-Eckpunkte jedes Markers in Metern, Nullpunkt = Markermitte.
        # Reihenfolge wie bei OpenCV: oben links, oben rechts, unten rechts, unten links. 
        # Wird gebraucht, weil solvePnP die 3D-Punkte braucht, um die Pose zu berechnen.
        self.objekt_punkte = {}
        for marker_id, groesse in self.marker_groessen.items():
            h = groesse / 2
            self.objekt_punkte[marker_id] = np.array(
                [[-h, h, 0],
                 [h, h, 0],
                 [h, -h, 0],
                 [-h, -h, 0]], dtype=np.float32)

        # Ergebnis der Kamerakalibrierung laden und Kameramatrix + Verzerrung speichern
        daten = np.load(kalibrierdatei)
        self.kamera_matrix = daten['kamera_matrix']
        self.verzerrung = daten['verzerrung']

        # Detektor: 5x5-Marker mit IDs 0 bis 99, Ecken genauer bestimmen.
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)
        parameter = cv2.aruco.DetectorParameters()
        parameter.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.detektor = cv2.aruco.ArucoDetector(dictionary, parameter)

        # Kamera oeffnen, Aufloesung muss 640x480 sein (gilt fuer die Kalibrierung).
        self.kamera = cv2.VideoCapture(0)
        self.kamera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    def erkenne(self):
        """Ein Bild auswerten.
        Rueckgabe:
          None  -> kein Kamerabild
          Liste -> Dictionaries mit 'id', 'abstand' (m), 'winkel' (rad)
          Leere Liste -> kein Marker erkannt 
        """
        ok, bild = self.kamera.read()
        if not ok:#kein Bild bekommen, z.B. Kamera nicht angeschlossen oder blockiert?
            return None

        grau = cv2.cvtColor(bild, cv2.COLOR_BGR2GRAY)
        ecken, ids, _ = self.detektor.detectMarkers(grau)

        ergebnisse = []
        if ids is not None:
            for i in range(len(ids)):
                marker_id = int(ids[i][0])
                if marker_id not in self.marker_groessen:
                    continue

                ok, rvec, tvec = cv2.solvePnP( #Pose berechnen hat geklappt?, rotationsvektor, translationsvektor
                    self.objekt_punkte[marker_id], ecken[i][0],
                    self.kamera_matrix, self.verzerrung,
                    flags=cv2.SOLVEPNP_IPPE_SQUARE)#schnellerer Algorithmus, der fuer quadratische flache Marker optimiert ist
                if not ok:
                    continue

                # x nach rechts, y nach unten, z nach vorne (Meter).
                x, y, z = tvec.flatten()
                ergebnisse.append({
                    'id': marker_id,
                    # Abstand ohne Hoehe y: zaehlt nur die Entfernung im Rohr.
                    'abstand': float(math.sqrt(x * x + z * z) - self.offset),
                    # Positiv = Marker rechts der Blickrichtung.
                    'winkel': math.atan2(x, z),
                })

        return ergebnisse

    def schliessen(self):
        """Kamera freigeben, damit andere Programme sie nutzen koennen."""
        self.kamera.release()
