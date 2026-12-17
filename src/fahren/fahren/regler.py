class Regler:

    def __init__(self, kp, ki=0.0, grenzwinkel=None):
        self.kp = kp                    
        self.ki = ki                    # (0 = aus)
        self.grenzwinkel = grenzwinkel  # [rad] ab hier Ausgabe 0, None = aus
        self.integral = 0.0             # aufsummierter Fehler fuer den I-Anteil
        self.dt_max = 0.5               # [s] groesstes dt, damit das Integral nach Pausen nicht springt

    def reset(self):
        self.integral = 0.0

    def berechne(self, fehler, maximum, minimum=0.0, winkel=0.0, dt=0.0):
        #mit dt wird es ein PI regler, ohne dt nur ein P-Regler
        dt = min(dt, self.dt_max)
        integral_neu = self.integral
        if self.ki != 0.0 and dt > 0.0:
            integral_neu += fehler * dt

        stellgroesse = self.kp * fehler + self.ki * integral_neu

        stellgroesse_begrenzt = min(max(stellgroesse, minimum), maximum)

        # Anti-Windup, Integral nur übernehmen, wenn nicht begrenzt wurde
        if stellgroesse_begrenzt == stellgroesse:
            self.integral = integral_neu

        # 4. linear abschwächen, wenn der Winkel zu groß ist(Thema lenken trotz maxGeschwindigkeit)
        if self.grenzwinkel is not None:
            faktor = 1.0 - abs(winkel) / self.grenzwinkel
            stellgroesse_begrenzt *= max(faktor, 0.0)

        return stellgroesse_begrenzt