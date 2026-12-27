package dev.ropeplatform;

import net.minecraft.item.Item;
import net.minecraft.item.ItemUsageContext;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.math.BlockPos;

final class RopeConnector extends Item {
    private static final String KEY = "item.mtr_rope_platform_doors.rope_connector.";

    RopeConnector() {
        super(new Settings().maxCount(1));
    }

    @Override
    public ActionResult useOnBlock(ItemUsageContext context) {
        var player = context.getPlayer();
        var pos = context.getBlockPos();
        var state = context.getWorld().getBlockState(pos);
        if (player == null || !(state.getBlock() instanceof DoorBlock block) || !block.isPost()) {
            return ActionResult.PASS;
        }
        if (!(context.getWorld() instanceof ServerWorld world)) return ActionResult.SUCCESS;
        var stack = context.getStack();
        var data = stack.getOrCreateNbt();
        String dimension = world.getRegistryKey().getValue().toString();
        if (!data.contains("Post") || !dimension.equals(data.getString("Dimension"))) {
            data.putLong("Post", pos.asLong());
            data.putString("Dimension", dimension);
            player.sendMessage(Text.translatable(KEY + "selected", pos.toShortString()), true);
            return ActionResult.CONSUME;
        }
        var first = BlockPos.fromLong(data.getLong("Post"));
        data.remove("Post");
        data.remove("Dimension");
        boolean disconnect = player.isSneaking();
        String message = "cancelled";
        if (!first.equals(pos)) {
            boolean success = player.canModifyAt(world, first) && player.canModifyAt(world, pos)
                    && DoorNetwork.get(world).link(world, first, pos, disconnect);
            message = success ? (disconnect ? "removed" : "linked") : "failed";
        }
        player.sendMessage(Text.translatable(KEY + message), true);
        return ActionResult.CONSUME;
    }
}
