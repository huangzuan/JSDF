package dev.ropeplatform;

import com.google.gson.JsonParser;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.imageio.ImageIO;
import net.fabricmc.fabric.api.resource.SimpleSynchronousResourceReloadListener;
import net.minecraft.resource.ResourceManager;
import net.minecraft.resource.Resource;
import net.minecraft.util.Identifier;
import org.mtr.mod.data.VehicleExtension;

final class DirectionSigns implements SimpleSynchronousResourceReloadListener {
    static final String PREFIX = "rope_sign:";
    private static final int HEIGHT = 144;
    private static final int STEPS = 16;
    private static final long STEP_NS = 30_000_000L;
    private record Panel(String service, String path, BufferedImage image, double destinationStart) {}
    private record Artwork(String key, BufferedImage image) {}
    private record Screen(long vehicle, String definition) {}
    private record Motion(Artwork previous, Artwork target, long start) {}
    private static final Map<String, Panel> PANELS = new HashMap<>();
    private static final Map<String, Map<String, Panel>> DEFINITIONS = new HashMap<>();
    private static final LinkedHashMap<String, Artwork> ARTWORK = new LinkedHashMap<>(32, .75f, true);
    private static final LinkedHashMap<Screen, Motion> MOTIONS = new LinkedHashMap<>(32, .75f, true);

    @Override
    public Identifier getFabricId() {
        return new Identifier("mtr_rope_platform_doors", "direction_signs");
    }

    @Override
    public void reload(ResourceManager manager) {
        long started = System.nanoTime();
        PANELS.clear();
        DEFINITIONS.clear();
        MOTIONS.clear();
        ARTWORK.clear();
        Vc60Texture.clearDirectionFrames();
        var images = new HashMap<Identifier, BufferedImage>();
        for (var file : manager.findResources("direction_signs", id -> id.getPath().endsWith(".json")).entrySet()) {
            var resource = file.getValue();
            String definition = resource.getResourcePackName() + " / assets/" + file.getKey().getNamespace()
                    + "/" + file.getKey().getPath();
            try (var reader = resource.getReader()) {
                var root = JsonParser.parseReader(reader);
                var entries = root.isJsonArray() ? root.getAsJsonArray() : new com.google.gson.JsonArray();
                if (root.isJsonObject()) entries.add(root);
                if (!root.isJsonArray() && !root.isJsonObject()) {
                    throw new IllegalArgumentException("方向幕定义应为 JSON 对象或数组");
                }
                for (int index = 0; index < entries.size(); index++) {
                    String id = "?";
                    String imagePath = "";
                    String imagePack = "";
                    try {
                        var data = entries.get(index).getAsJsonObject();
                        id = data.get("id").getAsString();
                        var name = data.get("name").getAsString();
                        imagePath = data.get("image").getAsString();
                        var path = new Identifier(imagePath);
                        imagePath = "assets/" + path.getNamespace() + "/" + path.getPath();
                        var image = images.get(path);
                        if (image == null) {
                            Resource source = manager.getResource(path)
                                    .orElseThrow(() -> new java.io.FileNotFoundException(path.toString()));
                            imagePack = source.getResourcePackName();
                            try (var stream = source.getInputStream()) {
                                var decoded = ImageIO.read(stream);
                                if (decoded == null) throw new IOException("无法识别图片格式");
                                image = new BufferedImage(432, HEIGHT, BufferedImage.TYPE_INT_RGB);
                                Graphics2D graphics = image.createGraphics();
                                graphics.drawImage(decoded, 0, 0, image.getWidth(), image.getHeight(), null);
                                graphics.dispose();
                                images.put(path, image);
                            }
                        }
                        double start = data.has("destinationStart") ? data.get("destinationStart").getAsDouble() : -1;
                        PANELS.put(id, new Panel(name, path.toString(), image, start));
                    } catch (IOException | RuntimeException exception) {
                        RopeDoors.LOG.error("╳ SIGNS │ {} · 条目 #{} · ID={} · 图片包={} · 图片={} · {}",
                                definition, index + 1, id, imagePack, imagePath, exception.toString());
                    }
                }
            } catch (IOException | RuntimeException exception) {
                RopeDoors.LOG.error("╳ SIGNS │ {} · {}", definition, exception.toString());
            }
        }
        RopeDoors.LOG.info("     ╰─● SIGNS │ 方向幕加载完成 · {} 个样式 / {} 张图片 · {} ms",
                PANELS.size(), images.size(), (System.nanoTime() - started) / 1_000_000);
    }

    private static Artwork artwork(Panel panel, String route, String dest, boolean side, boolean roll) {
        if (!(panel.destinationStart >= 0 && panel.destinationStart < 1) || dest.isBlank()) {
            return new Artwork(panel.path, panel.image);
        }
        String key = panel.path + "|" + panel.destinationStart + "|" + side + "|" + roll + "|" + route + "|" + dest;
        Artwork cached = ARTWORK.get(key);
        if (cached != null) return cached;
        var text = roll ? Vc60Board.drawRollsign(route, dest) : Vc60Board.draw(route, dest, side, false);
        int from = (int) Math.round(panel.destinationStart * text.getWidth());
        int to = (int) Math.round(panel.destinationStart * panel.image.getWidth());
        var merged = new BufferedImage(panel.image.getWidth(), HEIGHT, BufferedImage.TYPE_INT_RGB);
        Graphics2D graphics = merged.createGraphics();
        graphics.drawImage(panel.image, 0, 0, null);
        graphics.drawImage(text, to, 0, merged.getWidth(), HEIGHT,
                from, 0, text.getWidth(), text.getHeight(), null);
        graphics.dispose();
        Artwork result = new Artwork(key, merged);
        ARTWORK.put(key, result);
        if (ARTWORK.size() > 64) ARTWORK.remove(ARTWORK.keySet().iterator().next());
        return result;
    }

    static org.mtr.mapping.holder.Identifier select(VehicleExtension vehicle, String definition,
                                                    String service, String route, String destination, boolean side, boolean roll) {
        var panels = DEFINITIONS.computeIfAbsent(definition, ids -> {
            var result = new HashMap<String, Panel>();
            for (String id : ids.split(",")) {
                Panel panel = PANELS.get(id.strip());
                if (panel != null) result.putIfAbsent(panel.service, panel);
            }
            return result;
        });
        Panel panel = panels.get(service);
        if (panel == null) return null;
        Artwork target = artwork(panel, route, destination, side, roll);
        Artwork previous = target;
        int offset = 0;
        if (roll) {
            long now = System.nanoTime();
            var screen = new Screen(vehicle.getId(), definition);
            var motion = MOTIONS.get(screen);
            if (motion == null || !motion.target.key.equals(target.key)) {
                motion = new Motion(motion == null ? target : motion.target, target, now);
                MOTIONS.put(screen, motion);
                if (MOTIONS.size() > 512) MOTIONS.remove(MOTIONS.keySet().iterator().next());
            }
            int step = (int) Math.min(STEPS, (now - motion.start) / STEP_NS);
            if (step < STEPS && !motion.previous.key.equals(target.key)) {
                previous = motion.previous;
                offset = step * HEIGHT / STEPS;
            }
        }
        return Vc60Texture.directionFrame(previous.key, previous.image, target.key, target.image, offset);
    }
}
