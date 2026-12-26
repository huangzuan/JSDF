package dev.ropeplatform;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerChunkEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.entity.BlockEntityType;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

import java.util.EnumMap;
import java.util.Map;

public final class RopeDoors implements ModInitializer {
    public static final String ID = "mtr_rope_platform_doors";
    static final Logger LOG = LoggerFactory.getLogger("JSDF");
    public static final DoorBlock POST = block("post", DoorBlock.Kind.POST);
    public static final DoorBlock END = block("end_post", DoorBlock.Kind.END);
    public static final DoorBlock WALL_POST = block("wall_post", DoorBlock.Kind.POST);
    public static final DoorBlock COLUMN = block("column", DoorBlock.Kind.COLUMN);
    public static final DoorBlock CROWN = block("crown", DoorBlock.Kind.CROWN);
    public static final DoorBlock CELL = block("span_cell", DoorBlock.Kind.CELL);
    public static final DoorBlock ANCHOR = block("span_anchor", DoorBlock.Kind.ANCHOR);
    public static final DoorBlock CLEARANCE = block("clearance", DoorBlock.Kind.CLEARANCE);
    public static final BlockEntityType<SpanEntity> RENDER_DATA = Registry.register(Registries.BLOCK_ENTITY_TYPE,
            id("span"), BlockEntityType.Builder.create(SpanEntity::new, POST, END, WALL_POST, ANCHOR).build(null));
    static final Block PANEL = Registry.register(Registries.BLOCK, id("fixed_panel"),
            new FixedPanelBlock(AbstractBlock.Settings.create().strength(2).sounds(BlockSoundGroup.METAL)
                    .nonOpaque().pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK)));
    static final GlassGate GATE3 = gate(3);
    static final GlassGate GATE4 = gate(4);
    static final int TSURUHASHI_WIDTH = 3;
    static final GlassGate TSURUHASHI = Registry.register(Registries.BLOCK, id("tsuruhashi_gate"),
            new GlassGate.Tsuruhashi(AbstractBlock.Settings.create().strength(2).sounds(BlockSoundGroup.METAL)
                    .nonOpaque().pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK)));
    static final GlassLeaf LEAF = Registry.register(Registries.BLOCK, id("glass_leaf"), new GlassLeaf());
    static final Map<TsuruhashiDoorItem.Layout, TsuruhashiDoorItem> TSURUHASHI_DOORS = registerTsuruhashiDoors();
    static final Map<TsuruhashiDoorItem.Layout, GlassDoorItem> GLASS_DOORS = new EnumMap<>(TsuruhashiDoorItem.Layout.class);
    static final Block TSURUHASHI_WALL = Registry.register(Registries.BLOCK, id("tsuruhashi_wall"),
            new TsuruhashiWallBlock(AbstractBlock.Settings.create().strength(2).sounds(BlockSoundGroup.METAL)
                    .nonOpaque().pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK)));
    static final BlockEntityType<GlassLeaf.Entity> GLASS_DATA = Registry.register(Registries.BLOCK_ENTITY_TYPE,
            id("glass_leaf"), BlockEntityType.Builder.create(GlassLeaf.Entity::new, LEAF).build(null));

    private static GlassGate gate(int width) {
        return Registry.register(Registries.BLOCK, id("glass_gate_" + width), new GlassGate(
                AbstractBlock.Settings.create().strength(2).sounds(BlockSoundGroup.METAL).nonOpaque()
                        .pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK), width));
    }

    private static Map<TsuruhashiDoorItem.Layout, TsuruhashiDoorItem> registerTsuruhashiDoors() {
        var items = new EnumMap<TsuruhashiDoorItem.Layout, TsuruhashiDoorItem>(TsuruhashiDoorItem.Layout.class);
        for (var layout : TsuruhashiDoorItem.Layout.values()) {
            items.put(layout, Registry.register(Registries.ITEM, id(layout.itemId()), new TsuruhashiDoorItem(layout)));
        }
        return items;
    }

    static final int maxSpan = DoorDimensions.MAX_SPAN;

    @Override
    public void onInitialize() {
        long started = System.nanoTime();
        var loader = FabricLoader.getInstance();
        var version = loader.getModContainer(ID).orElseThrow().getMetadata().getVersion();
        var mtr = loader.getModContainer("mtr").orElseThrow().getMetadata().getVersion();
        LOG.info("╭──◆ JSDF  /  駅設備  ──  v{}  ·  MTR {}  ·  {}", version, mtr, loader.getEnvironmentType());
        for (var layout : TsuruhashiDoorItem.Layout.values()) {
            if (layout != TsuruhashiDoorItem.Layout.DOUBLE) {
                GLASS_DOORS.put(layout, Registry.register(Registries.ITEM, id("glass_door_" + layout.id), new GlassDoorItem(layout)));
            }
        }
        Accent.register(POST, "post");
        Accent.register(END, "end_post");
        Accent.register(PANEL, "fixed_panel");
        Accent.register(GATE3, "glass_gate_3");
        Accent.registerCabinets(GATE3);
        Accent.register(GATE4, "glass_gate_4");
        Accent.register(TSURUHASHI, "tsuruhashi_gate");
        Accent.register(TSURUHASHI_WALL, "tsuruhashi_wall");
        Accent.registerWithoutStickers(TSURUHASHI, "tsuruhashi_gate_plain");
        Accent.registerWithoutStickers(TSURUHASHI_WALL, "tsuruhashi_wall_plain");
        Accent.register(WALL_POST, "wall_post");
        Registry.register(Registries.ITEM_GROUP, id("station_facilities"), FabricItemGroup.builder()
                .displayName(Text.translatable("itemGroup." + ID + ".station_facilities"))
                .icon(() -> new ItemStack(TSURUHASHI_DOORS.get(TsuruhashiDoorItem.Layout.LEFT_2)))
                .entries((context, entries) -> {
                    Accent.ITEMS.stream().filter(item -> item.getBlock() != TSURUHASHI && item.getBlock() != POST && item.getBlock() != END).forEach(entries::add);
                    GLASS_DOORS.values().forEach(entries::add);
                    TSURUHASHI_DOORS.forEach((layout, item) -> {
                        if (layout != TsuruhashiDoorItem.Layout.DOUBLE) entries.add(item);
                    });
                }).build());
        LOG.info("├──● PLATFORM  │ 站台门及设施已注册 · 玻璃门布局 {}", GLASS_DOORS.size());
        ServerChunkEvents.CHUNK_LOAD.register((world, chunk) -> {
            DoorNetwork network = DoorNetwork.get(world);
            network.chunkLoaded(chunk.getPos());
            for (var pos : chunk.getBlockEntityPositions()) {
                var state = chunk.getBlockState(pos);
                if (state.isOf(LEAF) && state.get(GlassLeaf.TSURUHASHI.data) && state.get(GlassLeaf.INDEX.data) == 0) {
                    network.wideGateAdded(pos, state.get(GlassLeaf.FACING.data), GlassLeaf.width(state));
                }
            }
        });
        ServerChunkEvents.CHUNK_UNLOAD.register((world, chunk) -> DoorNetwork.get(world).wideGateChunkUnloaded(chunk.getPos()));
        ServerTickEvents.END_WORLD_TICK.register(world -> DoorNetwork.get(world).tick(world));
        ServerLifecycleEvents.SERVER_STOPPED.register(server -> TrainDoors.reset());
        LOG.info("╰──● NETWORK   │ 区块与列车联动已注册 · 公共初始化 {} ms",
                (System.nanoTime() - started) / 1_000_000);
    }

    public static Identifier id(String path) {
        return new Identifier(ID, path);
    }

    private static DoorBlock block(String name, DoorBlock.Kind kind) {
        var settings = AbstractBlock.Settings.create().strength(2).sounds(BlockSoundGroup.METAL)
                .nonOpaque().dynamicBounds().pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK);
        var block = switch (kind) {
            case COLUMN -> new DoorBlock.CabinetHead(settings);
            case POST, END -> new DoorBlock.Post(settings, kind);
            case ANCHOR -> new DoorBlock.WithEntity(settings, kind);
            default -> new DoorBlock(settings, kind);
        };
        return Registry.register(Registries.BLOCK, id(name), block);
    }
}
