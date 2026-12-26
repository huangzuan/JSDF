package dev.ropeplatform;

import net.minecraft.block.*;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.util.DyeColor;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.BooleanProperty;
import net.minecraft.state.property.DirectionProperty;
import net.minecraft.state.property.IntProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.BlockMirror;
import net.minecraft.util.BlockRotation;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.util.shape.VoxelShapes;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;

public class DoorBlock extends Block {
    enum Kind { POST, END, COLUMN, CROWN, CELL, ANCHOR, CLEARANCE }

    static final DirectionProperty FACING = Properties.HORIZONTAL_FACING;
    static final BooleanProperty OPEN = Properties.OPEN;
    static final BooleanProperty LEFT = BooleanProperty.of("left_rope");
    static final BooleanProperty RIGHT = BooleanProperty.of("right_rope");
    static final IntProperty WALL_SIDE = IntProperty.of("wall_side", 0, 2);

    static int wallSide(BlockState state) {
        return state.contains(WALL_SIDE) ? state.get(WALL_SIDE) : 0;
    }

    static Direction wallDirection(BlockState state) {
        int side = wallSide(state);
        return side == 0 ? null : side == 1 ? state.get(FACING).rotateYCounterclockwise()
                : state.get(FACING).rotateYClockwise();
    }

    static int detectWall(BlockView world, BlockPos pos, Direction facing) {
        for (int side = 1; side <= 2; side++) {
            Direction direction = side == 1 ? facing.rotateYCounterclockwise() : facing.rotateYClockwise();
            BlockPos wall = pos.offset(direction);
            BlockState target = world.getBlockState(wall);
            if (!(target.getBlock() instanceof DoorBlock)
                    && target.isSideSolidFullSquare(world, wall, direction.getOpposite())) return side;
        }
        return 0;
    }

    static float offset(BlockState state, Direction positive) {
        Direction wall = wallDirection(state);
        return wall == null ? 0 : (wall == positive ? 5F : -5F) / 16F;
    }

    private static VoxelShape shiftedShape(BlockState state, boolean head, boolean arms) {
        Direction wall = wallDirection(state);
        double x = wall.getOffsetX() * 5 / 16.0;
        double z = wall.getOffsetZ() * 5 / 16.0;
        VoxelShape shape = (head ? HEAD : POST_SHAPE).offset(x, 0, z);
        if (arms) {
            if (state.get(LEFT)) shape = VoxelShapes.union(shape, ARMS[state.get(FACING).rotateYCounterclockwise().getId()]);
            if (state.get(RIGHT)) shape = VoxelShapes.union(shape, ARMS[state.get(FACING).rotateYClockwise().getId()]);
            // Bridge the shifted cabinet to the existing arm at the block centre.
            if (state.get(LEFT) || state.get(RIGHT)) {
                shape = VoxelShapes.union(shape, VoxelShapes.cuboid(
                        Math.min(.5 + x, .5) - .0625, 0, Math.min(.5 + z, .5) - .0625,
                        Math.max(.5 + x, .5) + .0625, 1, Math.max(.5 + z, .5) + .0625));
            }
        }
        return shape;
    }

    private static final double EDGE = 0.5 - DoorDimensions.POST_RADIUS;
    private static final VoxelShape POST_SHAPE = VoxelShapes.cuboid(EDGE, 0, EDGE, 1 - EDGE, 1, 1 - EDGE);
    private static final VoxelShape HEAD = VoxelShapes.cuboid(EDGE, 0, EDGE, 1 - EDGE, 6.5 / 16, 1 - EDGE);
    private static final VoxelShape[][] HEADS = new VoxelShape[6][4];
    private static final VoxelShape[] ARMS = new VoxelShape[6];
    private static final VoxelShape[] BARRIERS = new VoxelShape[6];
    private static final VoxelShape[][] POSTS = new VoxelShape[6][4];

    static {
        ARMS[Direction.EAST.getId()] = VoxelShapes.cuboid(0.5, 0, 0.4375, 1, 1, 0.5625);
        ARMS[Direction.WEST.getId()] = VoxelShapes.cuboid(0, 0, 0.4375, 0.5, 1, 0.5625);
        ARMS[Direction.NORTH.getId()] = VoxelShapes.cuboid(0.4375, 0, 0, 0.5625, 1, 0.5);
        ARMS[Direction.SOUTH.getId()] = VoxelShapes.cuboid(0.4375, 0, 0.5, 0.5625, 1, 1);
        for (Direction facing : Direction.Type.HORIZONTAL) {
            int id = facing.getId();
            VoxelShape left = ARMS[facing.rotateYCounterclockwise().getId()];
            VoxelShape right = ARMS[facing.rotateYClockwise().getId()];
            BARRIERS[id] = VoxelShapes.union(left, right);
            HEADS[id][0] = HEAD;
            HEADS[id][1] = VoxelShapes.union(HEAD, left);
            HEADS[id][2] = VoxelShapes.union(HEAD, right);
            HEADS[id][3] = VoxelShapes.union(HEAD, BARRIERS[id]);
            POSTS[id][0] = POST_SHAPE;
            POSTS[id][1] = VoxelShapes.union(POST_SHAPE, left);
            POSTS[id][2] = VoxelShapes.union(POST_SHAPE, right);
            POSTS[id][3] = VoxelShapes.union(POST_SHAPE, BARRIERS[id]);
        }
    }

