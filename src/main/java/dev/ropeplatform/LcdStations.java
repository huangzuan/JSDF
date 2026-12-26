package dev.ropeplatform;

import java.awt.*;
import java.awt.image.BufferedImage;
import java.util.List;

public final class LcdStations {
    private static final Font FONT=new Font("Dialog",Font.BOLD,42);
    private static final Color INK=new Color(0x182338);
    private static final Color PAPER=new Color(0xf9faf6);
    static String visible(String value) {
        if(value==null || value.isBlank())return "—";
        int end=value.indexOf('|');
        return end<0?value:value.substring(0,end);
    }
    private static String english(String value){
        String[] parts=value.split("\\|",3);
        return parts.length>1?parts[1].strip():"";
    }
    // Station fields: primary | English | Chinese | Korean | kana. Double pipe starts metadata.
    private static final int[] STATION_FIELDS = {2, 1, 3, 0, 4};
    private static final String[] NEXT_LABEL = {"下一站", "Next", "다음 역", "次は", "つぎは"};
    private static final String[] DEST_FORMAT = {"开往 %s", "For %s", "%s행", "%s ゆき", "%s ゆき"};

    static String stationName(String value, int language) {
        if (value == null || value.isBlank()) return "—";
        int hidden = value.indexOf("||");
        String[] fields = (hidden < 0 ? value : value.substring(0, hidden)).split("\\|");
        int slot = STATION_FIELDS[language];
        if (slot < fields.length && !fields[slot].isBlank()) return fields[slot].strip();
        return fields.length == 0 || fields[0].isBlank() ? "—" : fields[0].strip();
    }

    private static void text(Graphics2D g,String value,int x,int y,int width,int size) {
        Graphics2D t=(Graphics2D)g.create();
        t.setFont(FONT.deriveFont((float)size));
        FontMetrics fm=t.getFontMetrics();
        int length=fm.stringWidth(value);
        t.translate(x+width/2.0,y);
        t.scale(Math.min(1,width/(double)Math.max(1,length)),1);
        t.drawString(value,-length/2,(fm.getAscent()-fm.getDescent())/2);
        t.dispose();
    }
    public static BufferedImage draw(String route,String dest,String next,List<String> stops,boolean top,boolean alternate) {
        return draw(route,dest,next,stops,top,alternate,3);
    }

    private record Labels(String chinese, String english, String korean) {}
    private static final java.util.Map<String, Labels> LABELS = java.util.Map.of(
            "local", new Labels("普通", "Local", "보통"),
            "supsemi", new Labels("区间准急", "Suburban Semi-Express", "구간준급"),
            "rapidexp", new Labels("快速急行", "Rapid Express", "쾌속급행"),
            "exp", new Labels("急行", "Express", "급행"),
            "semi", new Labels("准急", "Semi-Express", "준급"),
            "supexp", new Labels("区间急行", "Suburban Express", "구간급행"),
            "charter", new Labels("包车", "Chartered", "전세"),
            "test", new Labels("试运行", "Test Run", "시운전"),
            "not", new Labels("回送", "NOT IN SERVICE", "회송"));

    public static BufferedImage draw(String route,String dest,String next,List<String> stops,boolean top,boolean alternate,int language) {
        BufferedImage im=new BufferedImage(576,256,BufferedImage.TYPE_INT_RGB);
        Graphics2D g=im.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING,RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setColor(PAPER);
        g.fillRect(0,0,576,im.getHeight());
        {
            String code = Vc60Board.serviceCode(route);
            if ("oneman".equals(code) || "onemanlocal".equals(code) || "onemanshuttle".equals(code)) {
                code = "local";
                route = "||{\"local\"}";
            }
            String service = switch (code) {
                case "supexp" -> "区間急行";
                case "charter" -> "貸切";
                case "test" -> "試運転";
                default -> Vc60Board.serviceName(route);
            };
            boolean charter = "charter".equals(code);
            String kana = Vc60Board.serviceKana(route);
            int left = service.isEmpty() ? 0 : 240;
            if (left > 0) {
                g.setColor(charter ? Color.BLACK : new Color(Vc60Board.serviceColor(route)));
                g.fillRect(0, 0, left, 38);
                g.setColor(Color.WHITE);
                Labels labels = LABELS.get(code);
                if (language == 3 || labels == null) {
                    text(g, service, 6, 19, 99, 30);
                    text(g, kana, 110, 21, 124, 21);
                } else {
                    String label = switch (language) {
                        case 0 -> labels.chinese();
                        case 1 -> labels.english();
                        case 2 -> labels.korean();
                        default -> kana;
                    };
                    text(g, label, 6, 19, left - 12, 30);
                }
            }
            g.setColor(INK);
            if (!charter && !"test".equals(code) && !"not".equals(code)) text(g,DEST_FORMAT[language].formatted(stationName(dest,language)),left+6,19,564-left,30);
        }
        {
            int bandStart=!top && next.equals("—") && stops.isEmpty()?64:38;
            g.translate(0,bandStart);
            g.setColor(new Color(0x101319));
            g.fillRect(0,0,576,50);
            g.setColor(Color.WHITE);
            text(g,NEXT_LABEL[language],4,25,100,22);
            text(g,stationName(next,language),109,25,456,43);
            if(!stops.isEmpty()){
                int cell=540/Math.max(4,stops.size());
                g.setColor(new Color(0xe5a721));
                g.fillRect(0,183,576,18);
                g.setColor(new Color(0x354697));
                g.fillPolygon(new int[]{1,15,24,15,1,10},new int[]{180,180,192,204,204,192},6);
                for(int i=0;i<stops.size();i++){
                    String station=stops.get(i);
                    int x=18+cell*i+cell/2;
                    g.setColor(i==0?new Color(0x26469a):INK);
                    String latin=english(station);
                    if(alternate && !latin.isBlank()){
                        Graphics2D angled = (Graphics2D)g.create();
                        angled.translate(x, 117);
                        angled.rotate(-3 * Math.PI / 8);
                        text(angled, latin, -58, 0, 116, 16);
                        angled.dispose();
                    }else{
                        String jp=visible(station);
                        int[] letters=jp.codePoints().toArray();
                        int step=Math.min(26,118/Math.max(1,letters.length));
                        for(int j=0;j<letters.length;j++)
                            text(g,Character.toString(letters[j]),x-22,117+(2*j-letters.length+1)*step/2,44,Math.max(1,step-1));
                    }
                    g.setColor(i==0?new Color(0x26469a):INK);
                    g.fillOval(x-7,185,14,14);
                    g.setColor(Color.WHITE);
                    g.fillOval(x-5,187,10,10);
                }
            }
        }
        g.dispose();
        return im.getSubimage(0,top?0:64,576,top?64:192);
    }
}
