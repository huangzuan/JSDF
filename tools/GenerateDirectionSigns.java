package dev.ropeplatform;

import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;

/** Generate the initial editable PNG panels using the existing train sign artwork. */
public final class GenerateDirectionSigns {
    public static void main(String[] args) throws Exception {
        var assets = Path.of(args[0]);
        var textures = assets.resolve("textures/direction_signs");
        var definitions = assets.resolve("direction_signs");
        Files.createDirectories(textures);
        Files.createDirectories(definitions);
        var entries = new java.util.ArrayList<String>();
        for (String mode : new String[] {"roll_front", "roll_side", "led_front", "led_side"}) {
            for (String service : new String[] {"local", "supsemi", "rapidexp", "exp", "semi", "supexp",
                    "oneman", "onemanlocal", "onemanshuttle", "charter", "test", "not"}) {
                String id = "default_" + service + "_" + mode;
                String route = "||{\"" + service + "\"}";
                String destination = service.equals("not") ? "回送" : "\u200b";
                var image = mode.startsWith("roll")
                        ? Vc60Board.drawRollsign(route, destination)
                        : Vc60Board.draw(route, destination, mode.endsWith("_side"), false);
                ImageIO.write(image, "png", textures.resolve(id + ".png").toFile());
                boolean hasDestination = !java.util.Set.of("not", "test", "charter").contains(service);
                double start = mode.startsWith("roll") ? 57.0/144
                        : mode.endsWith("_side") ? 38.0/96 : 30.0/72;
                String overlay = hasDestination ? ",\"destinationStart\":" + start : "";
                entries.add("  {\"id\":\"" + id + "\",\"name\":\"" + service
                        + "\",\"image\":\"kintetsu_signs:textures/direction_signs/" + id + ".png\"" + overlay + "}");
            }
        }
        Files.writeString(definitions.resolve("defaults.json"), "[\n" + String.join(",\n", entries) + "\n]\n");
    }
}
