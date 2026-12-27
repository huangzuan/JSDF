package dev.ropeplatform;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtList;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.PersistentState;

import java.util.*;

public final class DoorNetwork extends PersistentState {
    private static final int LEGACY_MAX_SPAN = 64;
    private static final Type<DoorNetwork> TYPE = new Type<>(DoorNetwork::new, DoorNetwork::read, null);
    private final Set<BlockPos> posts = new HashSet<>();
    private final Map<Long, Set<BlockPos>> postsByChunk = new HashMap<>();
    private final Map<BlockPos, BlockPos> columns = new HashMap<>();
    private final Map<BlockPos, Span> cells = new HashMap<>();
    private final Map<BlockPos, Set<Span>> ends = new HashMap<>();
    private final Map<Long, Set<Span>> byChunk = new HashMap<>();
    private final Set<Span> spans = new HashSet<>();
    private final Set<BlockPos> pendingPostRemoval = new HashSet<>();
    private final Set<Span> pendingSpanRemoval = new HashSet<>();
    private final Set<BlockPos> retryPosts = new HashSet<>();
    private final Map<Long, Set<BlockPos>> pendingCleanup = new HashMap<>();
    private final Set<Long> loaded = new HashSet<>();
    private final Set<Span> active = new HashSet<>();
    private final Map<Span, Float> offered = new HashMap<>();
    private record WideGate(Direction facing, int width) {}
    private final Map<Long, Map<BlockPos, WideGate>> wideGates = new HashMap<>();
    private final Set<BlockPos> openWideGates = new HashSet<>();
    private final Map<BlockPos, Float> offeredWideGates = new HashMap<>();
    private boolean changing;

    static DoorNetwork get(ServerWorld world) {
        return world.getPersistentStateManager().getOrCreate(TYPE, RopeDoors.ID);
    }

    void chunkLoaded(ChunkPos chunk) {
        loaded.add(chunk.toLong());
    }

    void wideGateAdded(BlockPos origin, Direction facing, int width) {
        wideGates.computeIfAbsent(chunkKey(origin), key -> new HashMap<>()).put(origin.toImmutable(), new WideGate(facing, width));
        // Reset any previously serialized progress if no train is currently covering this gate.
        openWideGates.add(origin.toImmutable());
    }

    void wideGateRemoved(BlockPos origin) {
        long key = chunkKey(origin);
        var gates = wideGates.get(key);
        if (gates != null) {
            gates.remove(origin);
            if (gates.isEmpty()) wideGates.remove(key);
        }
        openWideGates.remove(origin);
        offeredWideGates.remove(origin);
    }

    void wideGateChunkUnloaded(ChunkPos chunk) {
        var gates = wideGates.remove(chunk.toLong());
        if (gates != null) {
            openWideGates.removeAll(gates.keySet());
            offeredWideGates.keySet().removeAll(gates.keySet());
        }
    }

    void postAdded(ServerWorld world, BlockPos pos) {
        if (changing) return;
        changing = true;
        try {
            if (!posts.add(pos)) return;
            for (int y = 1; y < DoorDimensions.POST_HEIGHT; y++) {
                if (!world.getBlockState(pos.up(y)).isAir()) {
                    posts.remove(pos);
                    world.removeBlock(pos, false);
                    return;
                }
            }
            indexPost(pos);
            Direction facing = world.getBlockState(pos).get(DoorBlock.FACING);
            for (int y = 1; y < DoorDimensions.POST_HEIGHT; y++) {
                DoorBlock part = y == DoorDimensions.POST_HEIGHT - 1 ? RopeDoors.CROWN : RopeDoors.COLUMN;
                BlockState partState = part.getDefaultState().with(DoorBlock.FACING, facing);
                if (part == RopeDoors.COLUMN) {
                    partState = partState.with(Accent.COLOR, world.getBlockState(pos).get(Accent.COLOR))
                            .with(DoorBlock.WALL_SIDE, DoorBlock.wallSide(world.getBlockState(pos)));
                }
                world.setBlockState(pos.up(y), partState);
            }
            retryPosts.add(pos);
            markDirty();
        } finally {
            changing = false;
        }
    }

