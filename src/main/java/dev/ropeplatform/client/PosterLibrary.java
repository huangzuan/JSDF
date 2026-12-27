package dev.ropeplatform.client;

import com.google.gson.JsonParser;
import net.fabricmc.fabric.api.resource.SimpleSynchronousResourceReloadListener;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;
import org.mtr.mapping.holder.Direction;
import org.mtr.mapping.mapper.GraphicsHolder;
import org.mtr.mod.client.IDrawing;
import org.mtr.mod.render.MainRenderer;
import org.mtr.mod.render.QueuedRenderLayer;
import org.mtr.mod.render.StoredMatrixTransformations;
import org.slf4j.LoggerFactory;

import java.util.concurrent.CompletableFuture;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Full-resolution artwork over the existing interior poster frames. */
public final class PosterLibrary implements SimpleSynchronousResourceReloadListener {
    private record Layout(String model, String properties) {}
    record Board(float x, float y, float z, float width, float height, int yaw, int slot) {}
    private static final Map<String, Layout> vehicles = new HashMap<>();
    private static final Map<Layout, CompletableFuture<List<Board>>> layouts = new HashMap<>();
    private static final List<org.mtr.mapping.holder.Identifier> library = new ArrayList<>();
    private static final List<org.mtr.mapping.holder.Identifier> deer = new ArrayList<>();
    private static final java.util.Set<String> failures = new java.util.HashSet<>();
    private static ResourceManager resources;

    @Override
    public Identifier getFabricId() {
        return new Identifier("mtr_rope_platform_doors", "posters");
    }

    @Override
    public void reload(ResourceManager manager) {
        resources = manager;
        failures.clear();
        layouts.values().forEach(task -> task.cancel(false));
        layouts.clear();
        vehicles.clear();
        library.clear();
        deer.clear();
        manager.findResources("textures/posters", id -> id.getPath().endsWith(".png"))
                .keySet().stream().sorted().forEach(id -> {
                    var target = id.getPath().startsWith("textures/posters/deer/") ? deer : library;
                    var file = manager.getResource(id).orElseThrow();
                    try (var stream = file.getInputStream();
                         var image = net.minecraft.client.texture.NativeImage.read(stream)) {
                        target.add(new org.mtr.mapping.holder.Identifier(id.toString()));
                    } catch (Exception ex) {
                        LoggerFactory.getLogger("JSDF").error("╳ POSTERS │ {} / assets/{}/{} · {}",
                                file.getResourcePackName(), id.getNamespace(), id.getPath(), ex.toString());
                    }
                });
        for (var file : manager.getAllResources(new Identifier("mtr", "mtr_custom_resources.json"))) {
            try (var reader = file.getReader()) {
                var root = JsonParser.parseReader(reader).getAsJsonObject();
                if (!root.has("vehicles")) continue;
                for (var value : root.getAsJsonArray("vehicles")) {
                    var car = value.getAsJsonObject();
                    if (!car.has("models") || !car.has("id")) continue;
                    String id = car.get("id").getAsString();
                    if (!id.startsWith("kintetsu_")) continue;
                    for (var item : car.getAsJsonArray("models")) {
                        var model = item.getAsJsonObject();
                        if (!model.has("modelResource") || !model.has("modelPropertiesResource")) continue;
                        String path = model.get("modelResource").getAsString();
                        if (path.endsWith(".bbmodel") && !path.startsWith("kintetsu_ads:")) {
                            vehicles.put(id, new Layout(path, model.get("modelPropertiesResource").getAsString()));
                            break;
                        }
                    }
                }
            } catch (Exception ex) {
                LoggerFactory.getLogger("JSDF").error("╳ POSTERS │ {} / assets/mtr/mtr_custom_resources.json · {}",
                        file.getResourcePackName(), ex.toString());
            }
        }
        LoggerFactory.getLogger("JSDF").info("     ╰─● POSTERS │ 普通广告 {} 张 · 鹿列车 {} 张", library.size(), deer.size());
    }

