package dev.ropeplatform;

import dev.ropeplatform.TsuruhashiDoorItem.Layout;
import net.fabricmc.fabric.api.gametest.v1.FabricGameTest;
import net.minecraft.block.Blocks;
import net.minecraft.block.ShapeContext;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.test.GameTest;
import net.minecraft.test.TestContext;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;

import net.minecraft.block.Block;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.Vec3d;
import org.mtr.core.data.Vehicle;
import org.mtr.core.data.VehicleCar;
import org.mtr.core.serializer.JsonReader;
import org.mtr.core.tool.Vector;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.ObjectArrayList;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.ObjectObjectImmutablePair;

import java.util.EnumMap;

public final class DoorGameTests implements FabricGameTest {
    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 90)
    public void manualConnector(TestContext test) {
        var world = test.getWorld();
        var first = test.getAbsolutePos(new BlockPos(0, 24, 0));
        var last = first.east(4);
        post(world, first, Direction.NORTH);
        post(world, last, Direction.NORTH);
        var network = DoorNetwork.get(world);
        test.runAtTick(3, () -> {
            test.assertTrue(world.isAir(first.east()), "Posts linked automatically");
            test.assertTrue(network.link(world, last, first, false), "Reverse connection failed");
            test.assertTrue(barrier(world, first.east()), "Missing rope");
            test.assertTrue(network.link(world, first, last, true), "Disconnect failed");
        });
        test.runAtTick(6, () -> {
            test.assertTrue(world.isAir(first.east()), "Disconnected span returned");
            test.assertTrue(network.link(world, first, last, false), "Manual reconnection failed");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 90)
    public void nativeWideDoors(TestContext test) {
        var world = test.getWorld();
        var player = test.createMockCreativePlayer();
        int index = 0;
        for (var kit : RopeDoors.NATIVE_KITS) {
            int width = 3 + index % 2;
            for (int rotation = 0; rotation < 4; rotation++) {
                player.setYaw(rotation * 90);
                var start = test.getAbsolutePos(new BlockPos(1, 130 + index * 12 + rotation * 3, 1));
                var hit = new BlockHitResult(Vec3d.ofCenter(start), Direction.UP, start, false);
                var context = new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(kit), hit);
                test.assertTrue(kit.place(context).isAccepted(), "Native kit placement failed");
                var right = world.getBlockState(start).get(GlassLeaf.FACING.data).rotateYClockwise();
                for (int i = 0; i < width; i++) {
                    var pos = start.offset(right, i);
                    for (var cell : new BlockPos[]{pos, pos.up()}) {
                        var state = world.getBlockState(cell);
                        test.assertTrue(state.isOf(kit.getBlock()) && GlassLeaf.width(state) == width,
                                "Wrong native door cell");
                        test.assertTrue(state.getBlock().getPickStack(world, cell, state).isOf(kit), "Wrong kit");
                    }
                }
                var probe = (GlassLeaf.Entity) world.getBlockEntity(start.offset(right, 1));
                probe.setDoorValue(.75);
                var end = (GlassLeaf.Entity) world.getBlockEntity(start.offset(right, width-1).up());
                test.assertTrue(end.getDoorValue() == .75, "Upper leaf not linked");
                world.breakBlock(start.offset(right, 1).up(), false);
                for (int i = 0; i < width; i++) {
                    var pos = start.offset(right, i);
                    test.assertTrue(world.isAir(pos) && world.isAir(pos.up()), "Native door left fragments");
                }
            }
            index++;
        }
        test.complete();
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 100)
    public void wallConnectionLifecycle(TestContext test) {
        var world = test.getWorld();
        var positions = new java.util.ArrayList<BlockPos>();
        int index = 0;
        for (Direction facing : Direction.Type.HORIZONTAL) {
            var pos = test.getAbsolutePos(new BlockPos(2, 52 + index++ * 4, 2));
            positions.add(pos);
            var direction = facing.rotateYClockwise();
            world.setBlockState(pos, RopeDoors.WALL_POST.getDefaultState().with(DoorBlock.FACING, facing));
            for (int y = 0; y < DoorDimensions.CLEARANCE; y++) {
                world.setBlockState(pos.offset(direction, 6).up(y), Blocks.STONE.getDefaultState());
            }
        }
        var cross = test.getAbsolutePos(new BlockPos(2, 72, 2));
        cross = new BlockPos((cross.getX() & ~15) + 15, cross.getY(), cross.getZ());
        final BlockPos boundary = cross;
        world.setBlockState(boundary, RopeDoors.WALL_POST.getDefaultState().with(DoorBlock.FACING, Direction.NORTH));
        world.setBlockState(boundary.east(3), Blocks.GLASS.getDefaultState());
        var ordinary = boundary.south(4);
        post(world, ordinary, Direction.NORTH);
        world.setBlockState(ordinary.east(3), Blocks.STONE.getDefaultState());

        test.runAtTick(4, () -> {
            for (var pos : positions) {
                var direction = world.getBlockState(pos).get(DoorBlock.FACING).rotateYClockwise();
                for (int i = 1; i < 6; i++) test.assertTrue(barrier(world, pos.offset(direction, i)), "Wall span has a gap");
                if (direction != DoorNetwork.positive(world.getBlockState(pos).get(DoorBlock.FACING))) {
                    var anchor = world.getBlockEntity(pos.offset(direction, 5));
                    test.assertTrue(anchor instanceof SpanEntity && ((SpanEntity) anchor).start(0) == -.5F,
                            "Wall-first span has no renderer at the wall face");
                }
                test.assertTrue(world.getBlockState(pos.offset(direction, 6)).isOf(Blocks.STONE), "Wall was overwritten");
                test.assertTrue(world.getBlockState(pos.offset(direction, 6).up()).isOf(Blocks.STONE), "Upper wall was overwritten");
            }
            test.assertTrue(world.getBlockState(boundary.east()).isOf(RopeDoors.ANCHOR), "Cross-chunk anchor is missing");
            var fragment = (SpanEntity) world.getBlockEntity(boundary.east());
            test.assertTrue(fragment.end(0) == 1.5F && fragment.terminals(0) == 0, "Rope does not stop at the glass face");
            test.assertTrue(world.isAir(ordinary.east()), "Ordinary pillar gained wall attachment");
            var nbt = DoorNetwork.get(world).writeNbt(new NbtCompound());
            var restored = DoorNetwork.read(nbt).writeNbt(new NbtCompound());
            test.assertTrue(restored.getList("Spans", 10).containsAll(nbt.getList("Spans", 10)), "Wall endpoint did not persist");
            for (var pos : positions) {
                var facing = world.getBlockState(pos).get(DoorBlock.FACING);
                var along = facing.rotateYClockwise();
                DoorNetwork.get(world).offer(java.util.List.of(new TrainDoors.Car(
                        pos.getX() + .5 + along.getOffsetX() * 3 + facing.getOffsetX() * 3,
                        pos.getY(), pos.getZ() + .5 + along.getOffsetZ() * 3 + facing.getOffsetZ() * 3,
                        along.getOffsetX(), along.getOffsetZ(), 10, 1)), 1);
            }
        });
        test.runAtTick(5, () -> {
            for (var pos : positions) {
                var facing = world.getBlockState(pos).get(DoorBlock.FACING);
                var direction = facing.rotateYClockwise();
                test.assertFalse(barrier(world, pos.offset(direction, 3)), "Wall span did not open for the train");
                world.removeBlock(pos.offset(direction, 6), false);
            }
        });
        test.runAtTick(7, () -> {
            for (var pos : positions) {
                var direction = world.getBlockState(pos).get(DoorBlock.FACING).rotateYClockwise();
                test.assertTrue(world.isAir(pos.offset(direction, 3)), "Wall removal left rope helpers");
                test.assertTrue(world.getBlockState(pos.offset(direction, 6).up()).isOf(Blocks.STONE), "Wall removal damaged adjacent building");
                world.setBlockState(pos.offset(direction, 6), Blocks.STONE.getDefaultState());
            }
            // A collision-shape change must move the rope endpoint to the new surface.
            world.setBlockState(boundary.east(3), Blocks.OAK_FENCE.getDefaultState());
        });
        test.runAtTick(9, () -> {
            for (var pos : positions) {
                var direction = world.getBlockState(pos).get(DoorBlock.FACING).rotateYClockwise();
                test.assertTrue(barrier(world, pos.offset(direction, 3)), "Rebuilt wall failed to reconnect");
                world.removeBlock(pos.up(), false);
            }
            var fragment = (SpanEntity) world.getBlockEntity(boundary.east());
            test.assertTrue(fragment.end(0) > 1.5F && fragment.end(0) < 2, "Rope endpoint ignored fence collision shape");
        });
        test.runAtTick(11, () -> {
            int i = 0;
            for (Direction facing : Direction.Type.HORIZONTAL) {
                var pos = positions.get(i++);
                var direction = facing.rotateYClockwise();
                test.assertTrue(world.isAir(pos), "Broken column left its base");
                test.assertTrue(world.isAir(pos.offset(direction, 3)), "Broken column left rope helpers");
                test.assertTrue(world.getBlockState(pos.offset(direction, 6)).isOf(Blocks.STONE), "Column removal deleted its wall");
            }
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 50)
    public void wallConnectionLimits(TestContext test) {
        var world = test.getWorld();
        var base = test.getAbsolutePos(new BlockPos(2, 95, 2));
        int[] lengths = {1, DoorDimensions.MAX_SPAN, DoorDimensions.MAX_SPAN + 1};
        for (int i = 0; i < lengths.length; i++) {
            var pos = base.up(i * 4);
            world.setBlockState(pos.east(lengths[i]), Blocks.STONE.getDefaultState());
            world.setBlockState(pos, RopeDoors.WALL_POST.getDefaultState().with(DoorBlock.FACING, Direction.NORTH));
        }
        test.runAtTick(4, () -> {
            var near = (SpanEntity) world.getBlockEntity(base);
            test.assertTrue(near.end(0) == .5F && near.start(0) > 0, "Adjacent wall connection is missing");
            test.assertTrue(barrier(world, base.up(4).east(DoorDimensions.MAX_SPAN - 1)), "Maximum wall span did not connect");
            test.assertTrue(world.isAir(base.up(8).east()), "Wall span exceeded the maximum distance");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 120)
    public void spanLifecycle(TestContext test) {
        ServerWorld world = test.getWorld();
        BlockPos start = test.getAbsolutePos(new BlockPos(0, 30, 0));
        int[] positions = {0, 1, 4, 10, 20, 36};
        for (int x : positions) post(world, start.east(x), Direction.NORTH);
        var network = DoorNetwork.get(world);
        for (int i = 1; i < positions.length; i++) {
            network.link(world, start.east(positions[i - 1]), start.east(positions[i]), false);
        }
        BlockPos protectedBlock = start.east(5).up(4);
        world.setBlockState(protectedBlock, Blocks.STONE.getDefaultState());
        BlockPos blocked = start.south(4);
        post(world, blocked, Direction.NORTH);
        world.setBlockState(blocked.east(2).up(DoorDimensions.CLEARANCE - 1), Blocks.STONE.getDefaultState());
        post(world, blocked.east(3), Direction.NORTH);
        BlockPos crossChunk = start.south(6);
        crossChunk = new BlockPos((crossChunk.getX() & ~15) + 15, crossChunk.getY(), crossChunk.getZ());
        post(world, crossChunk, Direction.NORTH);
        post(world, crossChunk.east(3), Direction.NORTH);
        network.link(world, crossChunk, crossChunk.east(3), false);
        BlockPos boundary = crossChunk.east();
        BlockPos endpoint = start.south(8);
        post(world, endpoint.west(3), Direction.SOUTH);
        world.setBlockState(endpoint, RopeDoors.END.getDefaultState().with(DoorBlock.FACING, Direction.SOUTH));
        post(world, endpoint.east(3), Direction.SOUTH);
        network.link(world, endpoint, endpoint.east(3), false);

        test.runAtTick(4, () -> {
            for (int x = 0; x <= 36; x++) {
                test.assertTrue(barrier(world, start.east(x)), "Closed gap at " + x);
            }
            test.assertTrue(world.getBlockState(boundary).isOf(RopeDoors.ANCHOR), "Missing chunk fragment anchor");
            test.assertTrue(world.getBlockEntity(boundary) instanceof SpanEntity, "Missing chunk fragment render data");
            test.assertTrue(world.isAir(blocked.east()), "Obstructed span connected");
            boolean westConnected = barrier(world, endpoint.west());
            boolean eastConnected = barrier(world, endpoint.east());
            test.assertTrue(westConnected != eastConnected, "South-facing terminal should connect exactly one side");
            world.removeBlock(blocked.east(2).up(DoorDimensions.CLEARANCE - 1), false);

            var car = new TrainDoors.Car(start.getX() + 15.5, start.getY(), start.getZ() - 2, 1, 0, 5, 1.4);
            DoorNetwork.get(world).offer(java.util.List.of(car), 1);
        });
        test.runAtTick(5, () -> {
            test.assertFalse(barrier(world, start.east(15)), "Fully open span still collides");
            test.assertTrue(barrier(world, start.east(20)), "Shared pillar lost collision");
            test.assertTrue(barrier(world, start.east(25)), "Uncovered span opened");
            test.assertTrue(world.isAir(blocked.east()), "Unexpected automatic connection");
            network.link(world, blocked, blocked.east(3), false);
            DoorNetwork.get(world).offer(java.util.List.of(new TrainDoors.Car(start.getX() + 15.5, start.getY(),
                    start.getZ() - 2, 1, 0, 5, 1.4)), 0.5F);
        });
        test.runAtTick(6, () -> {
            test.assertTrue(barrier(world, start.east(15)), "Descending span did not restore collision");
            world.breakBlock(start.east(10), false);
        });
        test.runAtTick(8, () -> {
            test.assertTrue(world.isAir(start.east(10)), "Unexpected automatic reconnection");
            network.link(world, start.east(4), start.east(20), false);
            test.assertTrue(world.getBlockState(protectedBlock).isOf(Blocks.STONE), "Foreign block removed");
            world.breakBlock(start.east(36).up(), false);
        });
        test.runAtTick(10, () -> {
            for (int y = 0; y < DoorDimensions.CLEARANCE; y++) {
                test.assertTrue(world.isAir(start.east(31).up(y)), "Orphaned helper");
            }
            test.assertTrue(world.isAir(start.east(36)), "Broken upper column left a base");
            NbtCompound state = DoorNetwork.get(world).writeNbt(new NbtCompound());
            test.assertTrue(state.getList("Spans", 10).size() >= 5, "Span topology was not saved");
            NbtCompound restored = DoorNetwork.read(state).writeNbt(new NbtCompound());
            test.assertTrue(restored.getList("Spans", 10).containsAll(state.getList("Spans", 10)),
                    "Restored topology differs from saved spans");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 120)
    public void longPlatforms(TestContext test) {
        ServerWorld world = test.getWorld();
        BlockPos first = test.getAbsolutePos(new BlockPos(0, 110, 0));
        BlockPos second = first.east(6);
        for (int z = 0; z <= 160; z += 10) {
            post(world, second.south(z), Direction.EAST);
            if (z <= 120) post(world, first.south(z), Direction.WEST);
            if (z > 0) {
                DoorNetwork.get(world).link(world, second.south(z - 10), second.south(z), false);
                if (z <= 120) DoorNetwork.get(world).link(world, first.south(z - 10), first.south(z), false);
            }
        }
        test.runAtTick(4, () -> {
            for (int z = 0; z <= 160; z++) {
                test.assertTrue(barrier(world, second.south(z)), "160 m gap at " + z);
                if (z <= 120) test.assertTrue(barrier(world, first.south(z)), "120 m gap at " + z);
            }
            var car = new TrainDoors.Car(second.getX() + 2.9, second.getY(), second.getZ() + 56,
                    0, 1, 10, 1.5);
            DoorNetwork.get(world).offer(java.util.List.of(car), 1);
        });
        test.runAtTick(5, () -> {
            test.assertTrue(barrier(world, first.south(55)), "Parallel platform unexpectedly opened");
            test.assertFalse(barrier(world, second.south(55)), "Expected covered span to open");
            test.assertTrue(barrier(world, second.south(115)), "Distant segment unexpectedly opened");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void mtrAnimationReverses(TestContext test) throws ClassNotFoundException {
        Class.forName("org.mtr.core.data.Vehicle");
        var state = new DoorInput();
        var animation = new org.mtr.mod.data.PersistentVehicleData(state.immutableVehicleCars,
                org.mtr.core.data.TransportMode.TRAIN);
        state.command(true);
        animation.tick(0, 105, state);
        double rising = animation.getDoorValue();
        state.command(false);
        animation.tick(0, 30, state);
        double falling = animation.getDoorValue();
        state.command(true);
        animation.tick(0, 15, state);
        test.assertTrue(falling > 0 && falling < rising && animation.getDoorValue() > falling
                && animation.getDoorValue() < rising, "MTR animation did not reverse from its current progress");
        test.complete();
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void threeBlockPlatformOffset(TestContext test) {
        var world = test.getWorld();
        BlockPos base = test.getAbsolutePos(new BlockPos(0, 50, 0));
        post(world, base, Direction.WEST);
        post(world, base.south(13), Direction.WEST);
        DoorNetwork.get(world).link(world, base, base.south(13), false);
        var id = world.getRegistryKey().getValue();
        String dimension = id.getNamespace() + "/" + id.getPath();
        Vehicle local = new StoppedTrain(base.west(3));
        Vehicle adjacent = new StoppedTrain(base.west(7));
        test.runAtTick(3, () -> {
            test.assertTrue(barrier(world, base.south(6)), "Missing closed rope");
            TrainDoors.publish(dimension, adjacent, 1);
        });
        test.runAtTick(4, () -> {
            test.assertTrue(barrier(world, base.south(6)), "Adjacent track opened rope");
            TrainDoors.publish(dimension, adjacent, 0);
            TrainDoors.publish(dimension, local, 1);
        });
        test.runAtTick(5, () -> {
            test.assertFalse(barrier(world, base.south(6)), "Three-block track offset missed");
            SpanEntity anchor = (SpanEntity) world.getBlockEntity(base);
            test.assertTrue(anchor.toInitialChunkDataNbt().getFloat("Progress0") == 1, "Missing lift packet");
            TrainDoors.publish(dimension, local, 0);
        });
        test.runAtTick(6, () -> {
            test.assertTrue(barrier(world, base.south(6)), "Rope remained open after departure");
            test.complete();
        });
    }

    private static final class StoppedTrain extends Vehicle {
        private final BlockPos track;

        StoppedTrain(BlockPos track) {
            super(JsonReader.parse("{\"id\":" + track.asLong() + "}"));
            this.track = track;
        }

        @Override
        public ObjectArrayList<ObjectObjectImmutablePair<VehicleCar,
                ObjectArrayList<ObjectObjectImmutablePair<Vector, Vector>>>> getVehicleCarsAndPositions() {
            var bogies = new ObjectArrayList<ObjectObjectImmutablePair<Vector, Vector>>();
            for (double offset : new double[]{-6.5, 6.5}) {
                Vector point = new Vector(track.getX() + 0.5, track.getY() - 1, track.getZ() + 7 + offset);
                bogies.add(new ObjectObjectImmutablePair<>(point, point.add(0, 0, 0.01)));
            }
            var car = new VehicleCar("test", 20, 2, -6.5, 6.5, 0, 0);
            return ObjectArrayList.of(new ObjectObjectImmutablePair<>(car, bogies));
        }
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void fixedPanel(TestContext test) {
        ServerWorld world = test.getWorld();
        BlockPos base = test.getAbsolutePos(new BlockPos(0, 75, 0));
        for (int i = 1; i <= 2; i++) {
            world.setBlockState(base.east(i), RopeDoors.PANEL.getDefaultState().with(DoorBlock.FACING, Direction.NORTH));
        }
        post(world, base, Direction.NORTH);
        post(world, base.east(3), Direction.NORTH);
        DoorNetwork.get(world).link(world, base, base.east(3), false);
        test.runAtTick(3, () -> DoorNetwork.get(world).offer(java.util.List.of(new TrainDoors.Car(
                base.getX() + 1.5, base.getY(), base.getZ() - 2.5, 1, 0, 10, 1)), 1));
        test.runAtTick(4, () -> {
            for (int i = 1; i <= 2; i++) {
                BlockPos panel = base.east(i);
                test.assertTrue(world.getBlockState(panel).isOf(RopeDoors.PANEL) && barrier(world, panel),
                        "Fixed panel opened or replaced");
                test.assertTrue(world.getBlockEntity(panel) == null, "Unexpected controller");
            }
            world.removeBlock(base, false);
        });
        test.runAtTick(6, () -> {
            test.assertTrue(world.getBlockState(base.east()).isOf(RopeDoors.PANEL), "Panel removed with post");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void connectedPanels(TestContext test) {
        var world = test.getWorld();
        BlockPos center = test.getAbsolutePos(new BlockPos(3, 90, 3));
        for (Direction facing : Direction.Type.HORIZONTAL) {
            var right = facing.rotateYClockwise();
            var panel = RopeDoors.PANEL.getDefaultState().with(DoorBlock.FACING, facing);
            var reversed = panel.with(DoorBlock.FACING, facing.getOpposite());
            world.setBlockState(center, panel);
            world.setBlockState(center.offset(right), reversed);
            world.setBlockState(center.offset(right.getOpposite()), panel);
            var middle = world.getBlockState(center);
            test.assertFalse(middle.get(FixedPanelBlock.LEFT_END) || middle.get(FixedPanelBlock.RIGHT_END),
                    "Interior join has an end strip");
            world.removeBlock(center.offset(right), false);
            middle = world.getBlockState(center);
            test.assertTrue(middle.get(FixedPanelBlock.RIGHT_END) && !middle.get(FixedPanelBlock.LEFT_END),
                    "Removing neighbor did not expose the correct end");
            world.removeBlock(center.offset(right.getOpposite()), false);
            world.removeBlock(center, false);
        }
        test.complete();
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 90)
    public void colorItems(TestContext test) {
        var world = test.getWorld();
        var player = test.createMockCreativePlayer();
        var origin = test.getAbsolutePos(new BlockPos(1, 135, 1));
        test.assertTrue(Accent.ITEMS.size() == 130, "Expected 128 color items and two sticker-free items");
        test.assertTrue(RopeDoors.TSURUHASHI.getDefaultState().get(Accent.STICKERS), "Existing gates should retain stickers");
        test.assertTrue(RopeDoors.TSURUHASHI_WALL.getDefaultState().get(Accent.STICKERS), "Existing walls should retain stickers");
        int index = 0;
        for (Accent item : Accent.ITEMS) {
            BlockPos pos;
            if (item.getBlock() instanceof GlassGate) {
                pos = origin.add(0, 45 + 2 * (index - 48), 0);
            } else if (item.getBlock() == RopeDoors.TSURUHASHI_WALL) {
                pos = origin.add(2, index - 96, 2);
            } else {
                pos = origin.add(index % 6, 5 * (index / 6), 0);
            }
            index++;
            if (item.getBlock() instanceof GlassGate) player.setYaw((index % 4) * 90);
            var hit = new BlockHitResult(Vec3d.ofCenter(pos), Direction.UP, pos, false);
            var stack = new ItemStack(item);
            var context = new ItemPlacementContext(player, Hand.MAIN_HAND, stack, hit);
            test.assertTrue(item.place(context).isAccepted(), "Could not place " + item);
            var state = world.getBlockState(pos);
            test.assertTrue(state.get(Accent.COLOR) == item.color, "Placed wrong color");
            if (state.contains(Accent.STICKERS)) {
                test.assertTrue(state.get(Accent.STICKERS) == item.stickers, "Placed wrong cabinet finish");
            }
            test.assertTrue(state.getBlock().getPickStack(world, pos, state).isOf(item), "Wrong pick item");
            if (item.getBlock() instanceof GlassGate gate) {
                Direction right = state.get(DoorBlock.FACING).rotateYClockwise();
                BlockPos first = pos.offset(right, 2);
                BlockPos last = pos.offset(right, gate.width + 1);
                var control = (GlassLeaf.Entity) world.getBlockEntity(first);
                var probe = (GlassLeaf.Entity) world.getBlockEntity(last);
                test.assertTrue(control != null && probe != null, "Missing MTR glass gate entities");
                if (gate.tsuruhashi) {
                    for (int offset : new int[]{0, 1, gate.width + 2, gate.width + 3}) {
                        var cabinet = world.getBlockState(pos.offset(right, offset));
                        test.assertTrue(cabinet.get(Accent.STICKERS) == item.stickers, "Cabinet finish differs within gate");
                    }
                    var leaf = world.getBlockState(last);
                    test.assertTrue(leaf.getBlock().getPickStack(world, last, leaf).isOf(item), "Door leaf picked wrong gate finish");
                    control.setPlatformProgress(.6F);
                    test.assertTrue(probe.getDoorValue() == .6F, "Wide gate leaves failed to share progress");
                    control.setPlatformProgress(0);
                } else {
                    probe.setDoorValue(.6);
                    test.assertTrue(control.getDoorValue() == .6, "Far leaf failed to drive paired APG");
                    control.setDoorValue(0);
                }
                test.assertTrue(probe.getDoorValue() == 0, "Failed to close paired APG");
            } else if (!state.isOf(RopeDoors.PANEL) && !state.isOf(RopeDoors.TSURUHASHI_WALL)) {
                test.assertTrue(world.getBlockState(pos.up()).get(Accent.COLOR) == item.color, "Wrong head color");
            }
            var drops = Block.getDroppedStacks(state, world, pos, world.getBlockEntity(pos));
            test.assertTrue(drops.size() == 1 && drops.get(0).isOf(item), "Wrong drop for " + item);
            if (item.getBlock() instanceof GlassGate gate) {
                Direction right = state.get(DoorBlock.FACING).rotateYClockwise();
                world.removeBlock(pos.offset(right, 3), false);
                for (int i = 0; i < gate.width + 4; i++) {
                    test.assertTrue(world.isAir(pos.offset(right, i)), "Orphan glass gate part " + i);
                }
            }
            test.assertTrue(item.getTranslationKey().startsWith("item.mtr_rope_platform_doors."), "Wrong name");
        }
        test.complete();
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void glassGateClearance(TestContext test) {
        var world = test.getWorld();
        var player = test.createMockCreativePlayer();
        var pos = test.getAbsolutePos(new BlockPos(2, 40, 2));
        var right = player.getHorizontalFacing().rotateYClockwise();
        var obstacle = pos.offset(right, 6).up();
        world.setBlockState(obstacle, Blocks.STONE.getDefaultState());
        var hit = new BlockHitResult(Vec3d.ofCenter(pos), Direction.UP, pos, false);
        for (Accent item : Accent.ITEMS) {
            if (!(item.getBlock() instanceof GlassGate)) continue;
            var context = new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(item), hit);
            test.assertFalse(item.place(context).isAccepted(), "Obstructed gate was placed");
            test.assertTrue(world.isAir(pos) && world.getBlockState(obstacle).isOf(Blocks.STONE),
                    "Partial placement or damaged obstacle");
        }
        test.complete();
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void tsuruhashiGate(TestContext test) {
        var world = test.getWorld();
        var player = test.createMockCreativePlayer();
        player.setYaw(90);
        var base = test.getAbsolutePos(new BlockPos(2, 35, 2));
        var item = Accent.pick(RopeDoors.TSURUHASHI, RopeDoors.TSURUHASHI.getDefaultState());
        var hit = new BlockHitResult(Vec3d.ofCenter(base), Direction.UP, base, false);
        test.assertTrue(((Accent)item.getItem()).place(new ItemPlacementContext(player, Hand.MAIN_HAND, item, hit)).isAccepted(),
                "Failed to place Tsuruhashi gate");
        test.assertTrue(world.getBlockState(base).get(DoorBlock.FACING) == Direction.WEST, "Gate test faces wrong way");
        var first = base.north(2);
        var middle = base.north(3);
        var last = base.north(4);
        test.assertTrue(barrier(world, first) && barrier(world, middle) && barrier(world, last), "Closed gate must block");
        var controller = (GlassLeaf.Entity) world.getBlockEntity(first);
        controller.setPlatformProgress(.5F);
        test.assertTrue(barrier(world, first) && !barrier(world, middle) && barrier(world, last), "Partial gap is incorrect");
        test.assertTrue(controller.toInitialChunkDataNbt().getFloat("PlatformProgress") == .5F,
                "Wide gate did not serialize visible progress");
        controller.setPlatformProgress(0);

        var id = world.getRegistryKey().getValue();
        String dimension = id.getNamespace() + "/" + id.getPath();
        var adjacent = new StoppedTrain(base.west(7).north(10));
        var local = new StoppedTrain(base.west(3).north(10));
        test.runAtTick(2, () -> TrainDoors.publish(dimension, adjacent, 1));
        test.runAtTick(3, () -> {
            test.assertTrue(barrier(world, middle), "Train on adjacent track opened the gate");
            TrainDoors.publish(dimension, adjacent, 0);
            TrainDoors.publish(dimension, local, 1);
        });
        test.runAtTick(4, () -> {
            test.assertTrue(!barrier(world, first) && !barrier(world, middle) && !barrier(world, last),
                    "Setback gate did not clear the full three-block opening");
            test.assertTrue(barrier(world, base), "Fixed cabinet lost collision");
            TrainDoors.publish(dimension, local, 0);
        });
        test.runAtTick(5, () -> {
            test.assertTrue(barrier(world, middle), "Departure did not close the gate");
            world.removeBlock(middle, false);
            for (int i = 0; i < 7; i++) test.assertTrue(world.isAir(base.north(i)), "Orphan Tsuruhashi part");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void tsuruhashiModules(TestContext test) {
        var world = test.getWorld();
        var player = test.createMockCreativePlayer();
        player.setYaw(90);
        var first = test.getAbsolutePos(new BlockPos(2, 35, 2));
        var middle = first.north();
        var last = middle.north();
        var leftWall = first.south();
        var rightWall = last.north();
        var door = RopeDoors.TSURUHASHI_DOORS.get(Layout.DOUBLE);
        var wall = (Accent) Accent.pick(RopeDoors.TSURUHASHI_WALL, RopeDoors.TSURUHASHI_WALL.getDefaultState()).getItem();
        var doorHit = new BlockHitResult(Vec3d.ofCenter(first), Direction.UP, first, false);
        var doorContext = new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(door), doorHit);
        var leftHit = new BlockHitResult(Vec3d.ofCenter(leftWall), Direction.UP, leftWall, false);
        var rightHit = new BlockHitResult(Vec3d.ofCenter(rightWall), Direction.UP, rightWall, false);
        test.assertTrue(wall.place(new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(wall), leftHit))
                .isAccepted(), "Could not place the wall first");
        world.setBlockState(last, Blocks.STONE.getDefaultState());
        test.assertFalse(door.place(doorContext).isAccepted(), "An obstructed door was placed");
        test.assertTrue(world.isAir(first) && world.isAir(middle), "Obstructed door left fragments");
        world.removeBlock(last, false);
        test.assertTrue(door.place(doorContext).isAccepted(), "Door requires both walls");
        test.assertTrue(wall.place(new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(wall), rightHit))
                .isAccepted(), "Could not add a wall beside an existing door");
        test.assertTrue(barrier(world, first) && barrier(world, middle) && barrier(world, last), "Door failed to close");
        var root = world.getBlockState(first);
        test.assertTrue(world.getBlockState(last).getBlock().getPickStack(world, last, world.getBlockState(last)).isOf(door),
                "Last leaf picked the wrong item");
        var drops = Block.getDroppedStacks(root, world, first, world.getBlockEntity(first));
        test.assertTrue(drops.size() == 1 && drops.get(0).isOf(door), "Door origin must drop the door item once");
        test.assertTrue(Block.getDroppedStacks(world.getBlockState(last), world, last, world.getBlockEntity(last)).isEmpty(),
                "Auxiliary leaf dropped a second door");

        var id = world.getRegistryKey().getValue();
        String dimension = id.getNamespace() + "/" + id.getPath();
        var train = new StoppedTrain(first.west(3).north(8));
        test.runAtTick(2, () -> TrainDoors.publish(dimension, train, 1));
        test.runAtTick(3, () -> {
            test.assertTrue(!barrier(world, first) && !barrier(world, middle) && !barrier(world, last),
                    "Train did not open the full modular door");
            test.assertTrue(barrier(world, leftWall) && barrier(world, rightWall), "Wall lost its collision");
            TrainDoors.publish(dimension, train, 0);
        });
        test.runAtTick(4, () -> {
            world.removeBlock(leftWall, false);
            test.assertTrue(barrier(world, first) && barrier(world, middle), "Wall removal damaged the door");
            world.removeBlock(middle, false);
            test.assertTrue(world.isAir(first) && world.isAir(last), "Door left orphaned leaves");
            test.assertTrue(world.getBlockState(rightWall).isOf(RopeDoors.TSURUHASHI_WALL), "Door removal damaged a wall");
            test.complete();
        });
    }

    @GameTest(templateName = EMPTY_STRUCTURE, tickLimit = 60)
    public void tsuruhashiSingleSideDoors(TestContext test) {
        var world = test.getWorld();
        var player = test.createMockCreativePlayer();
        player.setYaw(90);
        var base = test.getAbsolutePos(new BlockPos(2, 47, 2));
        var doors = new EnumMap<Layout, BlockPos>(Layout.class);
        var wall = (Accent) Accent.pick(RopeDoors.TSURUHASHI_WALL, RopeDoors.TSURUHASHI_WALL.getDefaultState()).getItem();
        for (var layout : Layout.values()) {
            if (layout == Layout.DOUBLE) continue;
            var first = base.north(doors.size() * 4);
            doors.put(layout, first);
            var item = RopeDoors.TSURUHASHI_DOORS.get(layout);
            var doorHit = new BlockHitResult(Vec3d.ofCenter(first), Direction.UP, first, false);
            test.assertTrue(item.place(new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(item), doorHit))
                    .isAccepted(), "Could not place " + layout);
            var wallPos = layout.retractsLeft ? first.south() : first.north(layout.width);
            var wallHit = new BlockHitResult(Vec3d.ofCenter(wallPos), Direction.UP, wallPos, false);
            test.assertTrue(wall.place(new ItemPlacementContext(player, Hand.MAIN_HAND, new ItemStack(wall), wallHit))
                    .isAccepted(), "Could not place the receiving cabinet");
            for (int i = 0; i < layout.width; i++) {
                var cell = first.north(i);
                var state = world.getBlockState(cell);
                test.assertTrue(state.isOf(RopeDoors.LEAF) && state.get(GlassLeaf.LAYOUT.data) == layout && barrier(world, cell),
                        "A closed leaf was missing or had the wrong layout");
                test.assertTrue(state.getBlock().getPickStack(world, cell, state).isOf(item), "Incorrect middle-click item");
                var drops = Block.getDroppedStacks(state, world, cell, world.getBlockEntity(cell));
                test.assertTrue(i == 0 ? drops.size() == 1 && drops.get(0).isOf(item) : drops.isEmpty(), "Incorrect drop");
            }
        }

        var id = world.getRegistryKey().getValue();
        String dimension = id.getNamespace() + "/" + id.getPath();
        var local = new StoppedTrain(base.west(3).north(13));
        var adjacent = new StoppedTrain(base.west(7).north(13));
        test.runAtTick(2, () -> TrainDoors.publish(dimension, adjacent, 1));
        test.runAtTick(3, () -> {
            doors.forEach((layout, first) -> {
                var controller = (GlassLeaf.Entity) world.getBlockEntity(first);
                test.assertTrue(controller.getDoorValue() == 0, "An adjacent track opened " + layout);
            });
            TrainDoors.publish(dimension, adjacent, 0);
            TrainDoors.publish(dimension, local, .5);
        });
        test.runAtTick(4, () -> {
            doors.forEach((layout, first) -> {
                if (layout.width == 1) {
                    var shape = world.getBlockState(first).getCollisionShape(world, first, ShapeContext.absent());
                    var box = shape.getBoundingBox();
                    double closedEdge = layout.retractsLeft ? box.minZ : box.maxZ;
                    test.assertTrue(closedEdge == .5, "Wrong half-open collision for " + layout + ": " + box);
                } else {
                    test.assertTrue(barrier(world, first) == layout.retractsLeft
                            && barrier(world, first.north()) == layout.retractsRight,
                            "Two-block gate did not open toward its assigned side");
                }
            });
            TrainDoors.publish(dimension, local, 1);
        });
        test.runAtTick(5, () -> {
            doors.forEach((layout, first) -> {
                for (int i = 0; i < layout.width; i++) {
                    test.assertTrue(!barrier(world, first.north(i)), "Fully open gate retained collision");
                }
            });
            TrainDoors.publish(dimension, local, 0);
        });
        test.runAtTick(6, () -> {
            doors.forEach((layout, first) -> {
                test.assertTrue(barrier(world, first), "Gate failed to close after the train departed");
                world.removeBlock(first.north(layout.width - 1), false);
                test.assertTrue(world.isAir(first), "Removing an outer cell left the controller behind");
                var wallPos = layout.retractsLeft ? first.south() : first.north(layout.width);
                test.assertTrue(world.getBlockState(wallPos).isOf(RopeDoors.TSURUHASHI_WALL), "Door removal damaged a wall");
            });
            test.complete();
        });
    }

    private static final class DoorInput extends org.mtr.core.data.VehicleExtraData {
        DoorInput() {
            super(org.mtr.core.serializer.JsonReader.parse("{}"));
        }

        void command(boolean open) {
            if (open) openDoors();
            else closeDoors();
        }
    }

    private static void post(ServerWorld world, BlockPos pos, Direction facing) {
        world.setBlockState(pos, RopeDoors.POST.getDefaultState().with(DoorBlock.FACING, facing));
    }

    private static boolean barrier(ServerWorld world, BlockPos pos) {
        return !world.getBlockState(pos).getCollisionShape(world, pos, ShapeContext.absent()).isEmpty();
    }
}
