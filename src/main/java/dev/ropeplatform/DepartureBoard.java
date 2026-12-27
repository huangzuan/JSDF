package dev.ropeplatform;

import org.mtr.mapping.holder.*;
import org.mtr.mapping.tool.HolderBase;
import org.mtr.mod.block.BlockPIDSBase;
import java.util.List;

final class DepartureBoard extends BlockPIDSBase {
    DepartureBoard() {
        super(3, (world, pos) -> true, (world, pos) -> pos);
    }

    @Override
    public ActionResult onUse2(BlockState state, World world, BlockPos pos, PlayerEntity player,
                               Hand hand, BlockHitResult hit) {
        return org.mtr.mod.block.IBlock.checkHoldingBrush(world, player, () -> {
            if (player.data instanceof net.minecraft.server.network.ServerPlayerEntity serverPlayer
                    && BoardSettings.allowed(serverPlayer, pos.data)) {
                var packet = net.fabricmc.fabric.api.networking.v1.PacketByteBufs.create();
                packet.writeBlockPos(pos.data);
                net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking.send(serverPlayer, BoardSettings.OPEN, packet);
            }
        });
    }

    @Override
    public void addBlockProperties(List<HolderBase<?>> properties) {
        properties.add(FACING);
    }

    @Override
    public BlockState getPlacementState2(ItemPlacementContext context) {
        return new BlockState(getDefaultState().with(FACING.data, context.data.getHorizontalPlayerFacing().getOpposite()));
    }

    @Override
    public VoxelShape getOutlineShape2(BlockState state, BlockView view, BlockPos pos, ShapeContext context) {
        if (this == RopeDoors.WIDE_BOARD) {
            return org.mtr.mod.block.IBlock.getVoxelShapeByDirection(-10, 2.4, 5, 26, 16, 11,
                    Direction.convert(state.data.get(FACING.data)));
        }
        boolean twoSides = this == RopeDoors.DOUBLE_BOARD || this == RopeDoors.DOUBLE_RIGHT_BOARD;
        return org.mtr.mod.block.IBlock.getVoxelShapeByDirection(-8, 0, twoSides ? 0 : 3, 24, 16, twoSides ? 16 : 13,
                Direction.convert(state.data.get(FACING.data)));
    }

    @Override
    public Entity createBlockEntity(BlockPos pos, BlockState state) {
        return new Entity(pos.data, state.data);
    }

    static final class Entity extends BlockEntityBase {
        boolean alternating;
        long displayPlatform;
        int filter;
        int kinds = 255;

        @Override
        public void writeCompoundTag(CompoundTag nbt) {
            super.writeCompoundTag(nbt);
            nbt.data.putBoolean("AlternatingLanguages", alternating);
            nbt.data.putLong("DisplayPlatform", displayPlatform);
            nbt.data.putInt("ServiceFilter", filter);
            nbt.data.putInt("ServiceKinds", kinds);
        }

        @Override
        public void readCompoundTag(CompoundTag nbt) {
            super.readCompoundTag(nbt);
            displayPlatform = nbt.data.getLong("DisplayPlatform");
            alternating = nbt.data.getBoolean("AlternatingLanguages");
            if (nbt.data.contains("ServiceKinds")) kinds = nbt.data.getInt("ServiceKinds") & 255;
            if (nbt.data.contains("ServiceFilter")) filter = Math.max(0, Math.min(2, nbt.data.getInt("ServiceFilter")));
        }

        Entity(net.minecraft.util.math.BlockPos pos, net.minecraft.block.BlockState state) {
            super(3, (world, p) -> true, (world, p) -> p, new BlockEntityType<>(RopeDoors.BOARD_DATA),
                    new BlockPos(pos), new BlockState(state));
            filter = state.isOf(RopeDoors.LIMITED_BOARD) || state.isOf(RopeDoors.LIMITED_RIGHT_BOARD) ? 1 : 2;
        }
        public boolean showArrivalNumber() { return false; }
        public boolean alternateLines() { return false; }
        public int textColorArrived() { return 0xFFCC44; }
        public int textColor() { return 0xFFFFFF; }
    }
}
