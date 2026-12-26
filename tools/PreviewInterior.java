import java.awt.image.BufferedImage;
import java.io.File;
import java.util.List;
import javax.imageio.ImageIO;
import dev.ropeplatform.LcdStations;
class PreviewInterior {
 public static void main(String[] args)throws Exception {
    var stops=List.of("山田川|Yamadagawa","木津川台|Kizugawadai","新祝園|Shin-Hosono","狛田|Komada","近鉄宮津|Kintetsu-Miyazu","三山木|Miyamaki","興戸|Kodo","新田辺|Shin-Tanabe");
    var im=new BufferedImage(576,256,BufferedImage.TYPE_INT_RGB);
    var g=im.createGraphics();
    for(boolean top:new boolean[]{true,false})
        g.drawImage(LcdStations.draw("京都線||{\"local\"}","新田辺|Shin-Tanabe",stops.get(0),stops,top,true),0,top?0:64,null);
    g.dispose();
    ImageIO.write(im,"png",new File("docs/LCD-stations.png"));
 }
}
