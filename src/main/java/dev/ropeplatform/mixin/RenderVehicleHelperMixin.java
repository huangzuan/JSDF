package dev.ropeplatform.mixin;

import dev.ropeplatform.GlassDoorProbe;
import org.mtr.mapping.holder.Box;
import org.mtr.mod.render.PositionAndRotation;
import org.mtr.mod.block.BlockPSDAPGDoorBase;
import org.mtr.mod.render.RenderVehicleHelper;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = RenderVehicleHelper.class, remap = false)
abstract class RenderVehicleHelperMixin {
    @Redirect(method = "canOpenDoors", at = @At(value = "INVOKE", target = "Lorg/mtr/mod/block/BlockPSDAPGDoorBase$BlockEntityBase;setDoorValue(D)V"), remap = false)
    private static void ropeDoors$checkDoorway(BlockPSDAPGDoorBase.BlockEntityBase entity, double value,
                                                Box doorway, PositionAndRotation transform, double doorValue) {
        if (GlassDoorProbe.accepts(entity, doorway, transform)) entity.setDoorValue(value);
    }
}
