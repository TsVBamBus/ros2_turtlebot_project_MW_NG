class LaengsRegler:
    
    def __init__(self, kp, integral, ki = 0.0,): # Standartimplementierung eines P-Reglers durch ki = 0.0
        self.kp = kp
        self.ki = ki                                   
        self.integral = integral

    def reset(self):
        self.integral = 0.0

    def berechne_v(self, abstand, sollabstand, v_soll, dt = 0.0):

        # P-Regler für Fahren_im_Rohr --> ki bei der Instanzierung auf 0.0
        # PI-Regeler für Folgen
        
        abstand_fehler = abstand - sollabstand

        #TODO: implementierung Anit-WindUp des I-Teils der PI Reglers
        
        v = self.kp * abstand_fehler + self.ki * self.integral
        
        return min(max(v, 0.0), v_soll)
