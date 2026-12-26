package dev.ropeplatform.client;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.util.math.RotationAxis;
import org.mtr.mapping.mapper.GraphicsHolder;
import org.mtr.mod.resource.OptimizedModelWrapper;
import org.mtr.mod.resource.OptimizedRendererWrapper;
import org.mtr.mod.resource.PartCondition;

import java.util.Map;
import java.util.HashMap;

/** Use MTR's converted model cache for legacy, OBJ and inherited vehicles. */
public final class MtrModelPreview {
    private static OptimizedRendererWrapper renderer;
    private final Map<String, String> failures = new HashMap<>();

    public String render(DrawContext context, TrainLibrary.Car car, int x, int y, int width, int height,
                         float yaw, float pitch, float zoom) {
        if (failures.containsKey(car.id())) return failures.get(car.id());
        context.draw();
        context.enableScissor(x, y, x + width, y + height);
        var matrices = context.getMatrices();
        matrices.push();
        try {
            if (renderer == null) {
                renderer = new OptimizedRendererWrapper();
                renderer.beginReload();
                renderer.finishReload();
            }
            var cached = car.resource().getCachedVehicleResource(0, 1, true);
            if (cached == null) return "MTR 模型正在加载";
            if (cached.optimizedModels.isEmpty() && cached.optimizedModelsDoorsClosed.isEmpty()) {
                return "此车辆未提供可预览的静态模型";
            }
            float scale = Math.min(width / (float) (car.resource().getLength() + 2), height / 7.5F) * zoom;
            matrices.translate(x + width / 2F, y + height / 2F + 8, 250);
            // MTR's cached entity meshes already use downward Y coordinates.
            matrices.scale(scale, scale, scale);
            matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(pitch));
            matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(yaw));
            matrices.translate(0, 1.4, 0);
            RenderSystem.enableDepthTest();
            RenderSystem.enableBlend();
            RenderSystem.defaultBlendFunc();
            GraphicsHolder.createInstanceSafe(context, graphics -> {
                queue(cached.optimizedModels, graphics);
                queue(cached.optimizedModelsDoorsClosed, graphics);
                graphics.push();
                graphics.translate(0, 0, car.resource().getBogie1Position());
                queue(cached.optimizedModelsBogie1, graphics);
                graphics.pop();
                graphics.push();
                graphics.translate(0, 0, car.resource().getBogie2Position());
                queue(cached.optimizedModelsBogie2, graphics);
                graphics.pop();
            });
            renderer.render(true);
            return "";
        } catch (RuntimeException exception) {
            org.slf4j.LoggerFactory.getLogger("RopeTrainPreview").warn("MTR preview failed for {}", car.id(), exception);
            failures.put(car.id(), "MTR 模型预览失败，请查看日志");
            return failures.get(car.id());
        } finally {
            matrices.pop();
            context.disableScissor();
            RenderSystem.disableDepthTest();
            RenderSystem.disableBlend();
        }
    }

    private static void queue(Map<PartCondition, OptimizedModelWrapper> models, GraphicsHolder graphics) {
        models.forEach((condition, model) -> {
            if (condition == PartCondition.NORMAL || condition == PartCondition.DOORS_CLOSED) {
                renderer.queue(model, graphics, 0xF000F0);
            }
        });
    }
}
