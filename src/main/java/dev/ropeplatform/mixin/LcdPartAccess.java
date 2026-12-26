package dev.ropeplatform.mixin;

import org.mtr.mod.generated.resource.ModelPropertiesPartSchema;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(value = ModelPropertiesPartSchema.class, remap = false)
public interface LcdPartAccess {
    @Accessor(value = "displayDefaultText", remap = false)
    String ropeDoors$lcdKey();
}
