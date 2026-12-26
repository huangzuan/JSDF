package dev.ropeplatform.mixin;

import org.mtr.mod.block.BlockPSDAPGDoorBase;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(value = BlockPSDAPGDoorBase.BlockEntityBase.class, remap = false)
public interface DoorValueAccess {
    @Accessor(value = "doorValue", remap = false)
    double ropeDoors$localDoorValue();
}
