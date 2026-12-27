package dev.ropeplatform;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.item.BlockItem;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.world.World;
import org.mtr.mod.block.IBlock.DoubleBlockHalf;
import org.mtr.mod.block.IBlock.EnumSide;

/** A pair of original MTR leaves spanning three or four platform cells. */
public final class NativeDoor extends GlassLeaf {
    final boolean fullHeight;

    NativeDoor(boolean fullHeight) {
        this.fullHeight = fullHeight;
    }

    @Override
    public boolean hasDynamicBounds() {
        // Collision follows the live block entity, not the state at registry initialization.
        return true;
    }

    static final class Kit extends BlockItem {
        private final int width;

        Kit(NativeDoor block, int width) {
            super(block, new Settings());
            this.width = width;
        }

        @Override
        public String getTranslationKey() {
            return getOrCreateTranslationKey();
        }

        @Override
        protected BlockState getPlacementState(ItemPlacementContext context) {
            var facing = context.getHorizontalPlayerFacing();
            if (!GlassGate.hasClearance(context, facing, width)) return null;
            return cell(facing, 0);
        }

        private BlockState cell(Direction facing, int index) {
            return getBlock().getDefaultState().with(FACING.data, facing)
                    .with(HALF.data, DoubleBlockHalf.LOWER).with(UNLOCKED.data, true)
                    .with(SIDE.data, index == 0 ? EnumSide.LEFT : EnumSide.RIGHT)
                    .with(WIDE.data, width == 4).with(INDEX.data, index)
                    .with(SEPARATE.data, true);
        }

        @Override
        protected boolean place(ItemPlacementContext context, BlockState state) {
            World world = context.getWorld();
            Direction facing = state.get(FACING.data);
            Direction right = facing.rotateYClockwise();
            BlockPos start = context.getBlockPos();
            if (!GlassGate.hasClearance(context, facing, width)) return false;
            for (int i = 0; i < width; i++) {
                BlockPos pos = start.offset(right, i);
                BlockState bottom = cell(facing, i);
                if (!world.setBlockState(pos, bottom, NOTIFY_LISTENERS | FORCE_STATE)
                        || !world.setBlockState(pos.up(), bottom.with(HALF.data, DoubleBlockHalf.UPPER),
                                NOTIFY_LISTENERS | FORCE_STATE)) {
                    for (int j = 0; j <= i; j++) {
                        BlockPos previous = start.offset(right, j);
                        for (BlockPos part : new BlockPos[]{previous, previous.up()}) {
                            if (world.getBlockState(part).isOf(getBlock())) {
                                world.setBlockState(part, Blocks.AIR.getDefaultState(), NOTIFY_LISTENERS | FORCE_STATE);
                            }
                        }
                    }
                    return false;
                }
            }
            for (int i = 0; i < width; i++) {
                BlockPos pos = start.offset(right, i);
                world.updateNeighbors(pos, getBlock());
                world.updateNeighbors(pos.up(), getBlock());
            }
            return true;
        }
    }

    @Override
    public org.mtr.mapping.holder.BlockState getStateForNeighborUpdate2(
            org.mtr.mapping.holder.BlockState state, org.mtr.mapping.holder.Direction direction,
            org.mtr.mapping.holder.BlockState other, org.mtr.mapping.holder.WorldAccess world,
            org.mtr.mapping.holder.BlockPos pos, org.mtr.mapping.holder.BlockPos neighborPos) {
        boolean upper = state.data.get(HALF.data) == DoubleBlockHalf.UPPER;
        if (direction.data == (upper ? Direction.DOWN : Direction.UP)) {
            boolean valid = other.data.isOf(this) && other.data.get(HALF.data) != state.data.get(HALF.data)
                    && other.data.get(INDEX.data).equals(state.data.get(INDEX.data))
                    && other.data.get(FACING.data) == state.data.get(FACING.data)
                    && width(other.data) == width(state.data);
            return valid ? state : new org.mtr.mapping.holder.BlockState(Blocks.AIR.getDefaultState());
        }
        return super.getStateForNeighborUpdate2(state, direction, other, world, pos, neighborPos);
    }

    @Override
    public org.mtr.mapping.holder.ItemStack getPickStack2(org.mtr.mapping.holder.BlockView world,
            org.mtr.mapping.holder.BlockPos pos, org.mtr.mapping.holder.BlockState state) {
        return new org.mtr.mapping.holder.ItemStack(new net.minecraft.item.ItemStack(
                RopeDoors.NATIVE_KITS[(fullHeight ? 2 : 0) + width(state.data) - 3]));
    }

    @Override
    public void onBreak2(org.mtr.mapping.holder.World world, org.mtr.mapping.holder.BlockPos pos,
            org.mtr.mapping.holder.BlockState state, org.mtr.mapping.holder.PlayerEntity player) {
        if (!world.data.isClient && player.data.isCreative()) {
            var origin = pos.data.offset(state.data.get(FACING.data).rotateYCounterclockwise(), state.data.get(INDEX.data));
            if (state.data.get(HALF.data) == DoubleBlockHalf.UPPER) origin = origin.down();
            if (!origin.equals(pos.data) && world.data.getBlockState(origin).isOf(this)) {
                world.data.setBlockState(origin, Blocks.AIR.getDefaultState(), NOTIFY_ALL | SKIP_DROPS);
            }
        }
    }

}
