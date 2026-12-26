package dev.ropeplatform.mixin;

import dev.ropeplatform.client.PosterLibrary;
import org.mtr.mod.data.VehicleExtension;
import org.mtr.mod.render.StoredMatrixTransformations;
import org.mtr.mod.resource.VehicleResource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(value = VehicleResource.class, remap = false)
abstract class VehiclePosterMixin {
    @Inject(method = "queue", at = @At("RETURN"), remap = false)
    private void drawPosters(StoredMatrixTransformations transforms, VehicleExtension vehicle,
                             int index, int count, int light, boolean closed, CallbackInfo ci) {
        PosterLibrary.queue(((VehicleResource)(Object)this).getId(), vehicle.getId(), index, transforms);
    }
}