    void blockRemoved(ServerWorld world, BlockPos pos, DoorBlock block) {
        if (changing) return;
        if (block.isPost() && posts.contains(pos)) {
            pendingPostRemoval.add(pos);
        } else if ((block == RopeDoors.COLUMN || block == RopeDoors.CROWN) && columns.containsKey(pos)) {
            pendingPostRemoval.add(columns.get(pos));
        } else if (cells.containsKey(pos)) {
            pendingSpanRemoval.add(cells.get(pos));
        }
    }

    public static void obstructionChanged(ServerWorld world, BlockPos pos) {
        DoorNetwork network = get(world);
        if (network.changing || network.posts.isEmpty()) return;
        for (Span span : network.ends.getOrDefault(pos, Set.of())) {
            if (pos.equals(span.wall) && !wallIntact(world, span)) network.pendingSpanRemoval.add(span);
        }
        network.nearbyPosts(pos.getX() >> 4, pos.getZ() >> 4, post -> {
            int y = pos.getY() - post.getY();
            int distance = Math.abs(pos.getX() - post.getX()) + Math.abs(pos.getZ() - post.getZ());
            if (y >= 0 && y < DoorDimensions.CLEARANCE && distance <= RopeDoors.maxSpan
                    && (pos.getX() == post.getX() || pos.getZ() == post.getZ())) {
                network.retryPosts.add(post);
            }
        });
    }

    private void nearbyPosts(int cx, int cz, java.util.function.Consumer<BlockPos> visit) {
        int reach = (RopeDoors.maxSpan + 15) / 16;
        for (int x = cx - reach; x <= cx + reach; x++) {
            for (int z = cz - reach; z <= cz + reach; z++) {
                Set<BlockPos> chunkPosts = postsByChunk.get(ChunkPos.toLong(x, z));
                if (chunkPosts != null) chunkPosts.forEach(visit);
            }
        }
    }

    void tick(ServerWorld world) {
        changing = true;
        try {
            for (BlockPos post : pendingPostRemoval) removePost(world, post);
            pendingPostRemoval.clear();
            for (Span span : pendingSpanRemoval) removeSpan(world, span);
            pendingSpanRemoval.clear();
            for (long chunk : loaded) restoreChunk(world, chunk);
            loaded.clear();
            if (!retryPosts.isEmpty()) {
                List<BlockPos> queued = List.copyOf(retryPosts);
                retryPosts.clear();
                for (BlockPos post : queued) if (isLoaded(world, post)) refreshWall(world, post);
            }
            var dimension = world.getRegistryKey().getValue();
            if (!spans.isEmpty() || !wideGates.isEmpty()) {
                TrainDoors.drive(dimension.getNamespace() + "/" + dimension.getPath(), this);
            }
            for (Span span : active) {
                if (!offered.containsKey(span)) progress(world, span, 0);
            }
            active.clear();
            offered.forEach((span, value) -> progress(world, span, value));
            active.addAll(offered.keySet());
            offered.clear();
            for (BlockPos origin : openWideGates) {
                if (!offeredWideGates.containsKey(origin)) updateWideGate(world, origin, 0);
            }
            openWideGates.clear();
            offeredWideGates.forEach((origin, value) -> updateWideGate(world, origin, value));
            openWideGates.addAll(offeredWideGates.keySet());
            offeredWideGates.clear();
        } finally {
            changing = false;
        }
    }

    void offer(List<TrainDoors.Car> cars, float value) {
        Set<Span> checked = new HashSet<>();
        Set<BlockPos> checkedGates = new HashSet<>();
        for (TrainDoors.Car car : cars) offerNear(car, cars, value, checked, checkedGates);
    }

    private static void updateWideGate(ServerWorld world, BlockPos origin, float progress) {
        if (isLoaded(world, origin) && world.getBlockEntity(origin) instanceof GlassLeaf.Entity gate) {
            gate.setPlatformProgress(progress);
        }
    }

