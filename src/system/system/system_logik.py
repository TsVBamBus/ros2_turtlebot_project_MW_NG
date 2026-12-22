from system.zustand import Zustand

class SystemLogik:

    def __init__(self, id_rohr_hinten: int, id_rohr_vorne: int, id_robot_hinten: int, id_robot_vorne: int):

        self.zustand = Zustand.INIT

        self.fehler_grund = ""

        self.id_rohr_hinten = id_rohr_hinten
        self.id_rohr_vorne = id_rohr_vorne
        self.id_robot_hinten = id_robot_hinten
        self.id_robot_vorne = id_robot_vorne

        self.rohr_hinten_erkannt = False
        self.rohr_vorne_erkannt = False
        self.robot_hinten_erkannt = False
        self.robot_vorne_erkannt = False

        self.id_ziel_rohr = id_rohr_vorne #Rohrende auf welches gefahren werden soll: abwechselnd vorne und hinten


    def marker_empfangen(self, id: int, erkannt: bool, abstand: float):
        if id == -1:
            self.rohr_hinten_erkannt = False
            self.rohr_vorne_erkannt = False
            self.robot_hinten_erkannt = False
            self.robot_vorne_erkannt = False
        elif id == self.id_rohr_hinten:
            self.rohr_hinten_erkannt = erkannt
        elif id == self.id_rohr_vorne:
            self.rohr_vorne_erkannt = erkannt
        elif id == self.id_robot_hinten:
            self.robot_hinten_erkannt = erkannt
        elif id == self.id_robot_vorne:
            self.robot_vorne_erkannt = erkannt #Reihenfolge nach wichtigkeit der Marker sortieren?

        self.zustand = self.naechster_zustand(id, erkannt)

    def wenden_fertig(self, erfolgreich: bool, neue_marker_id: int):
        if self.zustand == Zustand.INIT:
            self.zustand = Zustand.FEHLER
            self.fehler_grund ="INIT kein Marker gefunden"
            return

        if self.zustand != Zustand.WENDEN:
            return
            
        if self.id_ziel_rohr == self.id_rohr_vorne:
            anderes_ende = self.id_rohr_hinten
        else:
            anderes_ende = self.id_rohr_vorne

        if erfolgreich and neue_marker_id == anderes_ende:
            self.id_ziel_rohr = anderes_ende
            self.zustand = Zustand.FAHREN
        
        elif erfolgreich and self.robot_hinten_erkannt:
            self.id_ziel_rohr = anderes_ende
            self.zustand = Zustand.FOLGEN

        else:
            self.zustand = Zustand.FEHLER
            self.fehler_grund = "Wenden fehlgeschlagen"

    def fahren_fertig(self):
        if self.zustand == Zustand.FAHREN:
            self.zustand = Zustand.WENDEN


    def naechster_zustand(self, id, erkannt):
        if self.zustand == Zustand.INIT:
            if erkannt and id in (self.id_rohr_vorne, self.id_rohr_hinten):
                self.id_ziel_rohr = id #wenn wir eine rohr id übergeben setze diese als Ziel für Fahren
                return Zustand.FAHREN
            elif erkannt and id == self.id_robot_hinten:
                return Zustand.FOLGEN
            return Zustand.INIT #wenn nicht bleib i

        if self.zustand in (Zustand.FAHREN, Zustand.FOLGEN) and id == self.id_robot_vorne and erkannt:
            self.fehler_grund = "Robot vorne erkannt"
            return Zustand.FEHLER

        elif self.zustand == Zustand.FAHREN and id == self.id_robot_hinten and erkannt:
            return Zustand.FOLGEN

        elif self.zustand == Zustand.FOLGEN and id == self.id_robot_hinten and erkannt == False:
            return Zustand.FAHREN
        
        return self.zustand
    
    def zuruecksetzen(self):
        if self.zustand != Zustand.FEHLER:#überprüfen dass man wirklich im fehlerzustand ist
            return False
        
        self.zustand = Zustand.INIT
        self.fehler_grund = "" #grund reseten und in init zustand gehen
        return True