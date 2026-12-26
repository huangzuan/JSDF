package dev.ropeplatform.mixin;

import org.mtr.mapping.holder.Identifier;
import org.mtr.mod.resource.ModelPropertiesPart;
import org.mtr.mod.data.VehicleExtension;
import org.mtr.mod.render.StoredMatrixTransformations;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

// Use MTR's illuminated full-UV quad and its own per-car display transforms.
@Mixin(value = ModelPropertiesPart.class, remap = false)
abstract class LcdDisplayMixin {
    @Unique private static final Identifier[] ropeDoors$ads = {
        new Identifier("kintetsu1620", "textures/lcd/ise.png"),
        new Identifier("kintetsu1620", "textures/lcd/nara.png"),
        new Identifier("kintetsu1620", "textures/lcd/yoshino.png"),
        new Identifier("kintetsu1620", "textures/lcd/osaka.png"),
        new Identifier("kintetsu1620", "textures/lcd/toba.png"),
        new Identifier("kintetsu1620", "textures/lcd/asuka.png"),
        new Identifier("kintetsu1620", "textures/lcd/kyoto.png"),
        new Identifier("kintetsu1620", "textures/lcd/nagoya.png"),
        new Identifier("kintetsu1620", "textures/lcd/ikoma.png"),
        new Identifier("kintetsu1620", "textures/lcd/coffee.png"),
        new Identifier("kintetsu1620", "textures/lcd/books.png"),
        new Identifier("kintetsu1620", "textures/lcd/audio.png"),
        new Identifier("kintetsu1620", "textures/lcd/8a.png"),
        new Identifier("kintetsu1620", "textures/lcd/1a.png"),
        new Identifier("kintetsu1620", "textures/lcd/6a.png"),
        new Identifier("kintetsu1620", "textures/lcd/hinotori.png")
    };
    @Unique private static final Identifier ropeDoors$header =
        new Identifier("kintetsu1620", "textures/lcd/header.png");

    @Unique private static final Identifier ropeDoors$current =
        new Identifier("kintetsu1620", "textures/lcd/current.png");
    @Unique private static final Identifier ropeDoors$offRoute =
        new Identifier("kintetsu1620", "textures/lcd/off_route.png");
    @Unique private Identifier ropeDoors$selected;

    // Resolve for this vehicle before scheduleRender captures the texture.
    // Match MTR 4.0.5 ModelPropertiesPart.formatText NEXT_STATION exactly.
    @Inject(method = "renderLineColor", at = @At("HEAD"), remap = false)
    private void ropeDoors$select(StoredMatrixTransformations transforms, VehicleExtension vehicle,
                                  boolean rainbow, CallbackInfo ci) {
        ropeDoors$selected = ropeDoors$surface(vehicle);
    }

    @Unique private Identifier ropeDoors$surface(VehicleExtension vehicle) {
        String key = ((LcdPartAccess) this).ropeDoors$lcdKey();
        if (key != null && key.startsWith("rope_sign:")) return dev.ropeplatform.Vc60Texture.customDirection(vehicle, key);
        if ("kintetsu1620:stations".equals(key)) return dev.ropeplatform.Vc60Texture.stations(vehicle,false);
        if ("vc60:front".equals(key)) return dev.ropeplatform.Vc60Texture.get(vehicle,false);
        if ("vc60:side".equals(key)) return dev.ropeplatform.Vc60Texture.get(vehicle,true);
        if ("kintetsu5800:rollsign_front".equals(key)) return dev.ropeplatform.Vc60Texture.get(vehicle,false,true);
        if ("kintetsu5800:rollsign_side".equals(key)) return dev.ropeplatform.Vc60Texture.get(vehicle,true,true);
        if ("kintetsu1620:ad".equals(key)) {
            return ropeDoors$ads[Math.floorMod(System.currentTimeMillis() / 8000L, ropeDoors$ads.length)];
        }
        if (!"kintetsu1620:header".equals(key)) return null;
        if (!vehicle.getIsOnRoute()) return ropeDoors$offRoute;
        return dev.ropeplatform.Vc60Texture.stations(vehicle,true);
    }

    @ModifyVariable(method = "renderLineColor", at = @At("LOAD"), index = 4, remap = false)
    private int ropeDoors$untinted(int color) {
        return ropeDoors$selected == null ? color : 0xFFFFFFFF;
    }

    @ModifyArg(method = "renderLineColor", at = @At(value = "INVOKE",
        target = "Lorg/mtr/mod/render/MainRenderer;scheduleRender(Lorg/mtr/mapping/holder/Identifier;ZLorg/mtr/mod/render/QueuedRenderLayer;Ljava/util/function/BiConsumer;)V"),
        index = 0, remap = false)
    private Identifier ropeDoors$lcdTexture(Identifier original) {
        Identifier texture = ropeDoors$selected;
        return texture == null ? original : texture;
    }
}
