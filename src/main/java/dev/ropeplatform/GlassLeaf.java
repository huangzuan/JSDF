package dev.ropeplatform;

import dev.ropeplatform.TsuruhashiDoorItem.Layout;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Direction;
import org.mtr.mapping.holder.*;
import org.mtr.mapping.tool.HolderBase;
import org.mtr.mod.block.BlockAPGDoor;
import org.mtr.mod.block.BlockPSDAPGDoorBase;

import java.util.List;

class GlassLeaf extends BlockAPGDoor {
    static final IntegerProperty INDEX = IntegerProperty.of("leaf_index", 0, 3);
    static final BooleanProperty WIDE = BooleanProperty.of("wide");
    static final BooleanProperty TSURUHASHI = BooleanProperty.of("tsuruhashi");
    static final BooleanProperty SEPARATE = BooleanProperty.of("separate");
    static final EnumProperty<Layout> LAYOUT = EnumProperty.of("layout", Layout.class);

    GlassLeaf() {
        // Older saves have no style property and must retain the original APG behavior.
        setDefaultState(getDefaultState().with(TSURUHASHI.data, false).with(SEPARATE.data, false)
                .with(LAYOUT.data, Layout.DOUBLE));
    }

    @Override
    public void addBlockProperties(List<HolderBase<?>> properties) {
        super.addBlockProperties(properties);
        properties.add(INDEX);
        properties.add(WIDE);
        properties.add(TSURUHASHI);
        properties.add(SEPARATE);
        properties.add(LAYOUT);
    }

    static net.minecraft.block.BlockState state(Direction facing, int width, int index, boolean tsuruhashi, boolean separate) {
        return RopeDoors.LEAF.getDefaultState().with(FACING.data, facing)
                .with(HALF.data, DoubleBlockHalf.LOWER).with(UNLOCKED.data, true)
                .with(SIDE.data, index == 0 ? EnumSide.LEFT : EnumSide.RIGHT)
                .with(WIDE.data, width == 4).with(INDEX.data, index)
                .with(TSURUHASHI.data, tsuruhashi).with(SEPARATE.data, separate);
    }

    static int width(net.minecraft.block.BlockState state) {
        Layout layout = state.get(LAYOUT.data);
        return layout == Layout.DOUBLE && state.get(WIDE.data) ? 4 : layout.width;
    }

    @Override
    public void onPlaced2(World world, BlockPos pos, BlockState state, LivingEntity placer, ItemStack stack) {
        // The kit already places the complete horizontal row. MTR's inherited
        // placement callback would add a second door with default properties above it.
    }

    static boolean matches(net.minecraft.block.BlockState state, Direction facing, int width, int index,
                           boolean tsuruhashi, boolean separate, Layout layout) {
        return state.getBlock() instanceof GlassLeaf && state.get(FACING.data) == facing
                && width(state) == width && state.get(INDEX.data) == index
                && state.get(LAYOUT.data) == layout
                && state.get(TSURUHASHI.data) == tsuruhashi && state.get(SEPARATE.data) == separate;
    }

    @Override
    public BlockState getStateForNeighborUpdate2(BlockState state, org.mtr.mapping.holder.Direction direction,
            BlockState other, WorldAccess world, BlockPos pos, BlockPos neighborPos) {
        Direction facing = state.data.get(FACING.data);
        Direction right = facing.rotateYClockwise();
        if (direction.data.getAxis() != right.getAxis()) return state;
        int width = width(state.data);
        boolean tsuruhashi = state.data.get(TSURUHASHI.data);
        boolean separate = state.data.get(SEPARATE.data);
        int next = state.data.get(INDEX.data) + (direction.data == right ? 1 : -1);
        boolean valid;
        if (next < 0 || next >= width) {
            if (separate) return state;
            valid = other.data.getBlock() instanceof GlassGate gate && gate.width == width && gate.tsuruhashi == tsuruhashi
                    && other.data.get(GlassGate.PART) == (next < 0 ? 1 : 2)
                    && other.data.get(DoorBlock.FACING) == facing;
        } else {
            valid = other.data.isOf(this) && other.data.get(HALF.data) == state.data.get(HALF.data) && matches(other.data, facing, width, next, tsuruhashi, separate, state.data.get(LAYOUT.data));
        }
        return valid ? state : new BlockState(Blocks.AIR.getDefaultState());
    }

