package dev.ropeplatform;

import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import org.mtr.libraries.it.unimi.dsi.fastutil.longs.LongAVLTreeSet;

final class BoardSettings {
    static final Identifier OPEN = RopeDoors.id("board_open");
    static final Identifier SAVE = RopeDoors.id("board_save");

    static boolean allowed(ServerPlayerEntity player, BlockPos pos) {
        return player.getBlockPos().isWithinDistance(pos, 8) && player.canModifyAt(player.getWorld(), pos)
                && player.getWorld().isChunkLoaded(pos);
    }

    static void register() {
        ServerPlayNetworking.registerGlobalReceiver(SAVE, (server, player, handler, buf, sender) -> {
            BlockPos pos = buf.readBlockPos();
            int count = buf.readVarInt();
            if (count < 0 || count > 1024 || count > buf.readableBytes() / Long.BYTES) return;
            var ids = new LongAVLTreeSet();
            for (int i = 0; i < count; i++) {
                long id = buf.readLong();
                if (id != 0) ids.add(id);
            }
            long displayPlatform = buf.readLong();
            String message = buf.readString(120);
            boolean alternating = buf.readBoolean();
            int filter = buf.readUnsignedByte();
            int kinds = buf.readUnsignedByte();
            if (filter > 2) return;
            boolean[] hidden = {buf.readBoolean(), buf.readBoolean(), buf.readBoolean()};
            server.execute(() -> {
                if (!allowed(player, pos) || !(player.getWorld().getBlockEntity(pos) instanceof DepartureBoard.Entity board)) return;
                board.displayPlatform = ids.contains(displayPlatform) ? displayPlatform : 0;
                board.alternating = alternating;
                board.filter = filter;
                board.kinds = kinds;
                board.setData(new String[]{message, "", ""}, hidden, ids, 0);
                player.getServerWorld().getChunkManager().markForUpdate(pos);
            });
        });
    }
}
