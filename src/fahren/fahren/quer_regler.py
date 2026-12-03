class QuerRegler:

    def __init__(self, kp, omega_max): #TODO: omega_max zu omega_soll
        self.kp = kp                    
        self.omega_max = omega_max  # [rad/s]    
        self.auslenkwinkel = 0.0    # [rad]    
        self.sollkurs = 0.0         # [rad]         


    def berechne_auslenkung(self, winkel):
        self.auslenkwinkel = winkel - self.sollkurs
        return self.auslenkwinkel


    def sollkurs_setzen(self, sollkurs):
        self.sollkurs = sollkurs


    def berechne_omega(self):
        omega = -self.kp * self.auslenkwinkel
        return min(max(omega, -self.omega_max), self.omega_max)
