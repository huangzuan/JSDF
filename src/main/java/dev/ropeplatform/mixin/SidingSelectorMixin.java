package dev.ropeplatform.mixin;

import dev.ropeplatform.client.TrainLibraryScreen;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.Screen;
import org.mtr.core.data.Siding;
import org.mtr.core.data.TransportMode;
import org.mtr.mapping.holder.ButtonWidget;
import org.mtr.mod.screen.SidingScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// Apply after other selector injections so our cancellable HEAD runs first.
@Mixin(value = SidingScreen.class, remap = false, priority = 900)
abstract class SidingSelectorMixin {
    @Inject(method = "lambda$new$0", at = @At("HEAD"), cancellable = true)
    private void ropeDoors$selectTrain(ButtonWidget button, CallbackInfo callback) {
        Siding siding = (Siding) ((SavedRailScreenAccess) this).ropeDoors$getSavedRail();
        if (siding.getTransportMode() != TransportMode.TRAIN) return;
        MinecraftClient.getInstance().setScreen(new TrainLibraryScreen(siding, (Screen) (Object) this));
        callback.cancel();
    }
}
