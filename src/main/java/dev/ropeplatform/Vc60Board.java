package dev.ropeplatform;

import java.awt.*;
import java.awt.image.BufferedImage;
import java.util.regex.Pattern;

/** Pure rasterizer, also used for the preview and headless checks. */
public final class Vc60Board {
    private record Service(String code,String jp,String en,String kana,int rgb) {}
    private static final Service[] SERVICES = {
        new Service("local","普通","LOCAL","ふつう",0x1966DA),
        new Service("supsemi","区間準急","Sub.S.","くかんじゅんきゅう",0x16A54A),
        new Service("rapidexp","快速急行","Rapid Exp.","かいそくきゅうこう",0xF32935),
        new Service("exp","急行","Exp.","きゅうこう",0xFA6D15),
        new Service("semi","準急","Semi.","じゅんきゅう",0x16A54A),
        new Service("supexp","区间急行","Sub.Exp.","くかんきゅうこう",0xFA6D15),
        new Service("oneman","ワンマン","One-man","わんまん",0x00846C),
        new Service("onemanlocal","ワンマン普通","One-man Local","わんまんふつう",0x1966DA),
        new Service("onemanshuttle","ワンマン普通","One-man Local","わんまんふつう",0x1966DA),
        new Service("charter","贷切","Charter","かしきり",0xAD3270),
        new Service("test","试运行","Test","しうんてん",0),
        new Service("not","回送","","かいそう",0)
    };
    private static final Pattern TAG=Pattern.compile("\\{\\s*\"([a-z]+)\"\\s*\\}\\s*\\z");
    private static final String SEMI_LED_ENGLISH = "Semi-Exp.";
    private static final Font FONT = chooseFont();
    private static Font chooseFont() {
        for (String name : new String[]{"Hiragino Sans","Yu Gothic","Noto Sans CJK JP","Dialog"}) {
            Font f=new Font(name,Font.BOLD,21);
            if(f.canDisplayUpTo("大阪上本町急行回送")==-1) return f;
        }
        return new Font("Dialog",Font.BOLD,21);
    }
    private static void label(Graphics2D g,String text,int left,int width,int color) {
        if(text.isBlank())return;
        Graphics2D t=(Graphics2D)g.create();
        t.setFont(FONT.canDisplayUpTo(text)<0?FONT:new Font("Dialog",Font.BOLD,21));
        FontMetrics fm=t.getFontMetrics();
        int w=Math.max(1,fm.stringWidth(text));
        t.translate(left+width/2.0,12);
        t.scale(Math.min(1,(width-2.0)/w),1);
        t.setColor(new Color(color));
        t.drawString(text,-w/2,(fm.getAscent()-fm.getDescent())/2);
        t.dispose();
    }
    private static void fitGlyphs(Graphics2D g, String text, int x, int y, int width, int height) {
        fitGlyphs(g, text, x, y, width, height, Color.WHITE);
    }

    private static void fitGlyphs(Graphics2D g, String text, int x, int y, int width, int height, Color color) {
        fitGlyphs(g, text, x, y, width, height, color, false);
    }

    private static void fitGlyphs(Graphics2D g, String text, int x, int y, int width, int height, Color color, boolean proportional) {
        Font font = FONT.canDisplayUpTo(text) < 0 ? FONT : new Font("Dialog", Font.BOLD, 21);
        Shape outline = font.createGlyphVector(g.getFontRenderContext(), text).getOutline();
        var bounds = outline.getBounds2D();
        if (bounds.isEmpty()) return;
        var transform = new java.awt.geom.AffineTransform();
        double scaleX = width / bounds.getWidth();
        double scaleY = height / bounds.getHeight();
        if (proportional) scaleX = scaleY = Math.min(scaleX, scaleY);
        transform.translate(x + (width - bounds.getWidth() * scaleX) / 2,
                y + (height - bounds.getHeight() * scaleY) / 2);
        transform.scale(scaleX, scaleY);
        transform.translate(-bounds.getX(), -bounds.getY());
        g.setColor(color);
        g.fill(transform.createTransformedShape(outline));
    }

