import dev.ropeplatform.DoorDimensions;
class CheckSpacing {
    public static void main(String[] args) {
        float lastGap = 1;
        float lastTop = 0;
        for (int i = 0; i <= 100; i++) {
            float progress = i / 100f;
            float gap = DoorDimensions.spacing(progress);
            float bottom = DoorDimensions.bottom(progress);
            float top = bottom + gap * (DoorDimensions.ROPE_COUNT - 1);
            if (gap >= lastGap || gap <= DoorDimensions.ROPE_DIAMETER || top <= lastTop) throw new AssertionError();
            if (i % 50 == 0) System.out.printf("%.2f %.4f %.2f %.2f%n", progress, gap, bottom, top);
            lastGap = gap;
            lastTop = top;
        }
        if (DoorDimensions.bottom(1) < 2.3f || DoorDimensions.spacing(0) != .25f || lastGap != .0625f) throw new AssertionError();
    }
}
