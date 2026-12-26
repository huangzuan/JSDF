package dev.ropeplatform.mixin;

import net.minecraft.resource.ResourcePackProfile;
import org.slf4j.LoggerFactory;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ResourcePackProfile.class)
abstract class ResourcePackProfileMixin {
    @Inject(method = "loadMetadata", at = @At("RETURN"))
    private static void reportRejectedPack(String name, ResourcePackProfile.PackFactory factory, int format,
                                           CallbackInfoReturnable<ResourcePackProfile.Metadata> result) {
        if (result.getReturnValue() == null) {
            LoggerFactory.getLogger("JSDF").error("╳ PACK │ {} / pack.mcmeta · 资源包元数据读取失败", name);
        }
    }
}
