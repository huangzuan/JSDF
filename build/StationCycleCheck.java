package dev.ropeplatform;
class StationCycleCheck {
 public static void main(String[] args) {
  String[] want={"难波","Namba","난바","難波","なんば"};
  for(int i=0;i<5;i++) {
   if(!want[i].equals(LcdStations.stationName("難波|Namba|难波|난바|なんば||memo",i)))throw new AssertionError();
   if(!"難波".equals(LcdStations.stationName("難波||memo",i)))throw new AssertionError();
  }
 }
}
