class Regler:
    """P- oder PI-Regler, optional mit linearer Abschwaechung ueber einen Winkel."""

    def __init__(self, kp, ki=0.0, grenzwinkel=None):
        self.kp = kp                    # Verstaerkung P-Anteil
        self.ki = ki                    # Verstaerkung I-Anteil (0 = aus)
        self.grenzwinkel = grenzwinkel  # [rad] ab hier Ausgabe 0, None = aus
        self.integral = 0.0             # aufsummierter Fehler fuer den I-Anteil
        self.dt_max = 0.5               # [s] groesstes dt, damit das Integral nach Pausen nicht springt

    def reset(self):
        self.integral = 0.0

    def berechne(self, fehler, minimum, maximum, winkel=0.0, dt=0.0):
        # 1. I-Anteil (Euler rueckwaerts), nur wenn eingeschaltet und dt > 0
        dt = min(dt, self.dt_max)
        integral_neu = self.integral
        if self.ki != 0.0 and dt > 0.0:
            integral_neu += fehler * dt

        # 2. P- (und I-)Regler
        stellgroesse = self.kp * fehler + self.ki * integral_neu

        # 3. auf den erlaubten Bereich begrenzen
        begrenzt = min(max(stellgroesse, minimum), maximum)

        # Anti-Windup: Integralschritt nur uebernehmen, wenn nicht begrenzt wurde
        if begrenzt == stellgroesse:
            self.integral = integral_neu
        stellgroesse = begrenzt

        # 4. linear abschwaechen: Winkel 0 -> Faktor 1, Grenzwinkel -> Faktor 0
        if self.grenzwinkel is not None:
            faktor = 1.0 - abs(winkel) / self.grenzwinkel
            stellgroesse *= max(faktor, 0.0)

        return stellgroesse