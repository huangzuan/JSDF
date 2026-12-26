import dev.ropeplatform.LcdStations;
import java.awt.image.BufferedImage;
import java.io.File;
import java.util.List;
import javax.imageio.ImageIO;

public class PreviewKana {
    public static void main(String[] args) throws Exception {
        String[] codes = {"local","semi","supsemi","exp","supexp","rapidexp","oneman","onemanlocal","charter","test","not"};
        var image = new BufferedImage(576, codes.length * 42 - 4, BufferedImage.TYPE_INT_RGB);
        var g = image.createGraphics();
        for (int i = 0; i < codes.length; i++) {
            String route = "京都線||{\"" + codes[i] + "\"}";
            var top = LcdStations.draw(route,"新田辺","山田川",List.of(),true,false);
            g.drawImage(top.getSubimage(0,0,576,38),0,i*42,null);
        }
        g.dispose();
        ImageIO.write(image,"png",new File("docs/LCD-kana.png"));
    }
}