    final Kind kind;

    DoorBlock(Settings settings, Kind kind) {
        super(settings);
        this.kind = kind;
        setDefaultState(getStateManager().getDefaultState().with(FACING, Direction.NORTH)
                .with(OPEN, false).with(LEFT, false).with(RIGHT, false));
    }

    boolean isPost() {
        return kind == Kind.POST || kind == Kind.END;
    }

    @Override
    protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
        builder.add(FACING, OPEN, LEFT, RIGHT);
    }

    @Override
    public net.minecraft.item.ItemStack getPickStack(net.minecraft.world.WorldView world, BlockPos pos, BlockState state) {
        if (isPost()) return Accent.pick(this, state);
        if (kind == Kind.COLUMN) return Accent.pick(world.getBlockState(pos.down()).getBlock(), state);
        return super.getPickStack(world, pos, state);
    }

    @Override
    public BlockState getPlacementState(ItemPlacementContext context) {
        BlockState state = getDefaultState().with(FACING, context.getHorizontalPlayerFacing());
        return this == RopeDoors.WALL_POST ? state.with(WALL_SIDE,
                detectWall(context.getWorld(), context.getBlockPos(), state.get(FACING))) : state;
    }

    @Override
    public BlockState rotate(BlockState state, BlockRotation rotation) {
        return state.with(FACING, rotation.rotate(state.get(FACING)));
    }

    @Override
    public BlockState mirror(BlockState state, BlockMirror mirror) {
        BlockState result = state.rotate(mirror.getRotation(state.get(FACING)));
        if (mirror != BlockMirror.NONE && wallSide(state) != 0) result = result.with(WALL_SIDE, 3 - wallSide(state));
        return result;
    }

    static final class CabinetHead extends DoorBlock {
        CabinetHead(Settings settings) {
            super(settings, Kind.COLUMN);
            setDefaultState(getDefaultState().with(Accent.COLOR, DyeColor.BLUE).with(WALL_SIDE, 0));
        }

        @Override
        protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
            super.appendProperties(builder);
            builder.add(Accent.COLOR, WALL_SIDE);
        }
    }

    static final class Post extends WithEntity {
        Post(Settings settings, Kind kind) {
            super(settings, kind);
            setDefaultState(getDefaultState().with(Accent.COLOR, DyeColor.BLUE).with(WALL_SIDE, 0));
        }

        @Override
        protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
            super.appendProperties(builder);
            builder.add(Accent.COLOR, WALL_SIDE);
        }
    }

    static class WithEntity extends DoorBlock implements BlockEntityProvider {
        WithEntity(Settings settings, Kind kind) {
            super(settings, kind);
        }

        @Override
        public BlockEntity createBlockEntity(BlockPos pos, BlockState state) {
            return new SpanEntity(pos, state);
        }
    }

    @Override
    public BlockRenderType getRenderType(BlockState state) {
        return isPost() || kind == Kind.COLUMN ? BlockRenderType.MODEL : BlockRenderType.INVISIBLE;
    }

    @Override
    public VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
        if (wallSide(state) != 0 && (isPost() || kind == Kind.COLUMN)) return shiftedShape(state, kind == Kind.COLUMN, false);
        return isPost() ? POST_SHAPE : kind == Kind.COLUMN ? HEAD : VoxelShapes.empty();
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
        if (wallSide(state) != 0 && (isPost() || kind == Kind.COLUMN)) return shiftedShape(state, kind == Kind.COLUMN, true);
        int facing = state.get(FACING).getId();
        int arms = (state.get(LEFT) ? 1 : 0) + (state.get(RIGHT) ? 2 : 0);
        return switch (kind) {
            case CELL, ANCHOR -> state.get(OPEN) ? VoxelShapes.empty() : BARRIERS[facing];
            case POST, END -> POSTS[facing][arms];
            case COLUMN -> HEADS[facing][arms];
            case CROWN, CLEARANCE -> VoxelShapes.empty();
        };
    }

    @Override
    public void onBlockAdded(BlockState state, World world, BlockPos pos, BlockState old, boolean notify) {
        super.onBlockAdded(state, world, pos, old, notify);
        if (isPost() && !old.isOf(this) && world instanceof ServerWorld server) {
            DoorNetwork.get(server).postAdded(server, pos);
        }
    }

    @Override
    public void onStateReplaced(BlockState state, World world, BlockPos pos, BlockState next, boolean moved) {
        if (!next.isOf(this) && world instanceof ServerWorld server) {
            DoorNetwork.get(server).blockRemoved(server, pos, this);
        }
        super.onStateReplaced(state, world, pos, next, moved);
    }

}
