import dev.ropeplatform.Vc60Board;
import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;
public class CheckVc60 {
 public static void main(String[] args)throws Exception{
    String[] codes={"local","supsemi","rapidexp","exp","semi","supexp","test","not","oneman","onemanlocal","charter"};
    String[] labels={"普通","区間準急","快速急行","急行","準急","区间急行","试运行","回送","ワンマン","ワンマン普通","贷切"};
    for(int i=0;i<codes.length;i++){
        String route="普通 急行|Express||备注{\""+codes[i]+"\"}";
        if(!Vc60Board.serviceName(route).equals(labels[i]))throw new AssertionError(route);
        if(codes[i].equals("supexp"))for(boolean side:new boolean[]{false,true})
            if((Vc60Board.draw(route,"高安",side,false).getRGB(0,12)&0xffffff)!=0xFA6D15)throw new AssertionError(route);
        if(i==6 || i==7) {
            var a=Vc60Board.draw(route,"雪林|Yukibayashi",true,true);
            var b=i==6 ? Vc60Board.draw(route,"高安",true,true) : Vc60Board.draw("",labels[i],true,true);
            for(int y=0;y<a.getHeight();y++)for(int x=0;x<a.getWidth();x++)
                if(a.getRGB(x,y)!=b.getRGB(x,y))throw new AssertionError(route);
        }
    }
    for(String bad:new String[]{"急行|Local","普通||exp","普通||{exp}","{\"exp\"}","普通||{\"bad\"}",
        "普通||{\"exp\"}{\"local\"}","普通||{\"exp\"}extra","普通||{\"exp\"","普通||\"exp\""})
        if(!Vc60Board.serviceName(bad).isEmpty())throw new AssertionError(bad);
    if(!Vc60Board.terminal(true,"高安|Takayasu||1","別名").equals("高安|Takayasu")
        || !Vc60Board.terminal(true,null,"環状").equals("環状")
        || !Vc60Board.terminal(false,"名張","大阪").equals("回送")
        || !Vc60Board.terminal(true,"","").equals("回送"))throw new AssertionError();
    var extra=new BufferedImage(1062,522,BufferedImage.TYPE_INT_RGB);
    var pen=extra.createGraphics();
    for(int i=8;i<11;i++)for(boolean side:new boolean[]{false,true}){
        String route="大阪線||{\""+codes[i]+"\"}";
        var board=Vc60Board.draw(route,"雪林|Yukibayashi",side,side);
        var other=Vc60Board.draw(route,"高安|Takayasu",side,side);
        int changed=0;
        for(int y=0;y<144;y++)for(int x=0;x<board.getWidth();x++)
            if(board.getRGB(x,y)!=other.getRGB(x,y)){
                if(x<(side?38:30)*6)throw new AssertionError(route);
                changed++;
            }
        if((changed==0)!=codes[i].equals("charter"))throw new AssertionError(route);
        pen.drawImage(board,side?468:18,15+174*(i-8),null);
    }
    pen.dispose();
    ImageIO.write(extra,"png",new File("docs/VC60-extra.png"));
    BufferedImage result=new BufferedImage(1062,696,BufferedImage.TYPE_INT_RGB);
    var g=result.createGraphics();
    String[] routes={"大阪線||{\"local\"}","大阪線||{\"semi\"}","大阪線||{\"exp\"}","大阪線||{\"rapidexp\"}"};
    String[] dest={"高安|Takayasu","榛原|Haibara","五十鈴川|Isuzugawa","青山町|Aoyamacho"};
    for(int i=0;i<4;i++)for(boolean side:new boolean[]{false,true}){
        var im=Vc60Board.draw(routes[i],dest[i],side,i%2==1);
        if(im.getWidth()!=(side?576:432))throw new AssertionError();
        int expected=new int[]{0x1966DA,0x16A54A,0xFA6D15,0xF32935}[i];
        if((im.getRGB(0,12)&0xFFFFFF)!=expected)throw new AssertionError(routes[i]);
        int lit=0;
        for(int y=0;y<144;y++)for(int x=0;x<im.getWidth();x++){
            int c=im.getRGB(x,y)&0xffffff;
            if((y%3==2||x%3==2)&&c>0x3f3f3f)throw new AssertionError();
            if(c>0xEEEEEE)lit++;
        }
        if(lit==0)throw new AssertionError();
        g.drawImage(im,side?468:18,15+174*i,null);
    }
    g.dispose();
    ImageIO.write(result,"png",new File("docs/VC60-LED.png"));
 }
}
