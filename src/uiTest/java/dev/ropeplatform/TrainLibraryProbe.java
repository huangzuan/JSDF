package dev.ropeplatform;

import dev.ropeplatform.client.TrainLibrary;
import dev.ropeplatform.client.TrainLibraryScreen;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.gui.screen.TitleScreen;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.client.util.ScreenshotRecorder;
import org.mtr.core.data.Position;
import org.mtr.core.data.Siding;
import org.mtr.core.data.TransportMode;
import org.mtr.mod.client.MinecraftClientData;
import org.mtr.mod.screen.SidingScreen;

/** Runs only in the isolated UI test installation. Never opens a world. */
public final class TrainLibraryProbe implements ClientModInitializer {
    private int ticks;
    private int phase;
    private TrainLibraryScreen screen;

    @Override public void onInitializeClient() {
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            try {
                ticks++;
                if (phase == 0 && ticks > 40 && client.getOverlay() == null && client.currentScreen instanceof TitleScreen) {
                    Siding siding = new Siding(new Position(0,0,0), new Position(200,0,0),
                            200, TransportMode.TRAIN, new MinecraftClientData());
                    var parent = new SidingScreen(siding, TransportMode.TRAIN, null);
                    var button = SidingScreen.class.getDeclaredMethod("lambda$new$0", org.mtr.mapping.holder.ButtonWidget.class);
                    button.setAccessible(true);
                    button.invoke(parent, new Object[]{null});
                    if (!(client.currentScreen instanceof TrainLibraryScreen)) throw new AssertionError("Standalone entrypoint");
                    screen = (TrainLibraryScreen) client.currentScreen;
                    TrainLibrary library = (TrainLibrary) field(screen, "library");
                    long own = library.presets.stream().filter(preset -> preset.id().startsWith("kintetsu_")).count();
                    if (own < 273) throw new AssertionError("Missing grouped presets: " + own);
                    var browser = screen.getClass().getDeclaredMethod("showBrowser", boolean.class, boolean.class);
                    browser.setAccessible(true);
                    browser.invoke(screen, true, false);
                    TextFieldWidget search = (TextFieldWidget) field(screen, "search");
                    search.setText("DH05");
                    var selected = (TrainLibrary.Preset) field(screen, "selected");
                    if (selected.cars().size() != 6 || selected.length() != 120) throw new AssertionError("DH05 formation");
                    press(screen, "replaceGroup");
                    screen.mouseClicked(25, 70, 0);
                    screen.mouseDragged(25, 98, 0, 0, 28);
                    screen.mouseReleased(25, 98, 0);
                    var cars = (java.util.List<?>) field(screen, "composition");
                    if (!cars.get(1).equals(selected.cars().get(0))) throw new AssertionError("Drag reorder");
                    press(screen, "chooseCar");
                    var top = screen.getClass().getDeclaredMethod("tableTop");
                    top.setAccessible(true);
                    screen.mouseClicked(25, (int) top.invoke(screen) + 48, 0);
                    press(screen, "addCar");
                    if (!cars.get(1).equals(selected.cars().get(2)) || cars.size() != 6) throw new AssertionError("Replace car");
                    browser.invoke(screen, true, false);
                    press(screen, "addCar");
                    if (cars.size() != 7) throw new AssertionError("Append car");
                    phase = 1; ticks = 0;
                } else if (phase == 1 && ticks > 25) {
                    try (var image = ScreenshotRecorder.takeScreenshot(client.getFramebuffer())) {
                        if ((image.getColor(4, 4) & 0xFFFFFF) != 0x1F1910) {
                            throw new AssertionError("Custom UI background is obscured");
                        }
                    }
                    var cache = (java.util.Map<?, ?>) field(field(screen, "preview"), "cache");
                    if (cache.isEmpty()) throw new AssertionError("Preview was not rendered");
                    for (Object mesh : cache.values()) {
                        var error = mesh.getClass().getDeclaredMethod("error");
                        error.setAccessible(true);
                        if (!error.invoke(mesh).equals("")) throw new AssertionError(error.invoke(mesh));
                    }
                    screen.mouseDragged(screen.width - 100, 150, 0, 12, -6);
                    screen.mouseScrolled(screen.width - 100, 150, 0, 1);
                    ScreenshotRecorder.saveScreenshot(client.runDirectory, client.getFramebuffer(), text -> {});
                    System.out.println("UI_PROBE_PASS DH05=6cars/120m rotation/zoom/render OK fangsu="
                            + FabricLoader.getInstance().isModLoaded("fangsu"));
                    var browser = screen.getClass().getDeclaredMethod("showBrowser", boolean.class, boolean.class);
                    browser.setAccessible(true);
                    browser.invoke(screen, true, false);
                    var search = (TextFieldWidget) field(screen, "search");
                    search.setText("Mi30");
                    var narrow = (TrainLibrary.Preset) field(screen, "selected");
                    if (!narrow.id().equals("kintetsu_6422_mi30") || narrow.cars().size() != 2)
                        throw new AssertionError("Missing Mi30");
                    search.setText("高安回送");
                    var transport = (TrainLibrary.Preset) field(screen, "selected");
                    var order = transport.cars().stream()
                            .map(car -> car.id().substring(car.id().lastIndexOf('_') + 1)).toList();
                    if (!order.equals(java.util.List.of("moto97", "6419", "6519", "moto98")))
                        throw new AssertionError("Transport order: " + order);
                    search.setText("Mi32");
                    phase = 2; ticks = 0;
                } else if (phase == 2 && ticks > 40) {
                    var failures = (java.util.Map<?, ?>) field(field(field(screen, "preview"), "mtrPreview"), "failures");
                    if (!failures.isEmpty()) throw new AssertionError(failures);
                    var cache = (java.util.Map<?, ?>) field(field(screen, "preview"), "cache");
                    if (cache.keySet().stream().noneMatch(key -> key.toString().contains("kintetsu_6432_mi32")))
                        throw new AssertionError("Mi32 preview was not rendered");
                    ScreenshotRecorder.saveScreenshot(client.runDirectory, client.getFramebuffer(), text -> {});
                    ((TextFieldWidget) field(screen, "search")).setText("TF25");
                    phase = 3; ticks = 0;
                } else if (phase == 3 && ticks > 20) {
                    var cache = (java.util.Map<?, ?>) field(field(screen, "preview"), "cache");
                    if (cache.keySet().stream().noneMatch(key -> key.toString().contains("hakarukun_tf25")))
                        throw new AssertionError("TF25 preview was not rendered");
                    ScreenshotRecorder.saveScreenshot(client.runDirectory, client.getFramebuffer(), text -> {});
                    System.out.println("NATIVE_PREVIEW_PASS");
                    client.scheduleStop();
                }
            } catch (Throwable exception) {
                exception.printStackTrace();
                System.out.println("UI_PROBE_FAILED");
                client.scheduleStop();
            }
        });
    }

    private static void press(TrainLibraryScreen screen, String name) throws Exception {
        var button = (net.minecraft.client.gui.widget.ButtonWidget) field(screen, name);
        screen.mouseClicked(button.getX() + 2, button.getY() + 2, 0);
    }
    private static Object field(Object target, String name) throws Exception {
        var field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(target);
    }

    private static boolean hasObj(TrainLibrary.Car car) {
        if (car.definition() == null || !car.definition().has("models")) return false;
        for (var model : car.definition().getAsJsonArray("models")) {
            if (model.getAsJsonObject().get("modelResource").getAsString().endsWith(".obj")) return true;
        }
        return false;
    }
}
