package dev.ropeplatform;

public final class DoorDimensions {
    public static final int MAX_SPAN = 20;
    public static final int POST_HEIGHT = 3;
    public static final double POST_RADIUS = 3 / 16.0;
    public static final int ROPE_COUNT = 5;
    public static final float LOWEST_ROPE = 0.3F;
    public static final float ROPE_SPACING = 0.25F;
    public static final float OPEN_SPACING = 1.25F / 16;
    public static final float ROPE_DIAMETER = 1 / 32F;
    public static final float LIFT_HEIGHT = 39.8F / 16 - LOWEST_ROPE;
    public static final int CLEARANCE = POST_HEIGHT;
    public static final int COLLISION_LAYERS = 2;
    public static final float PASSABLE_PROGRESS = 1;

    public static float spacing(float progress) {
        return ROPE_SPACING + (OPEN_SPACING - ROPE_SPACING) * progress;
    }

    public static float bottom(float progress) {
        return LOWEST_ROPE + LIFT_HEIGHT * progress;
    }

    private DoorDimensions() {}
}
