package dev.ropeplatform.mixin;

import java.util.concurrent.ThreadLocalRandom;
import net.minecraft.util.Identifier;
import org.mtr.mapping.holder.BlockPos;
import org.mtr.mapping.holder.SoundEvent;
import org.mtr.mod.data.PersistentVehicleData;
import org.mtr.mod.resource.VehicleResource;
import org.mtr.mod.sound.ScheduledSound;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(value = PersistentVehicleData.class, remap = false)
abstract class TrainDoorSoundMixin {
    @Shadow private double doorValue;
    @Shadow private double oldDoorValue;
    @Unique private boolean ropeDoors$useB;

    // One choice per train, shared by every car and both door transitions.
    @Inject(method = "tick", at = @At("RETURN"))
    private void ropeDoors$chooseDoorPair(CallbackInfo ci) {
        if (oldDoorValue == 0 && doorValue > 0) {
            ropeDoors$useB = ThreadLocalRandom.current().nextBoolean();
        }
    }

    @Inject(method = "playDoorSound", at = @At("HEAD"), cancellable = true)
    private void ropeDoors$playPair(VehicleResource vehicle, int index, BlockPos position, CallbackInfo ci) {
        String id = vehicle.getId();
        if (!id.startsWith("kintetsu_")) return;
        boolean series7000 = id.startsWith("kintetsu_7000_") || id.startsWith("kintetsu_7020_");
        if (!series7000 && !ropeDoors$useB) return;
        boolean opening = oldDoorValue == 0 && doorValue > 0;
        boolean closing = oldDoorValue >= 1 && doorValue < 1;
        if (opening || closing) {
            String event = "fleet_" + (opening ? "open" : "close") + (series7000 ? "_7000" : "_b");
            var sound = net.minecraft.sound.SoundEvent.of(new Identifier("kintetsu_audio", event));
            ScheduledSound.schedule(position, new SoundEvent(sound), 2, 1);
        }
        ci.cancel();
    }
}
