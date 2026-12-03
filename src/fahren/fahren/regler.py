class Regler:
    """P- oder PI-Regler, optional mit linearer Abschwaechung ueber einen Winkel."""

    def __init__(self, kp, ki=0.0, grenzwinkel=None):
        self.kp = kp                    # Verstaerkung P-Anteil
        self.ki = ki                    # Verstaerkung I-Anteil (0 = aus)
        self.grenzwinkel = grenzwinkel  # [rad] ab hier Ausgabe 0, None = aus
        self.integral = 0.0             # aufsummierter Fehler fuer den I-Anteil

    def reset(self):
        self.integral = 0.0

    def berechne(self, fehler, minimum, maximum, winkel=0.0, dt=0.0):
        # 1. I-Anteil, nur wenn eingeschaltet
        if self.ki != 0.0 and dt > 0.0:
            self.integral += fehler * dt

        # 2. P- (und I-)Regler
        stellgroesse = self.kp * fehler + self.ki * self.integral

        # 3. auf den erlaubten Bereich begrenzen
        stellgroesse = min(max(stellgroesse, minimum), maximum)

        # 4. linear abschwaechen: Winkel 0 -> Faktor 1, Grenzwinkel -> Faktor 0
        if self.grenzwinkel is not None:
            faktor = 1.0 - abs(winkel) / self.grenzwinkel
            stellgroesse *= max(faktor, 0.0)

        return stellgroesse