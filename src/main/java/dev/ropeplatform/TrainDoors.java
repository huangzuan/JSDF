package dev.ropeplatform;

import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import org.mtr.core.data.Vehicle;
import org.mtr.core.tool.Vector;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;

public final class TrainDoors {
    private record Key(String dimension, long vehicle) {}
    private record Signal(long updated, float progress, List<Car> cars) {}
    private static final ConcurrentHashMap<Key, Signal> SIGNALS = new ConcurrentHashMap<>();

    public static void publish(String dimension, Vehicle vehicle, double value) {
        Key key = new Key(dimension, vehicle.getId());
        if (value <= 0 || vehicle.isMoving()) {
            if (!SIGNALS.isEmpty()) SIGNALS.remove(key);
            return;
        }
        SIGNALS.compute(key, (ignored, old) -> new Signal(System.nanoTime(), (float) value,
                old == null ? collectCars(vehicle) : old.cars));
    }

    private static List<Car> collectCars(Vehicle vehicle) {
        List<Car> result = new ArrayList<>();
        for (var pair : vehicle.getVehicleCarsAndPositions()) {
            var bogies = pair.right();
            if (bogies.isEmpty()) continue;
            var first = bogies.get(0);
            var last = bogies.get(bogies.size() - 1);
            Vector front = Vector.getAverage(first.left(), first.right());
            Vector back = Vector.getAverage(last.left(), last.right());
            Vector center = Vector.getAverage(front, back);
            double dx = front.x - back.x;
            double dz = front.z - back.z;
            if (Math.hypot(dx, dz) < 0.01) {
                dx = first.left().x - first.right().x;
                dz = first.left().z - first.right().z;
            }
            double distance = Math.hypot(dx, dz);
            if (distance >= 0.01) {
                double pivot = (pair.left().getBogie1Position() + pair.left().getBogie2Position()) / 2;
                double alongX = dx / distance;
                double alongZ = dz / distance;
                result.add(new Car(center.x + alongX * pivot, center.y, center.z + alongZ * pivot,
                        alongX, alongZ, pair.left().getLength() / 2, pair.left().getWidth() / 2));
            }
        }
        return List.copyOf(result);
    }

    static void drive(String dimension, DoorNetwork network) {
        var now = System.nanoTime();
        SIGNALS.forEach((key, signal) -> {
            if (now - signal.updated > 1_000_000_000L) {
                SIGNALS.remove(key, signal);
            } else if (key.dimension.equals(dimension)) {
                network.offer(signal.cars, signal.progress);
            }
        });
    }

    static void reset() {
        SIGNALS.clear();
    }

    record Car(double x, double y, double z, double dx, double dz, double halfLength, double halfWidth) {
        // Resource packs can report a width of 2 even at a three-block platform offset.
        double platformReach() {
            return Math.max(3.5, halfWidth + 1.5);
        }

        double coverageEnd(BlockPos post, Direction facing, double covered) {
            int fx = facing.getOffsetX();
            int fz = facing.getOffsetZ();
            if (Math.abs(dx * fx + dz * fz) > 0.4 || Math.abs(y - post.getY()) > 2.5) return covered;
            double across = (x - post.getX() - 0.5) * fx + (z - post.getZ() - 0.5) * fz;
            if (across < Math.max(0.5, halfWidth - 0.65) || across > platformReach()) return covered;
            // Spans are indexed from west to east or north to south.
            double along = fx == 0 ? x - post.getX() - 0.5 : z - post.getZ() - 0.5;
            double reach = halfLength * Math.abs(fx == 0 ? dx : dz) + 0.25;
            return along - reach <= covered && along + reach > covered ? along + reach : covered;
        }
    }

    static boolean coversSpan(List<Car> cars, BlockPos post, Direction facing, int length) {
        double covered = 0;
        for (int i = 0; i < cars.size(); i++) {
            double next = covered;
            for (Car car : cars) next = Math.max(next, car.coverageEnd(post, facing, covered));
            if (next == covered) return false;
            covered = next;
            if (covered >= length) return true;
        }
        return false;
    }
}