    @Override
    public ActionResult onUse2(BlockState state, World world, BlockPos pos, PlayerEntity player,
                               Hand hand, BlockHitResult hit) {
        return org.mtr.mod.block.IBlock.checkHoldingBrush(world, player, () -> {
            Direction facing = state.data.get(FACING.data);
            Direction right = facing.rotateYClockwise();
            int width = width(state.data);
            boolean unlocked = !state.data.get(UNLOCKED.data);
            var origin = pos.data.offset(right.getOpposite(), state.data.get(INDEX.data));
            for (int i = 0; i < width; i++) {
                var cell = origin.offset(right, i);
                var part = world.data.getBlockState(cell);
                if (part.isOf(this) && matches(part, facing, width, i, state.data.get(TSURUHASHI.data),
                        state.data.get(SEPARATE.data), state.data.get(LAYOUT.data))) {
                    world.data.setBlockState(cell, part.with(UNLOCKED.data, unlocked));
                    if (this instanceof NativeDoor) {
                        var other = cell.offset(state.data.get(HALF.data) == DoubleBlockHalf.UPPER ? Direction.DOWN : Direction.UP);
                        var opposite = world.data.getBlockState(other);
                        if (opposite.isOf(this)) world.data.setBlockState(other, opposite.with(UNLOCKED.data, unlocked));
                    }
                }
            }
        });
    }

    @Override
    public void onBreak2(World world, BlockPos pos, BlockState state, PlayerEntity player) {
        Direction facing = state.data.get(FACING.data);
        int index = state.data.get(INDEX.data);
        if (!state.data.get(SEPARATE.data)) {
            GlassGate.creativeBreak(world.data, pos.data, facing, index + 2, player.data);
        } else if (!world.data.isClient && player.data.isCreative() && index > 0) {
            var origin = pos.data.offset(facing.rotateYCounterclockwise(), index);
            if (matches(world.data.getBlockState(origin), facing, width(state.data), 0, state.data.get(TSURUHASHI.data), true, state.data.get(LAYOUT.data))) {
                world.data.setBlockState(origin, Blocks.AIR.getDefaultState(), NOTIFY_ALL | SKIP_DROPS);
            }
        }
    }

    @Override
    public ItemStack getPickStack2(BlockView world, BlockPos pos, BlockState state) {
        if (state.data.get(SEPARATE.data)) {
            return new ItemStack(new net.minecraft.item.ItemStack((state.data.get(TSURUHASHI.data) ? RopeDoors.TSURUHASHI_DOORS.get(state.data.get(LAYOUT.data)) : RopeDoors.GLASS_DOORS.get(state.data.get(LAYOUT.data)))));
        }
        var origin = pos.data.offset(state.data.get(FACING.data).rotateYCounterclockwise(), state.data.get(INDEX.data) + 2);
        var base = world.data.getBlockState(origin);
        return new ItemStack(Accent.pick(base.getBlock(), base));
    }

    @Override
    public VoxelShape getOutlineShape2(BlockState state, BlockView view, BlockPos pos, ShapeContext context) {
        boolean x = state.data.get(FACING.data).getAxis() == Direction.Axis.Z;
        if (this instanceof NativeDoor door) {
            boolean upper = state.data.get(HALF.data) == DoubleBlockHalf.UPPER;
            double height = upper && !door.fullHeight ? 8 : 16;
            return new VoxelShape(x ? createCuboidShape(0, 0, 6, 16, height, 10)
                    : createCuboidShape(6, 0, 0, 10, height, 16));
        }
        return new VoxelShape(x ? createCuboidShape(0, 0, 7, 16, 21, 9) : createCuboidShape(7, 0, 0, 9, 21, 16));
    }

    @Override
    public Entity createBlockEntity(BlockPos pos, BlockState state) {
        return new Entity(pos.data, state.data);
    }

    @Override
    public VoxelShape getCollisionShape2(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
        if (!state.data.get(TSURUHASHI.data) && !state.data.get(SEPARATE.data)) return super.getCollisionShape2(state, world, pos, context);
        double progress = world.data.getBlockEntity(pos.data) instanceof Entity entity ? entity.getDoorValue() : 0;
        if (progress <= 0) return getOutlineShape2(state, world, pos, context);
        if (progress >= 1) return VoxelShapes.empty();
        int index = state.data.get(INDEX.data);
        int width = width(state.data);
        Layout layout = state.data.get(LAYOUT.data);
        double covered = width * (1 - progress) / (layout == Layout.DOUBLE ? 2 : 1);
        double left = layout.retractsLeft ? Math.min(1, covered - index) : 0;
        double right = layout.retractsRight ? Math.max(0, width - covered - index) : 1;
        Direction axis = state.data.get(FACING.data).rotateYClockwise();
        double height = this instanceof NativeDoor door
                ? (state.data.get(HALF.data) == DoubleBlockHalf.UPPER && !door.fullHeight ? 8 : 16) : 21;
        var first = left > 0 ? barrier(axis, 0, left, height) : net.minecraft.util.shape.VoxelShapes.empty();
        var second = right < 1 ? barrier(axis, right, 1, height) : net.minecraft.util.shape.VoxelShapes.empty();
        return new VoxelShape(net.minecraft.util.shape.VoxelShapes.union(first, second));
    }

