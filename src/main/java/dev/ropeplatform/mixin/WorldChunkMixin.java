package dev.ropeplatform.mixin;

import dev.ropeplatform.DoorNetwork;
import net.minecraft.block.BlockState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.chunk.WorldChunk;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(WorldChunk.class)
abstract class WorldChunkMixin {
    @Inject(method = "setBlockState", at = @At("RETURN"))
    private void ropeDoors$watchClearance(BlockPos pos, BlockState next, boolean moved,
                                          CallbackInfoReturnable<BlockState> callback) {
        BlockState old = callback.getReturnValue();
        // Wall terminals can appear, disappear, or change shape without replacing a helper block.
        if (old != null && old != next
                && ((WorldChunk) (Object) this).getWorld() instanceof ServerWorld server) {
            DoorNetwork.obstructionChanged(server, pos);
        }
    }
}