    private void offerNear(TrainDoors.Car car, List<TrainDoors.Car> cars, float value, Set<Span> checked,
                           Set<BlockPos> checkedGates) {
        // A span is indexed under every chunk it crosses. Visit only nearby chunks.
        double radius = car.halfLength() + car.platformReach() + 0.5;
        for (int cx = chunk(car.x() - radius); cx <= chunk(car.x() + radius); cx++) {
            for (int cz = chunk(car.z() - radius); cz <= chunk(car.z() + radius); cz++) {
                long key = ChunkPos.toLong(cx, cz);
                for (Span span : byChunk.getOrDefault(key, Set.of())) {
                    if (checked.add(span) && TrainDoors.coversSpan(cars, span.first, span.facing, span.length)) {
                        offered.merge(span, value, Math::max);
                    }
                }
                for (var gate : wideGates.getOrDefault(key, Map.of()).entrySet()) {
                    BlockPos origin = gate.getKey();
                    Direction facing = gate.getValue().facing();
                    if (!checkedGates.add(origin)) continue;
                    Direction right = facing.rotateYClockwise();
                    int last = gate.getValue().width() - 1;
                    BlockPos first = right == positive(facing) ? origin : origin.offset(right, last);
                    if (TrainDoors.coversSpan(cars, first, facing, last)) offeredWideGates.merge(origin, value, Math::max);
                }
            }
        }
    }

    private static int chunk(double position) {
        return ((int) Math.floor(position)) >> 4;
    }

    private void refreshWall(ServerWorld world, BlockPos pos) {
        BlockState state = world.getBlockState(pos);
        if (!state.isOf(RopeDoors.WALL_POST)) return;
        Direction facing = state.get(DoorBlock.FACING);
        if (!isLoaded(world, pos.offset(facing.rotateYClockwise()))
                || !isLoaded(world, pos.offset(facing.rotateYCounterclockwise()))) return;
        int side = DoorBlock.detectWall(world, pos, facing);
        if (side != DoorBlock.wallSide(state)) {
            for (Span span : List.copyOf(ends.getOrDefault(pos, Set.of()))) removeSpan(world, span);
            state = world.getBlockState(pos);
            world.setBlockState(pos, state.with(DoorBlock.WALL_SIDE, side), Block.NOTIFY_LISTENERS);
        }
        BlockState column = world.getBlockState(pos.up());
        if (column.isOf(RopeDoors.COLUMN)) world.setBlockState(pos.up(),
                column.with(DoorBlock.WALL_SIDE, side), Block.NOTIFY_LISTENERS);
    }

    boolean link(ServerWorld world, BlockPos start, BlockPos target, boolean disconnect) {
        if (!posts.contains(start) || !posts.contains(target) || !isLoaded(world, start)
                || !isLoaded(world, target) || !isPost(world.getBlockState(start))
                || !isPost(world.getBlockState(target))) return false;
        for (Span span : ends.getOrDefault(start, Set.of())) {
            if (!span.first.equals(target) && !span.last.equals(target)) continue;
            if (disconnect) removeSpan(world, span);
            return true;
        }
        if (disconnect) return false;
        BlockState source = world.getBlockState(start);
        BlockState destination = world.getBlockState(target);
        Direction facing = source.get(DoorBlock.FACING);
        if (destination.get(DoorBlock.FACING) != facing) return false;
        int length = start.getManhattanDistance(target);
        if (length < 1 || length > RopeDoors.maxSpan) return false;
        Direction direction = positive(facing);
        if (!start.offset(direction, length).equals(target)) direction = direction.getOpposite();
        if (!start.offset(direction, length).equals(target)
                || !available(start, source, direction) || !available(target, destination, direction.getOpposite())) return false;
        for (int i = 1; i < length; i++) {
            BlockPos pos = start.offset(direction, i);
            if (!isLoaded(world, pos)) return false;
            for (int y = 0; y < DoorDimensions.CLEARANCE; y++) {
                if (!clear(world, pos.up(y))) return false;
            }
        }
        Span span = new Span(direction == positive(facing) ? start : target, facing, length);
        span.firstShift = DoorBlock.offset(world.getBlockState(span.first), span.direction);
        span.lastShift = DoorBlock.offset(world.getBlockState(span.last), span.direction);
        addSpan(world, span);
        return true;
    }

