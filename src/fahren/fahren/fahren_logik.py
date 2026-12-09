import math

from fahren.regler import Regler
from fahren.wenden_logik import WendenLogik


class FahrenLogik:

    def __init__(self):
        self.v_soll = 0.0
        self.d_soll = 0.5

        self.marker_id = -1  # kein Marker erkann = -1
        self.abstand_ist = None
        self.marker_erkannt = False

        self.abstand_ziel = None
        self.toleranz_abstand = 0.02

        self.ziel_erreicht = False

        # TODO: WendenLogik und PI-Regeler für Folgen + Startwerte, am Roboter einstellen
        self.winkel_ist = 0.0  # [rad], positiv = Marker rechts
        self.omega_max = 1.0
        self.lin_winkel = math.pi / 4  # Winkel für die Linearabschwaechung des P-Reglers, größerer Wert = weniger Abschwaechung

        self.laengs = Regler(kp=0.2, grenzwinkel=self.lin_winkel)  # Abstand -> v, mit Abbremsen
        self.quer = Regler(kp=1.0)  # Winkel -> omega, ohne Abbremsen

        self.wenden = WendenLogik(k=1.0, omega_max=0.2, toleranz=0.05)

    def setze_geschwindigkeit(self, v):
        self.v_soll = v

    def setze_abstand(self, d):
        self.d_soll = d

    def setze_orientierung(self, x, y, z, w):
        self.wenden.setze_orientierung(x, y, z, w)

    def marker_empfangen(self, id, erkannt, abstand, winkel):
        self.wenden.marker_empfangen(id, erkannt, winkel)
        if id == -1:
            self.marker_erkannt = False  # eingebaut damit marker_erkannt auf False gesetzt wird, wenn kein Marker erkannt wird
            return

        if id != self.marker_id:
            return

        self.marker_erkannt = erkannt
        if erkannt:
            self.abstand_ist = abstand
            self.winkel_ist = winkel
            if (self.abstand_ist - self.abstand_ziel) < self.toleranz_abstand:
                self.ziel_erreicht = True

    def starte_fahren(self, marker_id, abstand_ziel):
        self.marker_id = marker_id
        self.abstand_ziel = abstand_ziel
        self.marker_erkannt = False
        self.ziel_erreicht = False  # sonst ist ein zweites Goal sofort fertig
        self.laengs.reset()  # altes Integral loeschen

    def fahrbefehl(self):
        if self.ziel_erreicht or not self.marker_erkannt:
            return (0.0, 0.0)  # wenn nix erkannt wird stoppen

        omega = self.quer.berechne(fehler=-self.winkel_ist, minimum=-self.omega_max, maximum=self.omega_max)  # Drehung: Sollwinkel 0, Fehler = Soll - Ist = -winkel

        v = self.laengs.berechne(fehler=self.abstand_ist - self.abstand_ziel, maximum=self.v_soll, winkel=self.winkel_ist)  # Geschwindigkeit: Fehler = Abstand - Zielabstand, abgeschwaecht ueber den Winkel

        return (v, omega)

    def fahren_fertig(self):
        return self.ziel_erreicht

    def starte_folgen(self, marker_id: int):
        return

    def folgebefehl(self):
        return

    def starte_wenden(self, winkel: float):
        self.wenden.starte(winkel, self.marker_id)

    def wendebefehl(self):
        omega = self.wenden.fahrbefehl()
        return (0.0, omega)

    def restwinkel(self):
        return self.wenden.restwinkel()

    def wenden_fertig(self):
        return self.wenden.fertig()

    def wenden_suche_erschoepft(self):
        return self.wenden.suche_erschoepft()

    def neue_marker_id(self):
        return self.wenden.neue_marker_id
