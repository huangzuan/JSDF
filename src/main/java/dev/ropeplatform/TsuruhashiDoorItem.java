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

final class TsuruhashiDoorItem extends BlockItem {
    enum Layout implements StringIdentifiable {
        DOUBLE("double", RopeDoors.TSURUHASHI_WIDTH, true, true),
        LEFT_1("left_1", 1, true, false),
        RIGHT_1("right_1", 1, false, true),
        LEFT_2("left_2", 2, true, false),
        RIGHT_2("right_2", 2, false, true);

        final String id;
        final int width;
        final boolean retractsLeft;
        final boolean retractsRight;

        Layout(String id, int width, boolean retractsLeft, boolean retractsRight) {
            this.id = id;
            this.width = width;
            this.retractsLeft = retractsLeft;
            this.retractsRight = retractsRight;
        }

        @Override
        public String asString2() {
            return id;
        }

        String itemId() {
            return this == DOUBLE ? "tsuruhashi_door" : "tsuruhashi_door_" + id;
        }
    }

    private final Layout layout;

    TsuruhashiDoorItem(Layout layout) {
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
        if (context.getWorld() instanceof ServerWorld server) {
            DoorNetwork.get(server).wideGateAdded(context.getBlockPos(), facing, layout.width);
        }
        return true;
    }

    private BlockState leaf(Direction facing, int index) {
        return GlassLeaf.state(facing, layout.width, index, true, true).with(GlassLeaf.LAYOUT.data, layout);
    }
}
