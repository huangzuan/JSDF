package dev.ropeplatform;

import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;

public class PreviewRapidExpress {
    public static void main(String[] args) throws Exception {
        if (args.length > 1 && args[1].equals("scroll")) {
            var previous = Vc60Board.drawRollsign("大阪線||{\"local\"}", "高安|Takayasu");
            var next = Vc60Board.drawRollsign("大阪線||{\"exp\"}", "大阪難波|Osaka-Namba");
            var sheet = new BufferedImage(432, 612, BufferedImage.TYPE_INT_RGB);
            var panels = sheet.createGraphics();
            int[] offsets = {0, 48, 96, 144};
            for (int i = 0; i < offsets.length; i++) {
                panels.drawImage(Vc60Board.scrollRollsign(previous, next, offsets[i]), 0, i * 156, null);
            }
            panels.dispose();
            ImageIO.write(sheet, "png", new File(args[0]));
            return;
        }
        if (args.length > 1 && args[1].equals("charter")) {
            var sheet = new BufferedImage(1164, 300, BufferedImage.TYPE_INT_RGB);
            var panels = sheet.createGraphics();
            for (int page = 0; page < 2; page++) {
                String route = "大阪線||{\"charter\"}";
                panels.drawImage(Vc60Board.draw(route, "大阪難波", false, page), page * 588, 0, null);
                panels.drawImage(Vc60Board.draw(route, "大阪難波", true, page), page * 588, 156, null);
            }
            panels.dispose();
            ImageIO.write(sheet, "png", new File(args[0]));
            return;
        }
        if (args.length > 1 && (args[1].equals("all") || args[1].equals("comparison") || args[1].equals("rollsign-all"))) {
            boolean rollsign = args[1].equals("rollsign-all");
            String[] codes = args[1].equals("comparison")
                    ? new String[]{"supsemi", "supexp", "rapidexp"}
                    : new String[]{"local", "supsemi", "semi", "supexp", "exp", "rapidexp",
                            "oneman", "onemanlocal", "charter", "test", "not", "onemanshuttle"};
            var sheet = new BufferedImage(rollsign ? 876 : 1020, codes.length * 156 - 12, BufferedImage.TYPE_INT_RGB);
            var panels = sheet.createGraphics();
            for (int i = 0; i < codes.length; i++) {
                String route = "大阪線||{\"" + codes[i] + "\"}";
                String destination = rollsign && codes[i].equals("supsemi")
                        ? "大和西大寺|Yamato-Saidaiji" : rollsign && codes[i].equals("oneman")
                        ? "王　寺|Oji" : rollsign && codes[i].equals("onemanlocal")
                        ? "賢島|Kashikojima" : rollsign && codes[i].equals("rapidexp")
                        ? "鳥羽|Toba" : rollsign && codes[i].equals("onemanshuttle")
                        ? "道明寺 ↔ 柏原|Domyoji  Kashiwara" : "大阪難波|Osaka-Namba";
                if (rollsign) {
                    var sign = Vc60Board.drawRollsign(route, destination);
                    panels.drawImage(sign, 0, i * 156, null);
                    panels.drawImage(sign, 444, i * 156, null);
                } else {
                    panels.drawImage(Vc60Board.draw(route, destination, false, 0), 0, i * 156, null);
                    panels.drawImage(Vc60Board.draw(route, destination, true, 1), 444, i * 156, null);
                }
            }
            panels.dispose();
            ImageIO.write(sheet, "png", new File(args[0]));
            return;
        }
        if (args.length > 1 && args[1].equals("rollsign")) {
            var board = Vc60Board.drawRollsign("南大阪線||{\"supexp\"}",
                    "橿原神宮前|Kashiharajingu-mae");
            ImageIO.write(board, "png", new File(args[0]));
            return;
        }
        var preview = new BufferedImage(576, 456, BufferedImage.TYPE_INT_RGB);
        var graphics = preview.createGraphics();
        String route = "大阪線||{\"rapidexp\"}";
        String destination = "大阪難波|Osaka-Namba|大阪难波";
        if (args.length > 1) {
            boolean express = !args[1].equals("english");
            if (express) {
                route = args[1].equals("supexp") ? "大阪線||{\"supexp\"}" : "大阪線||{\"exp\"}";
                destination = "五十鈴川|Isuzugawa";
            }
            graphics.dispose();
            var english = new BufferedImage(576, 300, BufferedImage.TYPE_INT_RGB);
            var panels = english.createGraphics();
            panels.drawImage(Vc60Board.draw(route, destination, false, express ? 0 : 1), 0, 0, null);
            panels.drawImage(Vc60Board.draw(route, destination, true, 1), 0, 156, null);
            panels.dispose();
            ImageIO.write(english, "png", new File(args[0]));
            return;
        }
        for (int page = 0; page < 3; page++) {
            graphics.drawImage(Vc60Board.draw(route, destination, true, page), 0, page * 156, null);
        }
        graphics.dispose();
        ImageIO.write(preview, "png", new File(args[0]));
    }
}
