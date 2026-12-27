
package dev.ropeplatform;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.ShapeContext;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.util.DyeColor;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.BooleanProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.BlockMirror;
import net.minecraft.util.BlockRotation;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.WorldAccess;

final class FixedPanelBlock extends Block {
    private static final BooleanProperty LEFT = BooleanProperty.of("left_trim");
    private static final BooleanProperty RIGHT = BooleanProperty.of("right_trim");
    static final BooleanProperty LEFT_END = BooleanProperty.of("left_end");
    static final BooleanProperty RIGHT_END = BooleanProperty.of("right_end");

    private static final VoxelShape ALONG_X = createCuboidShape(0, 0, 6, 16, 22.5, 10);
    private static final VoxelShape ALONG_Z = createCuboidShape(6, 0, 0, 10, 22.5, 16);

    FixedPanelBlock(Settings settings) {
        super(settings);
        setDefaultState(getDefaultState()
                .with(LEFT, false)
                .with(RIGHT, false)
                .with(LEFT_END, false)
                .with(RIGHT_END, false)
                .with(Accent.COLOR, DyeColor.BLUE));
    }

    @Override
    protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
        builder.add(Properties.HORIZONTAL_FACING, LEFT, RIGHT,
                LEFT_END, RIGHT_END, Accent.COLOR);
    }

    @Override
    public net.minecraft.item.ItemStack getPickStack(
            net.minecraft.world.BlockView world,
            BlockPos pos,
            BlockState state) {
        return Accent.pick(this, state);
    }

    @Override
    public BlockState getPlacementState(ItemPlacementContext context) {
        BlockPos pos = context.getBlockPos();

        if (context.getWorld().isOutOfHeightLimit(pos.up())
                || !context.getWorld().isAir(pos.up())) {
            return null;
        }

        Direction facing = context.getHorizontalPlayerFacing();

        return trim(
                getDefaultState().with(Properties.HORIZONTAL_FACING, facing),
                context.getWorld(),
                pos
        );
    }

    private static BlockState trim(BlockState state, BlockView world, BlockPos pos) {
        Direction facing = state.get(Properties.HORIZONTAL_FACING);
        Direction right = facing.rotateYClockwise();

        state = edge(
                state,
                world,
                pos.offset(right.getOpposite()),
                facing,
                LEFT,
                LEFT_END
        );

        return edge(
                state,
                world,
                pos.offset(right),
                facing,
                RIGHT,
                RIGHT_END
        );
    }

    private static BlockState edge(
            BlockState state,
            BlockView world,
            BlockPos neighborPos,
            Direction facing,
            BooleanProperty trim,
            BooleanProperty end) {

        BlockState neighbor = world.getBlockState(neighborPos);

        boolean post =
                neighbor.getBlock() instanceof DoorBlock block && block.isPost()
                || neighbor.getBlock() instanceof GlassGate
                && (neighbor.get(GlassGate.PART) == 0
                || neighbor.get(GlassGate.PART) == 3);

        boolean aligned =
                (post || neighbor.isOf(state.getBlock()))
                && neighbor.get(Properties.HORIZONTAL_FACING).getAxis()
                == facing.getAxis();

        // Automatically connect to full solid blocks.
        boolean solid = neighbor.isFullCube(world, neighborPos);

        return state
                .with(trim, aligned && post)
                .with(end, !aligned && !solid);
    }

    @Override
    public BlockState getStateForNeighborUpdate(
            BlockState state,
            Direction direction,
            BlockState neighbor,
            WorldAccess world,
            BlockPos pos,
            BlockPos neighborPos) {

        return direction.getAxis().isHorizontal()
                ? trim(state, world, pos)
                : state;
    }

    @Override
    public VoxelShape getOutlineShape(
            BlockState state,
            BlockView world,
            BlockPos pos,
            ShapeContext context) {

        return state.get(Properties.HORIZONTAL_FACING).getAxis()
                == Direction.Axis.Z
                ? ALONG_X
                : ALONG_Z;
    }

    @Override
    public BlockState rotate(BlockState state, BlockRotation rotation) {
        return state.with(
                Properties.HORIZONTAL_FACING,
                rotation.rotate(state.get(Properties.HORIZONTAL_FACING))
        );
    }

    @Override
    public BlockState mirror(BlockState state, BlockMirror mirror) {
        if (mirror == BlockMirror.NONE) {
            return state;
        }

        return state.rotate(
                        mirror.getRotation(state.get(Properties.HORIZONTAL_FACING)))
                .with(LEFT, state.get(RIGHT))
                .with(RIGHT, state.get(LEFT))
                .with(LEFT_END, state.get(RIGHT_END))
                .with(RIGHT_END, state.get(LEFT_END));
    }
}
