package dev.ropeplatform;

import net.minecraft.client.model.ModelData;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.model.ModelPartBuilder;
import net.minecraft.client.model.ModelTransform;
import net.minecraft.client.model.TexturedModelData;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;

/** MTR APG and PSD door sections with the centre seam at local X = 0. */
final class WideDoorModel {
    private record Section(ModelPart part, RenderLayer layer) {
        static Section create(String side, boolean upper, boolean fullHeight) {
            int height = upper && !fullHeight ? 8 : 16;
            int depth = fullHeight ? 2 : 1;
            var data = new ModelData();
            // The original 16-unit UV layout is scaled only along the horizontal axis.
            data.getRoot().addChild("leaf", ModelPartBuilder.create().uv(0, 0)
                    .cuboid(0, upper ? -16-height : -16, -depth/2F, 16, height, depth), ModelTransform.NONE);
            var model = TexturedModelData.of(data, fullHeight ? 36 : 34, fullHeight ? 18 : upper ? 9 : 27).createModel().getChild("leaf");
            String style = fullHeight ? "psd" : "apg";
            var texture = new Identifier("mtr", "textures/block/" + style + "_door_"
                    + (upper ? "top_" : "bottom_") + side + (fullHeight ? "_1" : "") + ".png");
            return new Section(model, RenderLayer.getEntityCutout(texture));
        }
    }

    private final Section[][] leaves;

    WideDoorModel(boolean fullHeight) {
        leaves = new Section[][]{
                {Section.create("right", false, fullHeight), Section.create("right", true, fullHeight)},
                {Section.create("left", false, fullHeight), Section.create("left", true, fullHeight)}
        };
    }

    void render(GlassLeaf.Entity entity, float delta, MatrixStack matrices, VertexConsumerProvider buffers,
                int light, int overlay) {
        entity.tick(delta);
        float halfWidth = GlassLeaf.width(entity.getCachedState()) / 2F;
        double slide = halfWidth * entity.getDoorValue();
        matrices.push();
        matrices.translate(.5, 0, .5);
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(
                180 - entity.getCachedState().get(GlassLeaf.FACING.data).asRotation()));
        matrices.translate(halfWidth - .5, 0, 0);
        for (int side = 0; side < leaves.length; side++) {
            matrices.push();
            matrices.translate(side == 0 ? -halfWidth - slide : slide, 0, 0);
            matrices.scale(halfWidth, 1, 1);
            // ModelPart texture rows run downwards, while the platform model grows upwards.
            matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(180));
            for (var section : leaves[side]) {
                section.part.render(matrices, buffers.getBuffer(section.layer), light, overlay);
            }
            matrices.pop();
        }
        matrices.pop();
    }
}
