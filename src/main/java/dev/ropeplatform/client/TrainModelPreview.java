package dev.ropeplatform.client;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.BufferBuilder;
import net.minecraft.client.render.BufferRenderer;
import net.minecraft.client.render.GameRenderer;
import net.minecraft.client.render.Tessellator;
import net.minecraft.client.render.VertexFormat;
import net.minecraft.client.render.VertexFormats;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;
import org.joml.Vector3f;
import org.mtr.libraries.com.google.gson.JsonArray;
import org.mtr.libraries.com.google.gson.JsonObject;
import org.mtr.libraries.com.google.gson.JsonParser;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Cached Blockbench geometry rendered in the GUI using the installed vehicle atlas. */
public final class TrainModelPreview {
    private record Quad(Vector3f[] points, float[] uv, float shade, boolean glass) {}
    private record Part(Identifier texture, List<Quad> quads) {}
    private record Mesh(List<Part> parts, String error) {}
    private final Map<Identifier, Identifier> textures = new LinkedHashMap<>(12, .75F, true);
    private int textureIndex;
    private final MtrModelPreview mtrPreview = new MtrModelPreview();
    private final Map<String, Mesh> cache = new LinkedHashMap<>(8, .75F, true) {
        @Override protected boolean removeEldestEntry(Map.Entry<String, Mesh> entry) { return size() > 8; }
    };

