package dev.ropeplatform.mixin;

import dev.ropeplatform.TrainDoors;
import org.mtr.core.data.*;
import org.mtr.core.generated.data.VehicleSchema;
import org.mtr.core.simulation.Simulator;
import org.mtr.libraries.it.unimi.dsi.fastutil.longs.Long2LongAVLTreeMap;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.Object2ObjectAVLTreeMap;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.ObjectArrayList;
import org.mtr.mod.data.PersistentVehicleData;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(value = Vehicle.class, remap = false)
abstract class VehicleMixin extends VehicleSchema {
    @Unique private PersistentVehicleData ropeDoors$animation;

    protected VehicleMixin(TransportMode mode, Data data) {
        super(mode, data);
    }

    @Inject(method = "simulate", at = @At("RETURN"))
    private void ropeDoors$afterSimulation(long elapsed,
            ObjectArrayList<Object2ObjectAVLTreeMap<Position, Object2ObjectAVLTreeMap<Position, VehiclePosition>>> positions,
            Long2LongAVLTreeMap delays, CallbackInfo callback) {
        if (!(data instanceof Simulator simulator) || getTransportMode() != TransportMode.TRAIN) return;
        Vehicle vehicle = (Vehicle) (Object) this;
        if (ropeDoors$animation == null) {
            if (vehicle.isMoving() || vehicle.vehicleExtraData.getDoorMultiplier() <= 0) return;
            ropeDoors$animation = new PersistentVehicleData(vehicle.vehicleExtraData.immutableVehicleCars, getTransportMode());
        }
        ropeDoors$animation.tick(railProgress, elapsed, vehicle.vehicleExtraData);
        double progress = ropeDoors$animation.getDoorValue();
        // RenderVehicles supplies the same 2× train-door value to MTR's PSD/APG.
        TrainDoors.publish(simulator.dimension, vehicle, Math.min(1, progress * 2));
        if (progress == 0) ropeDoors$animation = null;
    }
}
