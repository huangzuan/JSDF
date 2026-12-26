package dev.ropeplatform;

import org.mtr.mapping.holder.Box;
import org.mtr.mod.render.PositionAndRotation;
import org.mtr.mapping.holder.Vector3d;
import org.mtr.mod.block.BlockPSDAPGDoorBase;

/** Filters MTR's expanded search area against the actual train doorway. */
public final class GlassDoorProbe {
    public static boolean accepts(BlockPSDAPGDoorBase.BlockEntityBase entity, Box doorway, PositionAndRotation transform) {
        if (!(entity instanceof GlassLeaf.Entity leaf)) return true;
        var state = leaf.getCachedState();
        var facing = state.get(GlassLeaf.FACING.data);
        var right = facing.rotateYClockwise();
        var origin = leaf.getPos().offset(right.getOpposite(), state.get(GlassLeaf.INDEX.data));
        int width = GlassLeaf.width(state);
        double min = Double.POSITIVE_INFINITY, max = Double.NEGATIVE_INFINITY;
        double normalMin = Double.POSITIVE_INFINITY, normalMax = Double.NEGATIVE_INFINITY;
        double yMin = Double.POSITIVE_INFINITY, yMax = Double.NEGATIVE_INFINITY;
        for (double x : new double[]{doorway.getMinXMapped(), doorway.getMaxXMapped()}) {
            for (double z : new double[]{doorway.getMinZMapped(), doorway.getMaxZMapped()}) {
                var p = transform.transformForwards(new Vector3d(x, doorway.getMaxYMapped(), z),
                        Vector3d::rotateX, Vector3d::rotateY, Vector3d::add);
                double dx = p.getXMapped() - origin.getX() - .5;
                double dz = p.getZMapped() - origin.getZ() - .5;
                double along = dx * right.getOffsetX() + dz * right.getOffsetZ();
                double normal = dx * facing.getOffsetX() + dz * facing.getOffsetZ();
                min = Math.min(min, along); max = Math.max(max, along);
                normalMin = Math.min(normalMin, normal); normalMax = Math.max(normalMax, normal);
                yMin = Math.min(yMin, p.getYMapped()); yMax = Math.max(yMax, p.getYMapped());
            }
        }
        return max > -.5 && min < width - .5 && normalMin <= 1.25 && normalMax >= -1.25
                && yMin <= origin.getY() + 3 && yMax >= origin.getY() - 3;
    }

    private GlassDoorProbe() {}
}