    private boolean available(BlockPos post, BlockState state, Direction direction) {
        Set<Span> connected = ends.getOrDefault(post, Set.of());
        return direction != DoorBlock.wallDirection(state)
                && (!state.isOf(RopeDoors.END) || connected.isEmpty())
                && !occupied(connected, post, direction);
    }

    private static boolean clear(ServerWorld world, BlockPos cell) {
        return !world.isOutOfHeightLimit(cell) && world.getBlockState(cell).isAir();
    }

    private static Float wallOffset(ServerWorld world, BlockPos pos, Direction towardPost) {
        BlockState state = world.getBlockState(pos);
        if (state.getBlock() instanceof DoorBlock) return null;
        Vec3d center = Vec3d.ofCenter(pos).add(0, DoorDimensions.LOWEST_ROPE - .5, 0);
        Vec3d delta = new Vec3d(towardPost.getOffsetX(), 0, towardPost.getOffsetZ()).multiply(1.5);
        var hit = state.getCollisionShape(world, pos).raycast(center.add(delta), center.subtract(delta), pos);
        if (hit == null) return null;
        return (float) (towardPost.getAxis() == Direction.Axis.X
                ? hit.getPos().x - pos.getX() - .5 : hit.getPos().z - pos.getZ() - .5);
    }

    private static boolean wallIntact(ServerWorld world, Span span) {
        Float edge = wallOffset(world, span.wall, span.outward(span.wall));
        return edge != null && Math.abs(edge - span.wallOffset) < .0001F;
    }

    private static boolean occupied(Set<Span> spans, BlockPos post, Direction direction) {
        for (Span span : spans) if (span.outward(post) == direction) return true;
        return false;
    }

    private void addSpan(ServerWorld world, Span span) {
        indexSpan(span);
        for (int i = 1; i < span.length; i++) {
            BlockPos pos = span.at(i);
            world.setBlockState(pos, cellState(span, i));
            world.setBlockState(pos.up(), state(RopeDoors.CELL, span));
            for (int y = DoorDimensions.COLLISION_LAYERS; y < DoorDimensions.CLEARANCE; y++) {
                world.setBlockState(pos.up(y), state(RopeDoors.CLEARANCE, span));
            }
        }
        update(world, span);
        markDirty();
    }

    private void indexPost(BlockPos post) {
        postsByChunk.computeIfAbsent(chunkKey(post), key -> new HashSet<>()).add(post);
        for (int y = 1; y < DoorDimensions.POST_HEIGHT; y++) columns.put(post.up(y), post);
        retryPosts.add(post);
    }

    private void indexSpan(Span span) {
        spans.add(span);
        ends.computeIfAbsent(span.first, key -> new HashSet<>()).add(span);
        ends.computeIfAbsent(span.last, key -> new HashSet<>()).add(span);
        for (int i = 0; i <= span.length; i++) {
            BlockPos pos = span.at(i);
            byChunk.computeIfAbsent(chunkKey(pos), key -> new HashSet<>()).add(span);
            if (i > 0 && i < span.length) {
                for (int y = 0; y < DoorDimensions.CLEARANCE; y++) cells.put(pos.up(y), span);
            }
        }
    }

    private void removePost(ServerWorld world, BlockPos pos) {
        if (!posts.remove(pos)) return;
        Set<BlockPos> chunkPosts = postsByChunk.get(chunkKey(pos));
        chunkPosts.remove(pos);
        if (chunkPosts.isEmpty()) postsByChunk.remove(chunkKey(pos));
        for (Span span : List.copyOf(ends.getOrDefault(pos, Set.of()))) removeSpan(world, span);
        retryPosts.remove(pos);
        if (isLoaded(world, pos) && isPost(world.getBlockState(pos))) world.breakBlock(pos, true);
        for (int y = 1; y < DoorDimensions.POST_HEIGHT; y++) {
            columns.remove(pos.up(y));
            erase(world, pos.up(y));
        }
        markDirty();
    }

