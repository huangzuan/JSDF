package dev.ropeplatform;

import dev.ropeplatform.TsuruhashiDoorItem.Layout;
import net.minecraft.client.model.*;
import net.minecraft.client.render.*;
import net.minecraft.client.render.block.entity.BlockEntityRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;

final class GlassRenderer implements BlockEntityRenderer<GlassLeaf.Entity> {
    private final WideDoorModel apg = new WideDoorModel(false);
    private final WideDoorModel psd = new WideDoorModel(true);
    private static final RenderLayer PAINT = RenderLayer.getEntitySolid(RopeDoors.id("textures/entity/paint.png"));
    private static final RenderLayer GLASS = RenderLayer.getEntityTranslucent(RopeDoors.id("textures/entity/paint.png"));
    private static final double TSURUHASHI_TRACK_OFFSET = .042;
    private final ModelPart[] frames = new ModelPart[2];
    private final ModelPart[] seals = new ModelPart[2];
    private final ModelPart[] panes = new ModelPart[2];
    private final ModelPart solidLeaf = model(ModelPartBuilder.create().uv(0, 0)
            .cuboid(.04F, 1.65F, -.43F, 15.92F, 18.45F, .86F));
    private final ModelPart[] meetingStiles = {meetingStile(1), meetingStile(-1)};
    private final ModelPart[] pocketFrames = {pocketFrame(1), pocketFrame(-1)};
    private final ModelPart windowFrame;
    private final ModelPart windowGlass;

    GlassRenderer() {
        float bottom = 4.30F;
        float top = 15.05F;
        var frame = ModelPartBuilder.create().uv(0, 0)
                .cuboid(.04F, 1.65F, -.43F, 15.92F, bottom - 1.65F, .86F)
                .cuboid(.04F, top, -.43F, 15.92F, 20.1F - top, .86F);
        var pane = ModelPartBuilder.create().uv(0, 0);
        addWindowSection(frame, pane, bottom + 1, top - 1, 0);
        // Match the rounded sections in the editable Blockbench model.
        float[] edge = {0, .15F, .35F, .62F, 1};
        float[] inset = {.75F, .44F, .23F, .08F};
        for (int i = 0; i < inset.length; i++) {
            addWindowSection(frame, pane, bottom + edge[i], bottom + edge[i + 1], inset[i]);
            addWindowSection(frame, pane, top - edge[i + 1], top - edge[i], inset[i]);
        }
        windowFrame = model(frame);
        windowGlass = model(pane);

        for (int i = 0; i < 2; i++) {
            float w = 24 + 8 * i;
            frames[i] = model(ModelPartBuilder.create().uv(0, 0)
                    .cuboid(0, 0.8F, -0.85F, w, 3.6F, 1.7F)
                    .cuboid(0, 4.4F, -0.85F, 1, 16.6F, 1.7F)
                    .cuboid(w - 1, 4.4F, -0.85F, 1, 16.6F, 1.7F)
                    .cuboid(1, 20, -0.85F, w - 2, 1, 1.7F));
            seals[i] = model(ModelPartBuilder.create().uv(0, 0)
                    .cuboid(1, 4.4F, -0.72F, w - 2, 1.1F, 1.44F)
                    .cuboid(1, 19.45F, -0.72F, w - 2, .55F, 1.44F)
                    .cuboid(1, 5.5F, -0.72F, .55F, 13.95F, 1.44F)
                    .cuboid(w - 1.55F, 5.5F, -0.72F, .55F, 13.95F, 1.44F)
                    .cuboid(w - .3F, .8F, -.9F, .3F, 20.2F, 1.8F)
                    .cuboid(1.4F, 3.3F, -.91F, .3F, .3F, 1.82F)
                    .cuboid(w - 1.7F, 3.3F, -.91F, .3F, .3F, 1.82F));
            panes[i] = model(ModelPartBuilder.create().uv(0, 0)
                    .cuboid(1.55F, 5.5F, -.15F, w - 3.1F, 13.95F, .3F));
        }
    }

    private static void addWindowSection(ModelPartBuilder frame, ModelPartBuilder pane, float y0, float y1, float inset) {
        float left = 2.6F + inset;
        float right = 13.4F - inset;
        frame.cuboid(.04F, y0, -.43F, left - .04F, y1 - y0, .86F)
                .cuboid(right, y0, -.43F, 15.96F - right, y1 - y0, .86F);
        pane.cuboid(left, y0, -.06F, right - left, y1 - y0, .12F);
    }

    private static ModelPart meetingStile(int depthSign) {
        float farEdge = (float) (2 * TSURUHASHI_TRACK_OFFSET * 16);
        float nearEdge = .1F;
        float z = depthSign > 0 ? -farEdge : nearEdge;
        return model(ModelPartBuilder.create().uv(0, 0)
                .cuboid(15.25F, 1.65F, z, 1.15F, 18.45F, farEdge - nearEdge));
    }

