package dev.ropeplatform;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry;
import net.minecraft.util.DyeColor;
import net.fabricmc.fabric.api.client.rendering.v1.BlockEntityRendererRegistry;
import net.minecraft.client.model.ModelData;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.model.ModelPartBuilder;
import net.minecraft.client.model.ModelTransform;
import net.minecraft.client.model.TexturedModelData;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.block.entity.BlockEntityRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.RotationAxis;

public final class RopeClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        BoardScreen.register();
        net.fabricmc.fabric.api.resource.ResourceManagerHelper.get(net.minecraft.resource.ResourceType.CLIENT_RESOURCES)
                .registerReloadListener(new DirectionSigns());
        net.fabricmc.fabric.api.resource.ResourceManagerHelper.get(net.minecraft.resource.ResourceType.CLIENT_RESOURCES)
                .registerReloadListener(new dev.ropeplatform.client.PosterLibrary());
        ColorProviderRegistry.BLOCK.register((state, world, pos, tint) -> accent(state.get(Accent.COLOR)),
                RopeDoors.COLUMN, RopeDoors.PANEL, RopeDoors.GATE3, RopeDoors.GATE4, RopeDoors.TSURUHASHI,
                RopeDoors.TSURUHASHI_WALL);
        for (Accent item : Accent.ITEMS) {
            ColorProviderRegistry.ITEM.register((stack, tint) -> accent(item.color), item);
        }
        BlockEntityRendererRegistry.register(RopeDoors.BOARD_DATA, context -> new DepartureRenderer());
        BlockEntityRendererRegistry.register(RopeDoors.GLASS_DATA, context -> new GlassRenderer());
        BlockEntityRendererRegistry.register(RopeDoors.RENDER_DATA, context -> new Renderer());
        RopeDoors.LOG.info("   ╰─● CLIENT  │ 站台门渲染与方向幕监听已注册");
    }

    private static int accent(DyeColor color) {
        return switch (color) {
            case BLUE -> 0x0E57A7;
            case PINK -> 0xE24669;
            default -> color.getSignColor();
        };
    }

    private static final class Renderer implements BlockEntityRenderer<SpanEntity> {
        private static final RenderLayer MATERIAL = RenderLayer.getEntitySolid(RopeDoors.id("textures/entity/rope.png"));
        private static final RenderLayer SHOE_MATERIAL = RenderLayer.getEntitySolid(
                RopeDoors.id("textures/entity/carriage.png"));
        private static final RenderLayer MAST_MATERIAL = RenderLayer.getEntitySolid(
                RopeDoors.id("textures/entity/mast.png"));

        private final ModelPart mast;
        private final ModelPart rope;
        private final ModelPart shoe;

        Renderer() {
            float width = DoorDimensions.ROPE_DIAMETER * 16;
            ModelData data = new ModelData();
            data.getRoot().addChild("rope", ModelPartBuilder.create().uv(0, 0)
                    .cuboid(0, -width / 2, -width / 2, 16, width, width), ModelTransform.NONE);
            rope = TexturedModelData.of(data, 32, 32).createModel().getChild("rope");

            ModelData mastData = new ModelData();
            mastData.getRoot().addChild("mast", ModelPartBuilder.create().uv(0, 0)
                    .cuboid(-0.8F, 0, -1.45F, 1.6F, 16, 2.9F), ModelTransform.NONE);
            mast = TexturedModelData.of(mastData, 32, 32).createModel().getChild("mast");

            ModelData shoeData = new ModelData();
            shoeData.getRoot().addChild("carriage", ModelPartBuilder.create().uv(0, 0)
                    .cuboid(-0.5F, 0, -1, 1, 16, 2), ModelTransform.NONE);
            shoe = TexturedModelData.of(shoeData, 32, 32).createModel().getChild("carriage");
        }

        @Override
        public void render(SpanEntity entity, float delta, MatrixStack matrices, VertexConsumerProvider buffers,
                           int light, int overlay) {
            if (entity.start(0) == entity.end(0) && entity.start(1) == entity.end(1)) return;
            matrices.push();
            matrices.translate(0.5, 0, 0.5);

            if (DoorNetwork.positive(entity.getCachedState().get(DoorBlock.FACING)) == Direction.SOUTH) {
                matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90));
            }

            for (int side = 0; side < 2; side++) {
                float length = entity.end(side) - entity.start(side);
                if (length <= 0) continue;

                float progress = entity.progress(side, delta);
                float bottom = DoorDimensions.bottom(progress);
                float spacing = DoorDimensions.spacing(progress);
                float top = bottom + (DoorDimensions.ROPE_COUNT - 1) * spacing;

                matrices.push();
                matrices.translate(entity.start(side), bottom, 0);
                matrices.scale(length, 1, 1);

                var vertices = buffers.getBuffer(MATERIAL);
                for (int i = 0; i < DoorDimensions.ROPE_COUNT; i++) {
                    rope.render(matrices, vertices, light, overlay);
                    matrices.translate(0, spacing, 0);
                }

                matrices.pop();

                int terminals = entity.terminals(side);
                if ((terminals & 1) != 0) drawShoe(matrices, buffers, entity.start(side), -2F / 16F, bottom, top, light, overlay);
                if ((terminals & 2) != 0) drawShoe(matrices, buffers, entity.end(side), 2F / 16F, bottom, top, light, overlay);
            }

            matrices.pop();
        }

        private void drawShoe(MatrixStack matrices, VertexConsumerProvider buffers, float x, float mastOffset,
                              float bottom, float top,
                              int light, int overlay) {
            matrices.push();

            // Each half of a shared cabinet has an independent telescoping rail.
            float housing = 21.775F / 16;

            if (top > housing) {
                matrices.push();
                matrices.translate(x + mastOffset, housing, 0);

                // The guide extends half a pixel above the top cable at full lift.
                matrices.scale(1, top - housing + 0.5F / 16, 1);

                mast.render(matrices, buffers.getBuffer(MAST_MATERIAL), light, overlay);
                matrices.pop();
            }

            // Carriage: 0.4 px margin on each end.
            float margin = 0.4F / 16;

            matrices.translate(x, bottom - margin, 0);
            matrices.scale(1, top - bottom + 2 * margin, 1);
            shoe.render(matrices, buffers.getBuffer(SHOE_MATERIAL), light, overlay);

            matrices.pop();
        }

        @Override
        public boolean rendersOutsideBoundingBox(SpanEntity entity) {
            return true;
        }

        @Override
        public int getRenderDistance() {
            return 64 + 16; // A fragment is confined to one chunk, including at longer configured spans.
        }
    }
}