    private void removeSpan(ServerWorld world, Span span) {
        if (!spans.remove(span)) return;
        active.remove(span);
        removeIndex(ends, span.first, span);
        removeIndex(ends, span.last, span);
        for (int i = 0; i <= span.length; i++) {
            BlockPos pos = span.at(i);
            removeIndex(byChunk, chunkKey(pos), span);
            if (i != 0 && i != span.length) {
                for (int y = 0; y < DoorDimensions.CLEARANCE; y++) {
                    cells.remove(pos.up(y));
                    erase(world, pos.up(y));
                }
                BlockPos oldTop = pos.up(DoorDimensions.POST_HEIGHT);
                if (!isLoaded(world, oldTop)) {
                    pendingCleanup.computeIfAbsent(chunkKey(oldTop), key -> new HashSet<>()).add(oldTop);
                } else if (world.getBlockState(oldTop).isOf(RopeDoors.CLEARANCE)) {
                    world.removeBlock(oldTop, false);
                }
            }
        }
        resetPost(world, span.first, span);
        resetPost(world, span.last, span);
        markDirty();
    }

    private static <K> void removeIndex(Map<K, Set<Span>> map, K key, Span span) {
        Set<Span> list = map.get(key);
        if (list != null && list.remove(span) && list.isEmpty()) map.remove(key);
    }

    private void resetPost(ServerWorld world, BlockPos pos, Span span) {
        if (posts.contains(pos)) retryPosts.add(pos);
        if (isLoaded(world, pos) && world.getBlockEntity(pos) instanceof SpanEntity entity) {
            entity.setFragment(slot(span, pos), 0, 0, 0, 0);
        }
        postCollision(world, pos);
    }

    private void erase(ServerWorld world, BlockPos pos) {
        if (!isLoaded(world, pos)) {
            pendingCleanup.computeIfAbsent(chunkKey(pos), key -> new HashSet<>()).add(pos);
            return;
        }
        if (world.getBlockState(pos).getBlock() instanceof DoorBlock block && !block.isPost()
                && !cells.containsKey(pos) && !columns.containsKey(pos)) {
            world.removeBlock(pos, false);
        }
    }

    private void restoreChunk(ServerWorld world, long chunk) {
        Set<BlockPos> cleanup = pendingCleanup.remove(chunk);
        if (cleanup != null) {
            cleanup.forEach(pos -> erase(world, pos));
            markDirty();
        }
        for (BlockPos post : List.copyOf(postsByChunk.getOrDefault(chunk, Set.of()))) {
            if (!isPost(world.getBlockState(post)) || !world.getBlockState(post.up()).isOf(RopeDoors.COLUMN)
                    || !world.getBlockState(post.up(DoorDimensions.POST_HEIGHT - 1)).isOf(RopeDoors.CROWN)) {
                removePost(world, post);
            }
        }
        for (Span span : List.copyOf(byChunk.getOrDefault(chunk, Set.of()))) {
            // Earlier builds reserved a fourth invisible layer. Remove only our own old clearance blocks.
            for (int i = 1; i < span.length; i++) {
                BlockPos oldTop = span.at(i).up(DoorDimensions.POST_HEIGHT);
                if (chunkKey(oldTop) == chunk && world.getBlockState(oldTop).isOf(RopeDoors.CLEARANCE)) {
                    world.setBlockState(oldTop, net.minecraft.block.Blocks.AIR.getDefaultState(), Block.NOTIFY_LISTENERS);
                }
            }
            if (intact(world, chunk, span)) update(world, span);
            else removeSpan(world, span);
        }
        // Reset persisted arms even when the last connection was removed while this chunk was unloaded.
        for (BlockPos post : postsByChunk.getOrDefault(chunk, Set.of())) postCollision(world, post);
        if (!posts.isEmpty()) {
            ChunkPos loadedChunk = new ChunkPos(chunk);
            nearbyPosts(loadedChunk.x, loadedChunk.z, retryPosts::add);
        }
    }

    private static boolean intact(ServerWorld world, long chunk, Span span) {
        // Legacy wall spans are no longer supported.
        if (span.wall != null) return false;
        for (int i = 0; i <= span.length; i++) {
            BlockPos pos = span.at(i);
            if (chunkKey(pos) != chunk) continue;
            BlockState base = world.getBlockState(pos);
            if (i == 0 || i == span.length) {
                if (pos.equals(span.wall)) {
                    if (!wallIntact(world, span)) return false;
                    continue;
                }
                if (!isPost(base) || base.get(DoorBlock.FACING) != span.facing) return false;
                continue;
            }
            if (!base.isOf(cellState(span, i).getBlock())) return false;
            for (int y = 1; y < DoorDimensions.CLEARANCE; y++) {
                if (!world.getBlockState(pos.up(y)).isOf(y < DoorDimensions.COLLISION_LAYERS
                        ? RopeDoors.CELL : RopeDoors.CLEARANCE)) return false;
            }
        }
        return true;
    }

