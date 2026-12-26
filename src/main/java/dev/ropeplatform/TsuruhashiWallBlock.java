package dev.ropeplatform;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.ShapeContext;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.item.ItemStack;
import net.minecraft.state.StateManager;
import net.minecraft.util.DyeColor;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.WorldView;

final class TsuruhashiWallBlock extends Block {
    TsuruhashiWallBlock(Settings settings) {
        super(settings);
        setDefaultState(getDefaultState().with(Accent.COLOR, DyeColor.BLUE).with(Accent.STICKERS, true));
    }

    @Override
    protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
        builder.add(DoorBlock.FACING, Accent.COLOR, Accent.STICKERS);
    }

    @Override
    public BlockState getPlacementState(ItemPlacementContext context) {
        return getDefaultState().with(DoorBlock.FACING, context.getHorizontalPlayerFacing());
    }

    @Override
    public VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
        return GlassGate.tsuruhashiCabinetShape(state.get(DoorBlock.FACING));
    }

    @Override
    public ItemStack getPickStack(WorldView world, BlockPos pos, BlockState state) {
        return Accent.pick(this, state);
    }
}
