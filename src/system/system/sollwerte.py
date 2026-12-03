import math

class Sollwerte:

    V_MIN = 0.0     # m/s
    V_MAX = 0.2     # m/s
    D_MIN = 0.2     # m
    D_MAX = 1.0     # m

    def __init__(self):
        self.v_soll = 0.0   
        self.d_soll = 0.5   

    def neue_geschwindigkeit(self, v: float):
        self.v_soll = min(max(v, self.V_MIN), self.V_MAX)
        return self.v_soll

    def neuer_abstand(self, d: float):
        self.d_soll = min(max(d, self.D_MIN), self.D_MAX)
        return self.d_soll