    private void progress(ServerWorld world, Span span, float value) {
        if (span.progress == value) return;
        boolean collisionChanged = span.open() != (value >= DoorDimensions.PASSABLE_PROGRESS);
        span.progress = value;
        if (collisionChanged) update(world, span);
        else fragments(world, span);
    }

    private void update(ServerWorld world, Span span) {
        postCollision(world, span.first);
        postCollision(world, span.last);
        for (int i = 1; i < span.length; i++) {
            BlockPos pos = span.at(i);
            if (!isLoaded(world, pos)) continue;
            setOpen(world, pos, span.open());
            setOpen(world, pos.up(), span.open());
        }
        fragments(world, span);
    }

    private static void setOpen(ServerWorld world, BlockPos pos, boolean open) {
        BlockState state = world.getBlockState(pos);
        if (state.isOf(RopeDoors.CELL) || state.isOf(RopeDoors.ANCHOR)) {
            world.setBlockState(pos, state.with(DoorBlock.OPEN, open), Block.NOTIFY_LISTENERS);
        }
    }

    private void postCollision(ServerWorld world, BlockPos pos) {
        if (!isLoaded(world, pos) || !isPost(world.getBlockState(pos))) return;
        Direction facing = world.getBlockState(pos).get(DoorBlock.FACING);
        boolean left = false;
        boolean right = false;
        for (Span span : ends.getOrDefault(pos, Set.of())) {
            if (span.open()) continue;
            if (span.outward(pos) == facing.rotateYClockwise()) right = true;
            else left = true;
        }
        for (int y = 0; y < DoorDimensions.COLLISION_LAYERS; y++) {
            BlockPos level = pos.up(y);
            BlockState state = world.getBlockState(level);
            if (isPost(state) || state.isOf(RopeDoors.COLUMN)) {
                world.setBlockState(level, state.with(DoorBlock.LEFT, left).with(DoorBlock.RIGHT, right),
                        Block.NOTIFY_LISTENERS);
            }
        }
    }

    private static void fragments(ServerWorld world, Span span) {
        int firstCell = span.first.equals(span.wall) ? 1 : 0;
        int lastCell = span.last.equals(span.wall) ? span.length - 1 : span.length;
        int first = firstCell;
        while (first <= lastCell) {
            int last = first;
            long chunk = chunkKey(span.at(first));
            while (last < lastCell && chunkKey(span.at(last + 1)) == chunk) last++;
            BlockPos anchor = span.at(first);
            float start = first == firstCell ? span.startOffset() - first : -0.5F;
            float end = last == lastCell ? span.length + span.endOffset() - first : last - first + .5F;
            if (isLoaded(world, anchor) && world.getBlockEntity(anchor) instanceof SpanEntity entity) {
                int terminalMask = (first == 0 ? 1 : 0) + (last == span.length ? 2 : 0);
                entity.setFragment(slot(span, anchor), start, end, span.progress, terminalMask);
            }
            first = last + 1;
        }
    }

    private static int slot(Span span, BlockPos pos) {
        return pos.equals(span.last) ? 1 : 0;
    }

    private static BlockState state(DoorBlock block, Span span) {
        return block.getDefaultState().with(DoorBlock.FACING, span.facing);
    }

    private static BlockState cellState(Span span, int i) {
        boolean wallStart = i == 1 && span.first.equals(span.wall);
        DoorBlock block = wallStart || chunkKey(span.at(i)) != chunkKey(span.at(i - 1)) ? RopeDoors.ANCHOR : RopeDoors.CELL;
        return state(block, span);
    }

    private static boolean isPost(BlockState state) {
        return state.getBlock() instanceof DoorBlock block && block.isPost();
    }

    static Direction positive(Direction facing) {
        return facing.getAxis() == Direction.Axis.X ? Direction.SOUTH : Direction.EAST;
    }