    public String render(DrawContext context, TrainLibrary.Car car, int x, int y, int width, int height,
                         float yaw, float pitch, float zoom) {
        if (!car.id().startsWith("kintetsu_")) {
            return mtrPreview.render(context, car, x, y, width, height, yaw, pitch, zoom);
        }
        Mesh mesh = cache.computeIfAbsent(car.id(), id -> load(car));
        if (!mesh.error.isEmpty()) return mtrPreview.render(context, car, x, y, width, height, yaw, pitch, zoom);
        context.draw();
        context.enableScissor(x, y, x + width, y + height);
        var matrices = context.getMatrices();
        matrices.push();
        matrices.translate(x + width / 2F, y + height / 2F + 8, 250);
        float scale = Math.min(width / 345F, height / 120F) * zoom;
        matrices.scale(scale, -scale, scale);
        matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(pitch));
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(yaw));
        matrices.translate(0, -22, 0);
        RenderSystem.enableDepthTest();
        RenderSystem.depthMask(true);
        RenderSystem.disableCull();
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        RenderSystem.setShader(GameRenderer::getPositionTexColorProgram);
        try {
            for (boolean glass : new boolean[]{false, true}) {
                for (Part part : mesh.parts) {
                    if (part.quads.stream().noneMatch(quad -> quad.glass == glass)) continue;
                    RenderSystem.setShaderTexture(0, texture(part.texture));
                    BufferBuilder buffer = Tessellator.getInstance().getBuffer();
                    buffer.begin(VertexFormat.DrawMode.QUADS, VertexFormats.POSITION_TEXTURE_COLOR);
                    for (Quad quad : part.quads) {
                        if (quad.glass != glass) continue;
                        for (int i = 0; i < 4; i++) {
                            Vector3f point = quad.points[i];
                            buffer.vertex(matrices.peek().getPositionMatrix(), point.x, point.y, point.z)
                                    .texture(quad.uv[i * 2], quad.uv[i * 2 + 1])
                                    .color(quad.shade, quad.shade, quad.shade, 1F).next();
                        }
                    }
                    BufferRenderer.drawWithGlobalProgram(buffer.end());
                }
            }
        } catch (java.io.IOException exception) {
            org.slf4j.LoggerFactory.getLogger("JSDF").error("╳ PREVIEW │ {} · {}", car.id(), exception.toString());
            cache.put(car.id(), new Mesh(List.of(), "预览贴图加载失败"));
            return "预览贴图加载失败";
        } finally {
            RenderSystem.enableCull();
            RenderSystem.disableBlend();
            RenderSystem.disableDepthTest();
            matrices.pop();
            context.disableScissor();
        }
        return "";
    }

    private Identifier texture(Identifier source) throws java.io.IOException {
        Identifier cached = textures.get(source);
        if (cached != null) return cached;
        var client = MinecraftClient.getInstance();
        if (textures.size() >= 12) {
            var oldest = textures.entrySet().iterator();
            client.getTextureManager().destroyTexture(oldest.next().getValue());
            oldest.remove();
        }
        Identifier id = new Identifier("mtr_rope_platform_doors", "preview/"
                + Integer.toHexString(System.identityHashCode(this)) + "/" + textureIndex++);
        var resource = client.getResourceManager().getResource(source)
                .orElseThrow(() -> new java.io.FileNotFoundException(source.toString()));
        try (var stream = resource.getInputStream()) {
            client.getTextureManager().registerTexture(id, new NativeImageBackedTexture(NativeImage.read(stream)));
        } catch (java.io.IOException exception) {
            throw new java.io.IOException(resource.getResourcePackName() + " / " + source, exception);
        }
        textures.put(source, id);
        return id;
    }

    public void close() {
        textures.values().forEach(MinecraftClient.getInstance().getTextureManager()::destroyTexture);
        textures.clear();
        cache.clear();
    }

    private Mesh load(TrainLibrary.Car car) {
        if (car.definition() == null) return new Mesh(List.of(), "此车辆暂无 Blockbench 预览数据");
        try {
            List<Part> parts = new ArrayList<>();
            for (var reference : car.definition().getAsJsonArray("models")) {
                loadPart(parts, reference.getAsJsonObject(), 0);
            }
            for (int bogie = 1; bogie <= 2; bogie++) {
                String key = "bogie" + bogie + "Models";
                if (!car.definition().has(key)) continue;
                float z = (float) ((bogie == 1 ? car.resource().getBogie1Position()
                        : car.resource().getBogie2Position()) * 16);
                for (var reference : car.definition().getAsJsonArray(key)) {
                    loadPart(parts, reference.getAsJsonObject(), z);
                }
            }
            for (var board : PosterLibrary.boards(car.id())) {
                var image = PosterLibrary.artwork(car.id(), car.id().hashCode(), board.slot());
                if (image == null) continue;
                float half = board.width()*8;
                float top = -16*(board.y()+1);
                float height = board.height()*16;
                var corners = new Vector3f[]{new Vector3f(half, top, 0), new Vector3f(-half, top, 0),
                        new Vector3f(-half, top-height, 0), new Vector3f(half, top-height, 0)};
                for (var point : corners) {
                    point.rotateY((float)Math.toRadians(-board.yaw()));
                    point.add(-board.x()*16, 0, board.z()*16);
                }
                parts.add(new Part(new Identifier(image.getNamespace(), image.getPath()),
                        List.of(new Quad(corners, new float[]{0,0,1,0,1,1,0,1}, 1F, false))));
            }
            return new Mesh(List.copyOf(parts), "");
        } catch (Exception exception) {
            org.slf4j.LoggerFactory.getLogger("RopeTrainPreview").warn("Cannot preview {}", car.id(), exception);
            return new Mesh(List.of(), "预览加载失败，请查看游戏日志");
        }
    }

    private void loadPart(List<Part> parts, JsonObject reference, float offsetZ) throws Exception {
        String modelPath = reference.get("modelResource").getAsString();
        if (!modelPath.endsWith(".bbmodel")) throw new IllegalArgumentException("Unsupported preview model " + modelPath);
        JsonObject model = read(modelPath);
        float textureWidth = model.getAsJsonObject("resolution").get("width").getAsFloat();
        float textureHeight = model.getAsJsonObject("resolution").get("height").getAsFloat();
        List<Quad> quads = new ArrayList<>();
        List<Part> displays = new ArrayList<>();
        Map<String, Identifier> signs = new HashMap<>();
        if (reference.has("modelPropertiesResource") && offsetZ == 0) {
            var properties = read(reference.get("modelPropertiesResource").getAsString());
            for (var value : properties.getAsJsonArray("parts")) {
                var part = value.getAsJsonObject();
                if (!part.has("displayDefaultText")) continue;
                String definition = part.get("displayDefaultText").getAsString();
                if (!definition.startsWith("rope_sign:")) continue;
                String mode = definition.substring("rope_sign:".length()).split("/", 2)[0];
                var image = new Identifier("kintetsu_signs", "textures/direction_signs/default_not_" + mode + ".png");
                if (MinecraftClient.getInstance().getResourceManager().getResource(image).isEmpty()) continue;
                for (var group : part.getAsJsonArray("names")) signs.put(group.getAsString(), image);
            }
        }
        for (var value : model.getAsJsonArray("elements")) {
            JsonObject element = value.getAsJsonObject();
            String name = element.get("name").getAsString();
            Identifier sign = signs.get(name);
            if ((sign == null && element.has("visibility") && !element.get("visibility").getAsBoolean())
                    || name.startsWith("doorway") || name.startsWith("floor_area")
                    || name.equals("headlamp") || name.equals("taillamp")) continue;
            float[] from = vector(element.getAsJsonArray("from"));
            float[] to = vector(element.getAsJsonArray("to"));
            float[] origin = element.has("origin") ? vector(element.getAsJsonArray("origin")) : new float[3];
            float[] rotation = element.has("rotation") ? vector(element.getAsJsonArray("rotation")) : new float[3];
            if (sign != null) {
                // The GUI has no running vehicle. Select the outward face after
                // applying the same rotation as the rest of the model.
                String face = from[0] == to[0] ? "east" : "south";
                Vector3f[] corners = points(face, from, to);
                transform(corners, origin, rotation, offsetZ);
                var normal = new Vector3f(corners[1]).sub(corners[0])
                        .cross(new Vector3f(corners[2]).sub(corners[0]));
                if (normal.x * corners[0].x + normal.z * corners[0].z > 0) {
                    var first = corners[0];
                    corners[0] = corners[1];
                    corners[1] = first;
                    var last = corners[3];
                    corners[3] = corners[2];
                    corners[2] = last;
                    normal.negate();
                }
                // Keep the preview slightly in front of the surrounding panel.
                normal.normalize(.25F);
                for (Vector3f point : corners) point.sub(normal);
                displays.add(new Part(sign, List.of(new Quad(corners,
                        new float[]{0,0,1,0,1,1,0,1}, 1F, false))));
                continue;
            }
            for (var face : element.getAsJsonObject("faces").entrySet()) {
                JsonObject definition = face.getValue().getAsJsonObject();
                if (definition.has("texture") && definition.get("texture").isJsonNull()) continue;
                Vector3f[] points = points(face.getKey(), from, to);
                if (points == null) continue;
                transform(points, origin, rotation, offsetZ);
                JsonArray rawUv = definition.getAsJsonArray("uv");
                float u0 = rawUv.get(0).getAsFloat() / textureWidth;
                float v0 = rawUv.get(1).getAsFloat() / textureHeight;
                float u1 = rawUv.get(2).getAsFloat() / textureWidth;
                float v1 = rawUv.get(3).getAsFloat() / textureHeight;
                float[] uv = {u0,v0,u1,v0,u1,v1,u0,v1};
                if (definition.has("rotation")) {
                    int shift = Math.floorMod(definition.get("rotation").getAsInt() / 90, 4);
                    float[] original = uv.clone();
                    for (int i = 0; i < 4; i++) {
                        uv[2*i] = original[2*((i+shift)%4)];
                        uv[2*i+1] = original[2*((i+shift)%4)+1];
                    }
                }
                float shade = switch (face.getKey()) { case "up" -> 1F; case "down" -> .65F; case "east", "west" -> .82F; default -> .93F; };
                quads.add(new Quad(points, uv, shade, name.contains("glass")));
            }
        }
        parts.add(new Part(new Identifier(reference.get("textureResource").getAsString()), List.copyOf(quads)));
        parts.addAll(displays);
    }

    private static void transform(Vector3f[] points, float[] origin, float[] rotation, float offsetZ) {
        for (Vector3f point : points) {
            point.sub(origin[0], origin[1], origin[2]);
            point.rotateX((float) Math.toRadians(rotation[0]));
            point.rotateY((float) Math.toRadians(rotation[1]));
            point.rotateZ((float) Math.toRadians(rotation[2]));
            point.add(origin[0], origin[1], origin[2] + offsetZ);
        }
    }

    private static JsonObject read(String path) throws Exception {
        var resource = MinecraftClient.getInstance().getResourceManager().getResource(new Identifier(path))
                .orElseThrow(() -> new java.io.FileNotFoundException(path));
        try (var reader = resource.getReader()) {
            return JsonParser.parseReader(reader).getAsJsonObject();
        } catch (Exception exception) {
            throw new java.io.IOException(resource.getResourcePackName() + " / " + path, exception);
        }
    }

    private static float[] vector(JsonArray array) {
        return new float[]{array.get(0).getAsFloat(), array.get(1).getAsFloat(), array.get(2).getAsFloat()};
    }

    private static Vector3f[] points(String face, float[] a, float[] b) {
        float x=a[0], y=a[1], z=a[2], X=b[0], Y=b[1], Z=b[2];
        return switch (face) {
            case "north" -> new Vector3f[]{new Vector3f(X,Y,z),new Vector3f(x,Y,z),new Vector3f(x,y,z),new Vector3f(X,y,z)};
            case "south" -> new Vector3f[]{new Vector3f(x,Y,Z),new Vector3f(X,Y,Z),new Vector3f(X,y,Z),new Vector3f(x,y,Z)};
            case "east" -> new Vector3f[]{new Vector3f(X,Y,Z),new Vector3f(X,Y,z),new Vector3f(X,y,z),new Vector3f(X,y,Z)};
            case "west" -> new Vector3f[]{new Vector3f(x,Y,z),new Vector3f(x,Y,Z),new Vector3f(x,y,Z),new Vector3f(x,y,z)};
            case "up" -> new Vector3f[]{new Vector3f(x,Y,z),new Vector3f(X,Y,z),new Vector3f(X,Y,Z),new Vector3f(x,Y,Z)};
            case "down" -> new Vector3f[]{new Vector3f(x,y,Z),new Vector3f(X,y,Z),new Vector3f(X,y,z),new Vector3f(x,y,z)};
            default -> null;
        };
    }
}