    private static List<Board> load(ResourceManager resources, Layout layout) {
        var boards = new ArrayList<Board>();
        try (var model = resources.getResource(new Identifier(layout.model)).orElseThrow().getReader();
             var props = resources.getResource(new Identifier(layout.properties)).orElseThrow().getReader()) {
            var settings = JsonParser.parseReader(props).getAsJsonObject();
            float offset = settings.has("modelYOffset") ? settings.get("modelYOffset").getAsFloat() : 0;
            int slot = 0;
            for (var item : JsonParser.parseReader(model).getAsJsonObject().getAsJsonArray("elements")) {
                var element = item.getAsJsonObject();
                if (!"inside".equals(element.get("name").getAsString())) continue;
                var from = element.getAsJsonArray("from");
                var to = element.getAsJsonArray("to");
                float x = from.get(0).getAsFloat(), y = from.get(1).getAsFloat(), z = from.get(2).getAsFloat();
                float right = to.get(0).getAsFloat(), top = to.get(1).getAsFloat(), end = to.get(2).getAsFloat();
                if (x == -9 && right == 9 && y == 29 && top == 35) {
                    boards.add(new Board(0, -top/16-offset, (z-.1F)/16, 18F/16, 6F/16, 0, slot));
                    boards.add(new Board(0, -top/16-offset, (end+.1F)/16, 18F/16, 6F/16, 180, slot++));
                } else if (Math.abs(x+right)>30 && ((y==33 && top==36 && end-z==16)
                        || (y==35 && top==37 && end-z==18))) {
                    boolean positive = x>0;
                    boards.add(new Board(-(positive ? x-.1F : right+.1F)/16, -top/16-offset,
                            (z+end)/32, (end-z)/16, (top-y)/16, positive ? 90 : -90, slot++));
                }
            }
        } catch (Exception ex) {
            LoggerFactory.getLogger("JSDF").error("╳ POSTERS │ {} / {} · {}", layout.model, layout.properties, ex.toString());
        }
        return List.copyOf(boards);
    }

    static List<Board> boards(String car) {
        var layout = vehicles.get(car);
        if (layout == null) return List.of();
        ResourceManager manager = resources;
        return layouts.computeIfAbsent(layout, key -> CompletableFuture.supplyAsync(
                () -> load(manager, key), net.minecraft.util.Util.getMainWorkerExecutor())).getNow(List.of());
    }

    static org.mtr.mapping.holder.Identifier artwork(String car, int seed, int slot) {
        var pool = car.startsWith("kintetsu_1026_vh27_") || car.startsWith("kintetsu_1026_vh29_") ? deer : library;
        return pool.isEmpty() ? null : pool.get(Math.floorMod(seed + slot, pool.size()));
    }

    public static void queue(String car, long vehicle, int index, StoredMatrixTransformations transforms) {
        int seed = Long.hashCode(vehicle) * 31 + index;
        for (var board : boards(car)) {
            var image = artwork(car, seed, board.slot);
            if (image == null) {
                String pool = car.startsWith("kintetsu_1026_vh27_") || car.startsWith("kintetsu_1026_vh29_")
                        ? "textures/posters/deer/" : "textures/posters/";
                if (failures.add(pool)) LoggerFactory.getLogger("JSDF").error(
                        "╳ POSTERS │ {} · {} 没有可用广告图片", car, pool);
                continue;
            }
            MainRenderer.scheduleRender(image, false, QueuedRenderLayer.INTERIOR, (graphics, position) -> {
                try {
                    transforms.transform(graphics, position);
                } catch (RuntimeException ex) {
                    report(car, board, image, ex);
                    return;
                }
                try {
                graphics.translate(board.x, board.y, board.z);
                graphics.rotateYDegrees(board.yaw);
                IDrawing.drawTexture(graphics, -board.width/2, 0, board.width, board.height,
                        0, 0, 1, 1, Direction.UP, 0xFFFFFFFF, GraphicsHolder.getDefaultLight());
                } catch (RuntimeException ex) {
                    report(car, board, image, ex);
                } finally {
                    graphics.pop();
                }
            });
        }
    }

    private static void report(String car, Board board, org.mtr.mapping.holder.Identifier image, RuntimeException ex) {
        String path = image.getNamespace() + ":" + image.getPath();
        if (failures.add(car + "/" + board.slot + "/" + path)) {
            LoggerFactory.getLogger("JSDF").error("╳ POSTERS │ {} · 广告位 #{} · {} · {}",
                    car, board.slot + 1, path, ex.toString());
        }
    }
}