    private static long chunkKey(BlockPos pos) {
        return ChunkPos.toLong(pos.getX() >> 4, pos.getZ() >> 4);
    }

    private static boolean isLoaded(ServerWorld world, BlockPos pos) {
        return world.getChunkManager().isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4);
    }

    @Override
    public NbtCompound writeNbt(NbtCompound tag) {
        tag.putLongArray("Posts", posts.stream().mapToLong(BlockPos::asLong).toArray());
        tag.putLongArray("Cleanup", pendingCleanup.values().stream().flatMap(Set::stream)
                .mapToLong(BlockPos::asLong).toArray());
        NbtList entries = new NbtList();
        for (Span span : spans) {
            NbtCompound entry = new NbtCompound();
            entry.putLong("Origin", span.first.asLong());
            entry.putString("Facing", span.facing.getName());
            entry.putInt("Length", span.length);
            if (span.wall != null) {
                entry.putLong("Wall", span.wall.asLong());
                entry.putFloat("WallOffset", span.wallOffset);
            }
            entry.putFloat("FirstShift", span.firstShift);
            entry.putFloat("LastShift", span.lastShift);
            entries.add(entry);
        }
        tag.put("Spans", entries);
        return tag;
    }

    static DoorNetwork read(NbtCompound tag) {
        var network = new DoorNetwork();
        for (long saved : tag.getLongArray("Posts")) {
            BlockPos pos = BlockPos.fromLong(saved);
            network.posts.add(pos);
            network.indexPost(pos);
        }
        for (long saved : tag.getLongArray("Cleanup")) {
            BlockPos pos = BlockPos.fromLong(saved);
            network.pendingCleanup.computeIfAbsent(chunkKey(pos), key -> new HashSet<>()).add(pos);
        }
        for (NbtElement saved : tag.getList("Spans", NbtElement.COMPOUND_TYPE)) {
            NbtCompound entry = (NbtCompound) saved;
            Direction facing = Direction.byName(entry.getString("Facing"));
            int length = entry.getInt("Length");
            if (facing != null && facing.getAxis().isHorizontal() && length > 0
                    && length <= LEGACY_MAX_SPAN) {
                BlockPos origin = BlockPos.fromLong(entry.getLong("Origin"));
                BlockPos wall = entry.contains("Wall") ? BlockPos.fromLong(entry.getLong("Wall")) : null;
                float offset = entry.getFloat("WallOffset");
                if (wall != null && (!Float.isFinite(offset) || Math.abs(offset) > .5F
                        || !wall.equals(origin) && !wall.equals(origin.offset(positive(facing), length)))) continue;
                Span span = new Span(origin, facing, length, wall, offset);
                span.firstShift = entry.getFloat("FirstShift");
                span.lastShift = entry.getFloat("LastShift");
                network.indexSpan(span);
                if (wall != null || length > DoorDimensions.MAX_SPAN) network.pendingSpanRemoval.add(span);
            }
        }
        return network;
    }

    private static final class Span {
        final BlockPos first;
        final BlockPos last;
        final Direction facing;
        final Direction direction;
        final int length;
        final BlockPos wall;
        final float wallOffset;
        float progress;
        float firstShift, lastShift;

        Span(BlockPos first, Direction facing, int length) {
            this(first, facing, length, null, 0);
        }

        Span(BlockPos first, Direction facing, int length, BlockPos wall, float wallOffset) {
            this.first = first;
            this.facing = facing;
            this.direction = positive(facing);
            this.length = length;
            this.last = at(length);
            this.wall = wall;
            this.wallOffset = wallOffset;
        }

        float startOffset() { return first.equals(wall) ? wallOffset : (float) DoorDimensions.POST_RADIUS + firstShift; }
        float endOffset() { return last.equals(wall) ? wallOffset : -(float) DoorDimensions.POST_RADIUS + lastShift; }
        BlockPos at(int i) { return first.offset(direction, i); }
        Direction outward(BlockPos post) { return post.equals(first) ? direction : direction.getOpposite(); }
        boolean open() { return progress >= DoorDimensions.PASSABLE_PROGRESS; }
    }
}