    private static net.minecraft.util.shape.VoxelShape barrier(Direction axis, double from, double to, double height) {
        boolean positive = axis.getDirection() == Direction.AxisDirection.POSITIVE;
        double low = 16 * (positive ? from : 1-to);
        double high = 16 * (positive ? to : 1-from);
        return axis.getAxis() == Direction.Axis.X ? createCuboidShape(low, 0, 6.4, high, height, 9.6)
                : createCuboidShape(6.4, 0, low, 9.6, height, high);
    }

    @Override
    public void onEntityCollision2(BlockState state, World world, BlockPos pos, org.mtr.mapping.holder.Entity entity) {
        if (!state.data.get(TSURUHASHI.data) && !state.data.get(SEPARATE.data)) super.onEntityCollision2(state, world, pos, entity);
    }

    @Override
    public void onStateReplaced2(BlockState state, World world, BlockPos pos, BlockState next, boolean moved) {
        if (!next.data.isOf(this) && state.data.get(TSURUHASHI.data) && state.data.get(INDEX.data) == 0
                && world.data instanceof ServerWorld server) {
            DoorNetwork.get(server).wideGateRemoved(pos.data);
        }
        super.onStateReplaced2(state, world, pos, next, moved);
    }

    static final class Entity extends BlockPSDAPGDoorBase.BlockEntityBase {
        private float platformProgress;
        private float previousProgress;
        private long receivedAt = Long.MIN_VALUE;
        Entity(net.minecraft.util.math.BlockPos pos, net.minecraft.block.BlockState state) {
            super(new BlockEntityType<>(RopeDoors.GLASS_DATA), new BlockPos(pos), new BlockState(state));
        }

        // Any one of the MTR doorway probes can drive both leaves.
        private Entity controller() {
            var state = getCachedState();
            int index = state.get(INDEX.data);
            if (getWorld() == null) return this;
            boolean upper = state.get(HALF.data) == DoubleBlockHalf.UPPER;
            if (index == 0 && !upper) return this;
            var origin = getPos().offset(state.get(FACING.data).rotateYCounterclockwise(), index);
            if (upper) origin = origin.down();
            if (getWorld().getBlockEntity(origin) instanceof Entity entity
                    && entity.getCachedState().isOf(state.getBlock())
                    && matches(entity.getCachedState(), state.get(FACING.data), width(state), 0,
                               state.get(TSURUHASHI.data), state.get(SEPARATE.data), state.get(LAYOUT.data))) return entity;
            return this;
        }

        @Override
        public void setDoorValue(double value) {
            if (!getCachedState().get(TSURUHASHI.data)) controller().applyValue(value);
        }

        private void applyValue(double value) {
            super.setDoorValue(value);
        }

        @Override
        public double getDoorValue() {
            if (getCachedState().get(TSURUHASHI.data)) return controller().platformProgress;
            return controller().readValue();
        }

        void setPlatformProgress(float progress) {
            if (!getCachedState().get(UNLOCKED.data)) progress = 0;
            if (platformProgress == progress) return;
            platformProgress = progress;
            if (getWorld() instanceof ServerWorld server) server.getChunkManager().markForUpdate(getPos());
        }

        float platformProgress(float delta) {
            return getWorld() != null && getWorld().getTime() == receivedAt
                    ? net.minecraft.util.math.MathHelper.lerp(delta, previousProgress, platformProgress)
                    : platformProgress;
        }

        @Override
        public void writeCompoundTag(CompoundTag nbt) {
            super.writeCompoundTag(nbt);
            if (getCachedState().get(TSURUHASHI.data)) nbt.putFloat("PlatformProgress", platformProgress);
        }

        @Override
        public void readCompoundTag(CompoundTag nbt) {
            super.readCompoundTag(nbt);
            if (nbt.contains("PlatformProgress")) {
                previousProgress = platformProgress;
                platformProgress = nbt.getFloat("PlatformProgress");
                receivedAt = getWorld() == null ? Long.MIN_VALUE : getWorld().getTime();
            }
        }

        private double readValue() {
            return ((dev.ropeplatform.mixin.DoorValueAccess) (Object) this).ropeDoors$localDoorValue();
        }
    }
}