    static BufferedImage drawRollsign(String route, String destination) {
        int width = 144;
        var image = new BufferedImage(width * 3, 144, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = image.createGraphics();
        g.scale(3, 3);
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        Color paper = new Color(0xF2F0DE);
        Color ink = new Color(0x171817);
        g.setColor(paper);
        g.fillRect(0, 0, width, 48);
        String[] names = destination.split("\\|", -1);
        String japanese = names[0].strip();
        String english = names.length > 1 ? names[1].strip().toUpperCase(java.util.Locale.ROOT) : "";
        String code = serviceCode(route);
        int split = 0;
        if ("not".equals(code) || japanese.equals("回送")) {
            fitGlyphs(g, "回", 18, 5, 27, 26, ink, true);
            fitGlyphs(g, "送", width - 45, 5, 27, 26, ink, true);
            fitGlyphs(g, "NOT IN SERVICE", 24, 34, width - 48, 8, ink, true);
            g.dispose();
            return image;
        } else if ("test".equals(code)) {
            fitGlyphs(g, "試　運　転", 10, 6, width - 20, 25, ink, true);
            fitGlyphs(g, "T E S T   R U N", 12, 34, width - 24, 8, ink, true);
            g.dispose();
            return image;
        } else if ("charter".equals(code)) {
            fitGlyphs(g, "貸", 18, 7, 26, 25, ink, true);
            fitGlyphs(g, "切", width - 44, 7, 26, 25, ink, true);
            fitGlyphs(g, "C H A R T E R", 20, 34, width - 40, 8, ink, true);
            g.dispose();
            return image;
        } else {
            for (Service service : SERVICES) {
                if (!service.code.equals(code)) continue;
                split = width * 2 / 5;
                Color serviceColor = switch (code) {
                    case "rapidexp" -> new Color(0xBA242B);
                    case "supsemi" -> new Color(0x246147);
                    default -> new Color(service.rgb);
                };
                g.setColor(serviceColor);
                g.fillRect(0, 0, split, 48);
                if ("oneman".equals(code)) {
                    g.setColor(paper);
                    g.fillRect(0, 0, split, 48);
                    fitGlyphs(g, "ワンマン", 5, 5, split - 10, 29, new Color(0x285339), true);
                } else if ("onemanlocal".equals(code) || "onemanshuttle".equals(code)) {
                    g.setColor(paper);
                    g.fillRect(0, 0, split, 48);
                    g.setColor(new Color(0x17386E));
                    g.fillRect(5, 18, split - 10, 26);
                    fitGlyphs(g, "ワンマン", 5, 5, split - 10, 10, new Color(0x285339), true);
                    fitGlyphs(g, "普　通", 9, 21, split - 18, 11, paper, true);
                    fitGlyphs(g, "LOCAL", 8, 34, split - 16, 7, paper, true);
                } else if ("rapidexp".equals(code)) {
                    int stack = split - 15;
                    fitGlyphs(g, "快速", 4, 4, stack - 6, 30, paper);
                    g.setColor(paper);
                    g.fillRect(stack, 4, 10, 30);
                    fitGlyphs(g, "急", stack + 1, 6, 8, 12, serviceColor, true);
                    fitGlyphs(g, "行", stack + 1, 20, 8, 12, serviceColor, true);
                    fitGlyphs(g, "RAPID EXP.", 4, 37, split - 8, 8, paper, true);
                } else if ("supexp".equals(code) || "supsemi".equals(code)) {
                    g.setColor(paper);
                    g.fillRect(5, 4, 14, 31);
                    fitGlyphs(g, "区", 7, 6, 10, 12, serviceColor);
                    fitGlyphs(g, "間", 7, 20, 10, 12, serviceColor);
                    boolean semi = "supsemi".equals(code);
                    fitGlyphs(g, semi ? "準急" : "急行", 22, 4, split - 27, 31, paper);
                    fitGlyphs(g, semi ? "SUB. SEMI-EXP." : "SUB. EXP.", 5, 38, split - 10, 8, paper);
                } else {
                    fitGlyphs(g, service.jp, 5, 5, split - 10, service.en.isBlank() ? 38 : 29, paper);
                    if (!service.en.isBlank()) {
                        fitGlyphs(g, service.en.toUpperCase(java.util.Locale.ROOT), 8, 38, split - 16, 8, paper);
                    }
                }
                break;
            }
        }
        fitGlyphs(g, japanese, split + 6, 4, width - split - 12, english.isEmpty() ? 40 : 30, ink);
        if (!english.isEmpty()) {
            fitGlyphs(g, english, split + 6, 37, width - split - 12, 9, ink, "oneman".equals(code));
        }
        g.dispose();
        return image;
    }

    static BufferedImage scrollRollsign(BufferedImage previous, BufferedImage next, int offset) {
        int height = next.getHeight();
        if (offset <= 0) return previous;
        if (offset >= height) return next;
        var frame = new BufferedImage(next.getWidth(), height, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = frame.createGraphics();
        g.drawImage(previous, 0, -offset, null);
        g.drawImage(next, 0, height - offset, null);
        g.dispose();
        return frame;
    }
    // Only a single, explicitly quoted tag in the hidden route note is valid.
    public static String serviceCode(String route) {
        String tag = trainServiceTag(route);
        for (Service service : SERVICES) if (service.code.equals(tag)) return tag;
        return "";
    }

    static String trainServiceTag(String route) {
        String tag = serviceTag(route);
        return switch (tag) {
            case "kaiun" -> "exp";
            case "sakura" -> "rapidexp";
            default -> tag;
        };
    }

    static String serviceTag(String route) {
        if(route==null)return "";
        int sep=route.indexOf("||");
        if(sep<0)return "";
        int pos=route.indexOf('{',sep+2);
        if(pos<0 || route.indexOf('}',sep+2)<pos)return "";
        var tag=TAG.matcher(route).region(pos,route.length());
        if(!tag.matches())return "";
        return tag.group(1);
    }

    static String serviceKana(String route) {
        String code = serviceCode(route);
        for (Service service : SERVICES) {
            if (service.code.equals(code)) return service.kana;
        }
        return "";
    }

    static int serviceColor(String route) {
        String code=serviceCode(route);
        for(Service service:SERVICES)if(service.code.equals(code))return service.rgb;
        return 0x142b49;
    }

    public static String serviceName(String route) {
        return serviceName(route, false);
    }

    static String serviceName(String route, boolean english) {
        String code=serviceCode(route);
        for(Service service:SERVICES)if(service.code.equals(code))return english ? service.en : service.jp;
        return "";
    }

    public static String terminal(boolean onRoute,String lastStop,String fallback) {
        if(!onRoute)return "回送";
        String value=lastStop==null || lastStop.isBlank()?fallback:lastStop;
        if(value==null || value.isBlank())return "回送";
        int hidden=value.indexOf("||");
        String visible=hidden<0?value:value.substring(0,hidden);
        return visible.isBlank()?"回送":visible;
    }

    private static final Pattern STATION_NUMBER = Pattern.compile("[A-Za-z](?:[0-9]{2})?");

    private static java.util.List<String> stationNumbers(String value) {
        int pos = value.indexOf("||");
        if (pos < 0) return java.util.List.of();
        String suffix = value.substring(pos + 2).strip();
        if (!suffix.startsWith("[")) return java.util.List.of();
        try {
            var array = com.google.gson.JsonParser.parseString(suffix).getAsJsonArray();
            var numbers = new java.util.ArrayList<String>(2);
            for (var entry : array) {
                if (!entry.isJsonPrimitive()) continue;
                String code = entry.getAsString().toUpperCase(java.util.Locale.ROOT);
                if (STATION_NUMBER.matcher(code).matches() && !numbers.contains(code)) numbers.add(code);
                if (numbers.size() == 2) break;
            }
            return numbers;
        } catch (com.google.gson.JsonParseException | IllegalStateException ex) {
            return java.util.List.of();
        }
    }

    static String ledTerminal(boolean running, String last, String fallback, String routeNumber, String routeName) {
        String visible = terminal(running, last, fallback);
        if ("回送".equals(visible)) return visible;
        String source = last == null || last.isBlank() ? fallback : last;
        String number = displayNumber(source, routeNumber, routeName);
        return number.isEmpty() ? visible : visible + "||[\"" + number + "\"]";
    }

    static String displayNumber(String source, String routeNumber, String routeName) {
        if (source == null) return "";
        var numbers = stationNumbers(source);
        if (numbers.isEmpty()) return "";
        String prefix = routeNumber == null ? "" : routeNumber.strip().toUpperCase(java.util.Locale.ROOT);
        boolean letterOnly = prefix.matches("[A-Z]");
        if (!prefix.matches("[A-Z][0-9]*")) {
            String name = routeName == null ? "" : routeName.split("\\|", 2)[0];
            if (name.contains("奈良線") || name.contains("難波線")) prefix = "A";
            else if (name.contains("京都線") || name.contains("橿原線")) prefix = "B";
            else prefix = "";
        }
        for (String number : numbers) {
            if (prefix.isEmpty() ? numbers.size() == 1 : number.charAt(0) == prefix.charAt(0)) {
                return letterOnly ? prefix : number;
            }
        }
        return "";
    }

    public static BufferedImage draw(String route,String destination,boolean side,boolean alternate) {
        return draw(route, destination, side, alternate ? 1 : 0);
    }

    static BufferedImage draw(String route,String destination,boolean side,int page) {
        int w=side?96:72;
        BufferedImage grid=new BufferedImage(w*2,48,BufferedImage.TYPE_INT_RGB);
        Graphics2D g=grid.createGraphics();
        g.scale(2,2);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING,RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        var numbers = stationNumbers(destination);
        int hidden = destination.indexOf("||");
        if (hidden >= 0) destination = destination.substring(0, hidden);
        String[] names=destination.split("\\|",-1);
        boolean latin=page == 1 && names.length>1 && !names[1].isBlank();
        boolean chinese=side && page == 2 && names.length>2 && !names[2].isBlank();
        String dest=names[latin?1:chinese?2:0].strip();
        if(dest.isEmpty())dest="回送";
        int split=0;
        String selected=serviceName(route);
        String code = serviceCode(route);
        if ("oneman".equals(code) || "onemanlocal".equals(code) || "onemanshuttle".equals(code)) selected = "普通";
        if ("not".equals(code) || dest.equals("回送")) {
            fitGlyphs(g, page == 1 ? "NOT IN SERVICE" : "回送", 3, 2, w - 6, 20);
            dest = "";
        } else if ("test".equals(code)) {
            fitGlyphs(g, page == 1 ? "Test Run" : "試運転", 3, 2, w - 6, 20);
            dest = "";
        } else if ("charter".equals(code)) {
            fitGlyphs(g, page == 1 ? "Charter" : "貸切", 3, 2, w - 6, 20);
            dest = "";
        } else if(!dest.equals("試運転")) for(Service service:SERVICES) {
            if(!selected.equals(service.jp))continue;
            split=side?38:30;
            g.setColor(new Color(service.rgb));
            g.fillRect(0,1,split,22);
            if (service.code.equals("supsemi") && latin) {
                fitGlyphs(g, "Sub.", 8, 2, split - 16, 9);
                fitGlyphs(g, "Semi-Exp.", 2, 12, split - 4, 10);
            } else if (service.code.equals("rapidexp") && latin) {
                fitGlyphs(g, "Rapid", 3, 2, split - 6, 10);
                fitGlyphs(g, "Exp.", 6, 13, split - 12, 9);
            } else if (service.code.equals("rapidexp")) {
                int stackWidth = 10;
                int stackX = split - stackWidth - 1;
                fitGlyphs(g, "快速", 1, 2, stackX - 2, 20);
                fitGlyphs(g, "急", stackX, 2, stackWidth, 9);
                fitGlyphs(g, "行", stackX, 13, stackWidth, 9);
            } else if (!latin && (service.code.equals("supexp") || service.code.equals("supsemi"))) {
                fitGlyphs(g, "区", 1, 2, 10, 9);
                fitGlyphs(g, "間", 1, 13, 10, 9);
                fitGlyphs(g, service.code.equals("supsemi") ? "準急" : "急行", 13, 2, split - 14, 20);
            } else {
                String english = service.code.equals("semi") ? SEMI_LED_ENGLISH : service.en;
                label(g,latin?english:service.jp,0,split,0xFFFFFF);
            }
            break;
        }
        if (!dest.isEmpty() && !numbers.isEmpty()) {
            int badge = side ? 19 : 16;
            g.setColor(new Color(0x174493));
            for (int i = 0; i < numbers.size(); i++) {
                int top = numbers.size() == 1 ? 6 : 1 + i * 11;
                int height = numbers.size() == 1 ? 12 : 10;
                g.fillRect(w - badge, top, badge - 1, height);
                fitGlyphs(g, numbers.get(i), w - badge + 1, top + 2, badge - 3, height - 4);
            }
            label(g, dest, split, w - split - badge, 0xFFF6E6);
        } else {
            label(g,dest,split,w-split,0xFFF6E6);
        }
        g.dispose();
        BufferedImage out=new BufferedImage(w*6,144,BufferedImage.TYPE_INT_RGB);
        for(int y=0;y<48;y++)for(int x=0;x<w*2;x++){
            int c=grid.getRGB(x,y)&0xFFFFFF;
            for(int j=0;j<3;j++)for(int i=0;i<3;i++)
                out.setRGB(3*x+i,3*y+j,i==2||j==2?(c&0xfcfcfc)>>2:c==0?0x161C21:c);
        }
        return out;
    }
}
