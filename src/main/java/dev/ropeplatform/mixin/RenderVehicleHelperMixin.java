package dev.ropeplatform.mixin;

import dev.ropeplatform.GlassDoorProbe;
import dev.ropeplatform.RopeDoors;
import net.minecraft.client.MinecraftClient;
import net.minecraft.util.math.BlockPos;
import org.mtr.mapping.holder.Vector3d;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import org.mtr.mapping.holder.Box;
import org.mtr.mod.render.PositionAndRotation;
import org.mtr.mod.block.BlockPSDAPGDoorBase;
import org.mtr.mod.render.RenderVehicleHelper;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = RenderVehicleHelper.class, remap = false)
abstract class RenderVehicleHelperMixin {
    @Inject(method = "canOpenDoors", at = @At("RETURN"), cancellable = true)
    private static void ropeDoors$recognizeSpan(Box doorway, PositionAndRotation transform, double value,
                                                CallbackInfoReturnable<Boolean> result) {
        var world = MinecraftClient.getInstance().world;
        if (result.getReturnValue() || world == null || value <= 0) return;
        double x = (doorway.getMinXMapped() + doorway.getMaxXMapped()) / 2;
        double z = (doorway.getMinZMapped() + doorway.getMaxZMapped()) / 2;
        var center = transform.transformForwards(new Vector3d(x, doorway.getMaxYMapped(), z),
                Vector3d::rotateX, Vector3d::rotateY, Vector3d::add);
        var pos = BlockPos.ofFloored(center.getXMapped(), center.getYMapped(), center.getZMapped());
        // Both collision layers carry the same span. Check the nearest layer first.
        for (var candidate : BlockPos.iterate(pos.add(-1, -1, -1), pos.add(1, 0, 1))) {
            var state = world.getBlockState(candidate);
            if (!state.isOf(RopeDoors.CELL) && !state.isOf(RopeDoors.ANCHOR)) continue;
            var facing = state.get(net.minecraft.state.property.Properties.HORIZONTAL_FACING);
            double dx = center.getXMapped() - candidate.getX() - .5;
            double dz = center.getZMapped() - candidate.getZ() - .5;
            double along = dx * facing.getOffsetZ() - dz * facing.getOffsetX();
            double across = dx * facing.getOffsetX() + dz * facing.getOffsetZ();
            if (Math.abs(along) <= .75 && Math.abs(across) <= 1.25) {
                result.setReturnValue(true);
                return;
            }
        }
    }

    @Redirect(method = "canOpenDoors", at = @At(value = "INVOKE", target = "Lorg/mtr/mod/block/BlockPSDAPGDoorBase$BlockEntityBase;setDoorValue(D)V"), remap = false)
    private static void ropeDoors$checkDoorway(BlockPSDAPGDoorBase.BlockEntityBase entity, double value,
                                                Box doorway, PositionAndRotation transform, double doorValue) {
        if (GlassDoorProbe.accepts(entity, doorway, transform)) entity.setDoorValue(value);
    }
}
