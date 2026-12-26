package dev.ropeplatform;

import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.network.packet.s2c.play.BlockEntityUpdateS2CPacket;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.MathHelper;

public final class SpanEntity extends BlockEntity {
    private final float[] starts = new float[2];
    private final float[] ends = new float[2];
    private final float[] values = new float[2];
    private final int[] terminals = new int[2];
    private final float[] previous = new float[2];
    private final long[] received = new long[2];

    SpanEntity(BlockPos pos, BlockState state) {
        super(RopeDoors.RENDER_DATA, pos, state);
    }

    void setFragment(int side, float start, float end, float progress, int terminalMask) {
        if (starts[side] == start && ends[side] == end && values[side] == progress
                && terminals[side] == terminalMask) return;
        starts[side] = start;
        ends[side] = end;
        values[side] = progress;
        terminals[side] = terminalMask;
        if (world instanceof ServerWorld server) server.getChunkManager().markForUpdate(pos);
    }

    float start(int side) { return starts[side]; }
    float end(int side) { return ends[side]; }
    int terminals(int side) { return terminals[side]; }

    float progress(int side, float delta) {
        if (world == null || world.getTime() != received[side]) return values[side];
        return MathHelper.lerp(delta, previous[side], values[side]);
    }

    @Override
    public NbtCompound toInitialChunkDataNbt() {
        NbtCompound tag = new NbtCompound();
        for (int i = 0; i < 2; i++) {
            tag.putFloat("Start" + i, starts[i]);
            tag.putFloat("End" + i, ends[i]);
            tag.putFloat("Progress" + i, values[i]);
            tag.putInt("Terminals" + i, terminals[i]);
        }
        return tag;
    }

    @Override
    public BlockEntityUpdateS2CPacket toUpdatePacket() {
        return BlockEntityUpdateS2CPacket.create(this);
    }

    @Override
    public void readNbt(NbtCompound tag) {
        super.readNbt(tag);
        if (!tag.contains("Start0")) return;
        for (int i = 0; i < 2; i++) {
            previous[i] = starts[i] == ends[i] ? tag.getFloat("Progress" + i) : values[i];
            starts[i] = tag.getFloat("Start" + i);
            ends[i] = tag.getFloat("End" + i);
            values[i] = tag.getFloat("Progress" + i);
            terminals[i] = tag.getInt("Terminals" + i);
            received[i] = world == null ? Long.MIN_VALUE : world.getTime();
        }
    }
}
