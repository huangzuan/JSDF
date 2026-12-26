package dev.ropeplatform.client;

import org.mtr.core.data.TransportMode;
import org.mtr.core.data.VehicleCar;
import org.mtr.libraries.com.google.gson.JsonObject;
import org.mtr.libraries.com.google.gson.JsonParser;
import net.minecraft.client.MinecraftClient;
import net.minecraft.util.Identifier;
import org.mtr.mod.client.CustomResourceLoader;
import org.mtr.mod.resource.VehicleResource;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;

/** Data for the standalone selector, built from MTR's loaded registry and pack presets. */
public final class TrainLibrary {
    public record Car(String id, String name, VehicleResource resource, JsonObject definition,
                      VehicleCar savedCar) {
        public Car(String id, String name, VehicleResource resource, JsonObject definition) {
            this(id, name, resource, definition, null);
        }

        public VehicleCar create() {
            if (savedCar != null) return savedCar;
            return new VehicleCar(id, resource.getLength(), resource.getWidth(),
                    resource.getBogie1Position(), resource.getBogie2Position(),
                    resource.getCouplingPadding1(), resource.getCouplingPadding2());
        }
    }
    public record Preset(String id, String title, String series, List<Car> cars, String search, double length) {
        public boolean matches(String query) {
            for (String word : query.toLowerCase(Locale.ROOT).strip().split("\\s+")) {
                if (!search.contains(word)) return false;
            }
            return true;
        }
    }

    public final List<Preset> presets;
    public final List<String> series;
    private final Map<String, Car> carsById = new HashMap<>();

    Car fromSavedCar(VehicleCar saved) {
        String id = saved.getVehicleId();
        Car car = carsById.get(id);
        return car == null ? new Car(id, id, null, null, saved)
                : new Car(id, car.name(), car.resource(), car.definition(), saved);
    }

    public TrainLibrary(TransportMode mode) {
        Map<String, VehicleResource> resources = new LinkedHashMap<>();
        CustomResourceLoader.iterateVehicles(mode, resource -> resources.put(resource.getId(), resource));
        Map<String, String> families = new HashMap<>();
        var familyTags = CustomResourceLoader.getVehicleTags(mode).get("family");
        if (familyTags != null) familyTags.forEach((family, ids) -> ids.forEach(id -> families.put(id, family)));
        Map<String, JsonObject> definitions = new HashMap<>();
        read("mtr_custom_resources.json", root -> {
            if (root.has("vehicles")) root.getAsJsonArray("vehicles").forEach(element -> {
                JsonObject car = element.getAsJsonObject();
                definitions.put(car.get("id").getAsString(), car);
            });
        });
        Map<String, JsonObject> rules = new LinkedHashMap<>();
        Map<String, String> membership = new HashMap<>();
        read("rope_train_presets.json", root -> {
            if (root.has("vehicles")) root.getAsJsonObject("vehicles").entrySet().forEach(entry ->
                    membership.put(entry.getKey(), entry.getValue().getAsJsonObject().get("prefix").getAsString()));
            if (root.has("train_formations")) root.getAsJsonArray("train_formations").forEach(element -> {
                JsonObject preset = element.getAsJsonObject();
                rules.put(preset.get("prefix").getAsString(), preset);
            });
        });
        List<Preset> loaded = new ArrayList<>();
        resources.forEach((id, resource) -> carsById.put(id,
                new Car(id, resource.getName().getString(), resource, definitions.get(id))));
        HashSet<String> covered = new HashSet<>();
        for (Map.Entry<String, JsonObject> rule : rules.entrySet()) {
            List<Car> cars = new ArrayList<>();
            boolean missing = false;
            for (var item : rule.getValue().getAsJsonArray("items")) {
                String id = item.getAsJsonObject().get("id").getAsString();
                VehicleResource resource = resources.get(id);
                if (resource == null) { missing = true; break; }
                cars.add(new Car(id, resource.getName().getString(), resource, definitions.get(id)));
            }
            if (missing || cars.isEmpty()) continue;
            loaded.add(preset(rule.getKey(), cars, families.getOrDefault(cars.get(0).id(), "")));
            // Coupled cab choices are accessible through the original selector.
            resources.keySet().stream().filter(id -> id.startsWith(rule.getKey() + "_"))
                    .forEach(covered::add);
            cars.forEach(car -> covered.add(car.id));
        }
        HashSet<String> loadedGroups = new HashSet<>();
        loaded.forEach(preset -> loadedGroups.add(preset.id));
        membership.forEach((id, group) -> { if (loadedGroups.contains(group)) covered.add(id); });
        resources.forEach((id, resource) -> {
            if (!covered.contains(id)) loaded.add(preset(id, List.of(
                    new Car(id, resource.getName().getString(), resource, definitions.get(id))),
                    families.getOrDefault(id, "")));
        });
        loaded.sort(Comparator.comparing(Preset::series).thenComparing(Preset::title));
        presets = List.copyOf(loaded);
        series = loaded.stream().map(Preset::series).distinct().sorted().toList();
    }

    private static Preset preset(String id, List<Car> cars, String family) {
        String[] words = cars.get(0).name.split("\\s+");
        int common = words.length;
        for (Car car : cars) {
            String[] other = car.name.split("\\s+");
            int index = 0;
            while (index < common && index < other.length && words[index].equals(other[index])) index++;
            common = index;
        }
        String title = common == 0 ? cars.get(0).name : String.join(" ", java.util.Arrays.copyOf(words, common));
        if (id.equals("kintetsu_5800_long")) title += " · 縦向き座席";
        if (id.equals("kintetsu_5800_cross")) title += " · 横向き座席";
        if (id.endsWith("_coupled")) title = cars.get(0).name().split("【")[0].strip() + " · 重联 " + id.substring(id.lastIndexOf('_', id.length()-9)+1, id.length()-8).replace('x', '+');
        String series = TrainCategory.identify(id, title, family);
        StringBuilder search = new StringBuilder(id).append(' ').append(title);
        cars.forEach(car -> search.append(' ').append(car.id).append(' ').append(car.name));
        double length = 0;
        for (int i = 0; i < cars.size(); i++) {
            length += cars.get(i).create().getTotalLength(i == 0, i == cars.size() - 1);
        }
        return new Preset(id, title, series, List.copyOf(cars), search.toString().toLowerCase(Locale.ROOT), length);
    }

    /** Builds an ad-hoc formation from any loaded cars, including packs without preset metadata. */
    public static Preset makePreset(String id, List<Car> cars) {
        if (cars == null || cars.isEmpty()) return null;
        return preset(id, List.copyOf(cars), "");
    }

    private static void read(String path, Consumer<JsonObject> consumer) {
        for (var resource : MinecraftClient.getInstance().getResourceManager().getAllResources(new Identifier("mtr", path))) {
            try (var reader = resource.getReader()) {
                consumer.accept(JsonParser.parseReader(reader).getAsJsonObject());
            } catch (Exception exception) {
                org.slf4j.LoggerFactory.getLogger("JSDF").error("╳ TRAINS │ {} / assets/mtr/{} · {}",
                        resource.getResourcePackName(), path, exception.toString());
            }
        }
    }
}
