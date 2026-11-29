from system.zustand import Zustand

class SystemLogik:

    def __init__(self, id_rohr_hinten: int, id_rohr_vorne: int,
                 id_robot_hinten: int, id_robot_vorne: int,
                 timeout: float = 0.5):
        self.zustand = Zustand.INIT

        self.id_rohr_hinten = id_rohr_hinten
        self.id_rohr_vorne = id_rohr_vorne
        self.id_robot_hinten = id_robot_hinten
        self.id_robot_vorne = id_robot_vorne

        self.rohr_hinten_erkannt = False
        self.rohr_vorne_erkannt = False
        self.robot_hinten_erkannt = False
        self.robot_vorne_erkannt = False
    

    def marker_empfangen(self, id: int, erkannt: bool, abstand: float):
        if id == -1:
            self.id_robot_hinten = False
            self.id_robot_vorne = False
            self.id_rohr_hinten = False
            self.id_rohr_vorne = False
        elif id == self.id_rohr_hinten:
            self.rohr_hinten_erkannt = erkannt
        elif id == self.id_rohr_vorne:
            self.rohr_vorne_erkannt = erkannt
        elif id == self.id_robot_hinten:
            self.robot_hinten_erkannt = erkannt
        elif id == self.robot_vorne_erkannt:
            self.robot_vorne_erkannt = erkannt

        self.zustand = self.naechster_zustand()

    def wenden_fertig(self):
        return

    def fahren_fertig(self):
        if self.zustand == Zustand.FAHREN:

            
            #eigentliche nächster Zustand wenden


            #Vorläufige Abbruchbedingung für Testzwecke
            self.zustand = Zustand.FEHLER


    def naechster_zustand(self):
        if self.zustand == Zustand.INIT:
            return Zustand.FAHREN

        #TODO: Zustandsänderungen für die anderen Zustände sind hier zu implementieren
        
        return self.zustand
