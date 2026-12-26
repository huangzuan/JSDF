package dev.ropeplatform;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.state.property.BooleanProperty;
import net.minecraft.state.property.EnumProperty;
import net.minecraft.util.DyeColor;
import net.minecraft.util.math.BlockPos;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

final class Accent extends BlockItem {
    static final EnumProperty<DyeColor> COLOR = EnumProperty.of("accent", DyeColor.class);
    static final BooleanProperty STICKERS = BooleanProperty.of("stickers");
    static final List<Accent> ITEMS = new ArrayList<>();
    final DyeColor color;
    final boolean stickers;
    final int cabinetPart;

    private Accent(Block block, DyeColor color, boolean stickers) {
        this(block, color, stickers, -1);
    }

    private Accent(Block block, DyeColor color, boolean stickers, int cabinetPart) {
        super(block, new Item.Settings());
        this.cabinetPart = cabinetPart;
        this.color = color;
        this.stickers = stickers;
    }

    static void register(Block block, String name) {
        for (DyeColor color : DyeColor.values()) {
            String path = color == DyeColor.BLUE ? name : color.getName() + "_" + name;
            ITEMS.add(Registry.register(Registries.ITEM, RopeDoors.id(path), new Accent(block, color, true)));
        }
    }

    static void registerCabinets(Block block) {
        for (int part = 0; part < 3; part++) {
            for (DyeColor color : DyeColor.values()) {
                String path = (color == DyeColor.RED ? "" : color.getName() + "_") + "glass_gate_" + part;
                ITEMS.add(Registry.register(Registries.ITEM, RopeDoors.id(path), new Accent(block, color, true, part)));
            }
        }
    }

    @Override
    protected BlockState getPlacementState(ItemPlacementContext context) {
        if (cabinetPart < 0) return super.getPlacementState(context);
        BlockState state = getBlock().getDefaultState().with(GlassGate.PART, cabinetPart)
                .with(COLOR, color).with(DoorBlock.FACING, context.getHorizontalPlayerFacing());
        return canPlace(context, state) ? state : null;
    }

    static void registerWithoutStickers(Block block, String name) {
        ITEMS.add(Registry.register(Registries.ITEM, RopeDoors.id(name), new Accent(block, DyeColor.BLUE, false)));
    }

    @Override
    public void appendBlocks(Map<Block, Item> map, Item item) {
        // Keep the original item as the canonical block mapping for existing saves.
        if (cabinetPart < 0 && color == DyeColor.BLUE && stickers) super.appendBlocks(map, item);
    }

    @Override
    public String getTranslationKey() {
        return getOrCreateTranslationKey();
    }

    @Override
    protected boolean place(ItemPlacementContext context, BlockState state) {
        if (getBlock() == RopeDoors.TSURUHASHI) return false;
        state = state.with(COLOR, color);
        if (state.contains(STICKERS)) state = state.with(STICKERS, stickers);
        if (cabinetPart >= 0) return super.place(context, state.with(GlassGate.PART, cabinetPart));
        if (getBlock() instanceof GlassGate gate) return gate.place(context, state);
        if (state.isOf(RopeDoors.PANEL) || state.isOf(RopeDoors.TSURUHASHI_WALL)) {
            return super.place(context, state);
        }
        BlockPos base = context.getBlockPos();
        var world = context.getWorld();
        for (int i = 1; i < DoorDimensions.CLEARANCE; i++) {
            BlockPos cell = base.up(i);
            if (world.isOutOfHeightLimit(cell) || !world.isAir(cell)) return false;
        }
        return super.place(context, state);
    }

    static ItemStack pick(Block block, BlockState head) {
        DyeColor color = head.contains(COLOR) ? head.get(COLOR) : DyeColor.BLUE;
        boolean stickers = !head.contains(STICKERS) || head.get(STICKERS);
        if (block == RopeDoors.GATE3 && head.contains(GlassGate.PART)) {
            for (Accent item : ITEMS) {
                if (item.getBlock() == block && item.cabinetPart == head.get(GlassGate.PART)
                        && item.cabinetPart >= 0 && item.color == color) return new ItemStack(item);
            }
        }
        for (Accent item : ITEMS) {
            if (item.cabinetPart < 0 && item.getBlock() == block && item.stickers == stickers && (!stickers || item.color == color)) {
                return new ItemStack(item);
            }
        }
        return ItemStack.EMPTY;
    }
}
