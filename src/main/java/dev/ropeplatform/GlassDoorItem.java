package dev.ropeplatform;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Direction;
import org.mtr.mapping.holder.StringIdentifiable;

import java.util.Map;
import dev.ropeplatform.TsuruhashiDoorItem.Layout;

final class GlassDoorItem extends BlockItem {
    private final Layout layout;

    GlassDoorItem(Layout layout) {
        super(RopeDoors.LEAF, new Settings());
        this.layout = layout;
    }

    @Override
    public void appendBlocks(Map<Block, Item> map, Item item) {
        // Legacy glass leaf blocks still pick their matching kit.
    }

    @Override
    public String getTranslationKey() {
        return getOrCreateTranslationKey();
    }

    @Override
    protected BlockState getPlacementState(ItemPlacementContext context) {
        if (layout == Layout.DOUBLE) return null;
        Direction facing = context.getHorizontalPlayerFacing();
        return GlassGate.hasClearance(context, facing, layout.width) ? leaf(facing, 0) : null;
    }

    @Override
    protected boolean place(ItemPlacementContext context, BlockState state) {
        Direction facing = state.get(GlassLeaf.FACING.data);
        BlockState[] row = new BlockState[layout.width];
        row[0] = state;
        for (int i = 1; i < row.length; i++) row[i] = leaf(facing, i);
        if (!GlassGate.placeRow(context, facing, row)) return false;

        return true;
    }

    private BlockState leaf(Direction facing, int index) {
        return GlassLeaf.state(facing, layout.width, index, false, true).with(GlassLeaf.LAYOUT.data, layout);
    }
}
