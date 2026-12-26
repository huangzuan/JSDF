package dev.ropeplatform;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.ShapeContext;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.item.ItemStack;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.IntProperty;
import net.minecraft.util.DyeColor;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;
import net.minecraft.world.WorldAccess;
import net.minecraft.world.WorldView;

class GlassGate extends Block {
    static final IntProperty PART = IntProperty.of("part", 0, 3);
    private static final VoxelShape X = createCuboidShape(0, 0, 5, 16, 22.5, 11);
    private static final VoxelShape Z = createCuboidShape(5, 0, 0, 11, 22.5, 16);
    private static final VoxelShape WIDE_X = createCuboidShape(0, 0, 4.5, 16, 21, 11.5);
    private static final VoxelShape WIDE_Z = createCuboidShape(4.5, 0, 0, 11.5, 21, 16);
    final int width;
    final boolean tsuruhashi;

    GlassGate(Settings settings, int width) {
        this(settings, width, false);
    }

    private GlassGate(Settings settings, int width, boolean tsuruhashi) {
        super(settings);
        this.width = width;
        this.tsuruhashi = tsuruhashi;
        setDefaultState(getDefaultState().with(PART, 0).with(Accent.COLOR, DyeColor.BLUE));
    }

    @Override
    protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
        builder.add(PART, DoorBlock.FACING, Accent.COLOR);
    }

    @Override
    public BlockState getPlacementState(ItemPlacementContext context) {
        Direction facing = context.getHorizontalPlayerFacing();
        return hasClearance(context, facing, width + 4) ? getDefaultState().with(DoorBlock.FACING, facing) : null;
    }

    static boolean hasClearance(ItemPlacementContext context, Direction facing, int length) {
        var world = context.getWorld();
        for (int i = 0; i < length; i++) {
            BlockPos cell = context.getBlockPos().offset(facing.rotateYClockwise(), i);
            if (!world.getWorldBorder().contains(cell) || world.isOutOfHeightLimit(cell.up())
                    || !world.isAir(cell.up()) || !world.isAir(cell)) return false;
            if (context.getPlayer() != null && !world.canPlayerModifyAt(context.getPlayer(), cell)) return false;
        }
        return true;
    }

    boolean place(ItemPlacementContext context, BlockState state) {
        Direction facing = state.get(DoorBlock.FACING);
        BlockState[] row = new BlockState[width + 4];
        row[0] = state;
        row[1] = state.with(PART, 1);
        for (int i = 0; i < width; i++) row[i + 2] = GlassLeaf.state(facing, width, i, tsuruhashi, false);
        row[width + 2] = state.with(PART, 2);
        row[width + 3] = state.with(PART, 3);
        if (!placeRow(context, facing, row)) return false;
        if (tsuruhashi && context.getWorld() instanceof net.minecraft.server.world.ServerWorld server) {
            DoorNetwork.get(server).wideGateAdded(context.getBlockPos().offset(facing.rotateYClockwise(), 2), facing, width);
        }
        return true;
    }

    static boolean placeRow(ItemPlacementContext context, Direction facing, BlockState[] row) {
        World world = context.getWorld();
        BlockPos start = context.getBlockPos();
        Direction right = facing.rotateYClockwise();
        for (int i = 0; i < row.length; i++) {
            BlockPos cell = start.offset(right, i);
            if (!world.isAir(cell) || !world.setBlockState(cell, row[i], NOTIFY_LISTENERS | FORCE_STATE)) {
                for (int j = 0; j < i; j++) {
                    BlockPos previous = start.offset(right, j);
                    if (world.getBlockState(previous) == row[j]) {
                        world.setBlockState(previous, Blocks.AIR.getDefaultState(), NOTIFY_LISTENERS | FORCE_STATE);
                    }
                }
                return false;
            }
        }
        for (int i = 0; i < row.length; i++) world.updateNeighbors(start.offset(right, i), row[i].getBlock());
        return true;
    }

    @Override
    public BlockState getStateForNeighborUpdate(BlockState state, Direction direction, BlockState other,
            WorldAccess world, BlockPos pos, BlockPos neighborPos) {
        if (this == RopeDoors.GATE3 && state.get(PART) < 3) return state;
        Direction facing = state.get(DoorBlock.FACING);
        Direction right = facing.rotateYClockwise();
        if (direction.getAxis() != right.getAxis()) return state;
        int index = state.get(PART);
        int next = index + (direction == right ? 1 : -1);
        if (next < 0 || next > 3) return state;
        boolean valid;
        if (index == 1 && next == 2 || index == 2 && next == 1) {
            valid = GlassLeaf.matches(other, facing, width, index == 1 ? 0 : width - 1, tsuruhashi, false,
                    TsuruhashiDoorItem.Layout.DOUBLE);
        } else {
            valid = other.isOf(this) && other.get(PART) == next && other.get(DoorBlock.FACING) == facing;
        }
        return valid ? state : Blocks.AIR.getDefaultState();
    }

    static void creativeBreak(World world, BlockPos pos, Direction facing, int offset, PlayerEntity player) {
        if (world.isClient || !player.isCreative() || offset == 0) return;
        BlockPos origin = pos.offset(facing.rotateYCounterclockwise(), offset);
        BlockState base = world.getBlockState(origin);
        if (base.getBlock() instanceof GlassGate && base.get(PART) == 0 && base.get(DoorBlock.FACING) == facing) {
            world.setBlockState(origin, Blocks.AIR.getDefaultState(), NOTIFY_ALL | SKIP_DROPS);
        }
    }

    @Override
    public BlockState onBreak(World world, BlockPos pos, BlockState state, PlayerEntity player) {
        int part = state.get(PART);
        if (this != RopeDoors.GATE3 || part == 3) {
            creativeBreak(world, pos, state.get(DoorBlock.FACING), part < 2 ? part : part + width, player);
        }
        return super.onBreak(world, pos, state, player);
    }

    @Override
    public ItemStack getPickStack(WorldView world, BlockPos pos, BlockState state) {
        return Accent.pick(this, state);
    }

    @Override
    public VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
        Direction facing = state.get(DoorBlock.FACING);
        return tsuruhashi ? tsuruhashiCabinetShape(facing) : facing.getAxis() == Direction.Axis.Z ? X : Z;
    }

    static VoxelShape tsuruhashiCabinetShape(Direction facing) {
        return facing.getAxis() == Direction.Axis.Z ? WIDE_X : WIDE_Z;
    }

    static final class Tsuruhashi extends GlassGate {
        Tsuruhashi(Settings settings) {
            super(settings, RopeDoors.TSURUHASHI_WIDTH, true);
            setDefaultState(getDefaultState().with(Accent.STICKERS, true));
        }

        @Override
        protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
            super.appendProperties(builder);
            builder.add(Accent.STICKERS);
        }
    }
}