    private static ModelPart pocketFrame(int depthSign) {
        // The open end faces the glazed leaf. The returns surround its inner track.
        var builder = ModelPartBuilder.create().uv(0, 0);
        float[][] boxes = {
                {0, 1.30F, -2.05F, 16, 1.57F, .70F},
                {0, 20.18F, -2.05F, 16, 20.45F, .70F},
                {0, 1.57F, -2.05F, 16, 2.20F, -1.86F},
                {0, 19.55F, -2.05F, 16, 20.18F, -1.86F},
                {0, 1.57F, .43F, 16, 2.20F, .70F},
                {0, 19.55F, .43F, 16, 20.18F, .70F},
                {0, 1.57F, -2.05F, .025F, 20.18F, .70F},
        };
        for (float[] box : boxes) {
            float z = depthSign > 0 ? box[2] : -box[5];
            builder.cuboid(box[0], box[1], z, box[3] - box[0], box[4] - box[1], box[5] - box[2]);
        }
        return model(builder);
    }

    private static ModelPart model(ModelPartBuilder builder) {
        var data = new ModelData();
        data.getRoot().addChild("leaf", builder, ModelTransform.NONE);
        return TexturedModelData.of(data, 128, 64).createModel().getChild("leaf");
    }

    @Override
    public void render(GlassLeaf.Entity entity, float delta, MatrixStack matrices, VertexConsumerProvider buffers,
                       int light, int overlay) {
        var state = entity.getCachedState();
        if (state.getBlock() instanceof NativeDoor door) {
            if (state.get(GlassLeaf.INDEX.data) == 0
                    && state.get(GlassLeaf.HALF.data) == org.mtr.mod.block.IBlock.DoubleBlockHalf.LOWER) {
                (door.fullHeight ? psd : apg).render(entity, delta, matrices, buffers, light, overlay);
            }
            return;
        }
        if (state.get(GlassLeaf.INDEX.data) != 0
                || state.get(GlassLeaf.HALF.data) != org.mtr.mod.block.IBlock.DoubleBlockHalf.LOWER) return;
        if (state.get(GlassLeaf.TSURUHASHI.data)) {
            matrices.push();
            matrices.translate(.5, 0, .5);
            matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180 - state.get(GlassLeaf.FACING.data).asRotation()));
            drawTelescopingLeaves(state.get(GlassLeaf.LAYOUT.data), entity.platformProgress(delta), matrices, buffers, light, overlay);
            matrices.pop();
            return;
        }
        entity.tick(delta);
        int width = GlassLeaf.width(state);
        boolean separate = state.get(GlassLeaf.SEPARATE.data);
        Layout layout = state.get(GlassLeaf.LAYOUT.data);
        int index = separate ? 1 : width - 3;
        double slide = entity.getDoorValue() * width / (separate ? 1 : 2.0);
        matrices.push();
        matrices.translate(.5, 0, .5);
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180 - state.get(GlassLeaf.FACING.data).asRotation()));
        for (int side = 0; side < 2; side++) {
            if (separate && (side == 0 ? !layout.retractsLeft : !layout.retractsRight)) continue;
            matrices.push();
            matrices.translate(side == 0 ? -.5 - slide : width - .5 + slide, 0, 0);
            if (side == 1) matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180));
            if (separate) matrices.scale(width / 2F, 1, 1);
            frames[index].render(matrices, buffers.getBuffer(PAINT), light, overlay, .92F, .94F, .95F, 1);
            seals[index].render(matrices, buffers.getBuffer(PAINT), light, overlay, .075F, .09F, .11F, 1);
            panes[index].render(matrices, buffers.getBuffer(GLASS), light, overlay, .55F, .72F, .78F, .19F);
            matrices.pop();
        }
        matrices.pop();
    }

    private void drawTelescopingLeaves(Layout layout, float progress, MatrixStack matrices, VertexConsumerProvider buffers,
                                       int light, int overlay) {
        float leafWidth = layout.width / (layout == Layout.DOUBLE ? 4F : 2F);
        for (int side = 0; side < 2; side++) {
            if (side == 0 ? !layout.retractsLeft : !layout.retractsRight) continue;
            matrices.push();
            matrices.translate(side == 0 ? -.5 : layout.width - .5, 0, 0);
            if (side == 1) matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180));
            for (int stage = 0; stage < 2; stage++) {
                matrices.push();
                // The right bank is mirrored end-to-end. Keep both glazed leaves on the track side.
                double depth = stage == 0 ? TSURUHASHI_TRACK_OFFSET : -TSURUHASHI_TRACK_OFFSET;
                matrices.translate(leafWidth * (stage - (stage + 1) * progress), 0, side == 0 ? depth : -depth);
                matrices.scale(leafWidth, 1, 1);
                ModelPart panel = stage == 0 ? solidLeaf : windowFrame;
                panel.render(matrices, buffers.getBuffer(PAINT), light, overlay, .105F, .119F, .125F, 1);
                if (stage == 0) {
                    pocketFrames[side].render(matrices, buffers.getBuffer(PAINT), light, overlay,
                            .105F, .119F, .125F, 1);
                    meetingStiles[side].render(matrices, buffers.getBuffer(PAINT), light, overlay,
                            .105F, .119F, .125F, 1);
                }
                if (stage == 1) windowGlass.render(matrices, buffers.getBuffer(GLASS), light, overlay, .65F, .72F, .73F, .24F);
                matrices.pop();
            }
            matrices.pop();
        }
    }

    @Override
    public boolean rendersOutsideBoundingBox(GlassLeaf.Entity entity) {
        return true;
    }
}
