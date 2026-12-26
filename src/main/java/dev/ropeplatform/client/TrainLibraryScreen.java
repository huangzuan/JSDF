package dev.ropeplatform.client;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.text.Text;
import org.mtr.core.data.Siding;
import org.mtr.core.data.VehicleCar;
import org.mtr.core.operation.UpdateDataRequest;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.ObjectArrayList;
import org.mtr.mod.InitClient;
import org.mtr.mod.client.MinecraftClientData;
import org.mtr.mod.packet.PacketUpdateData;

import java.util.List;

/** Independent preset browser. Selection is committed only by the Apply button. */
public final class TrainLibraryScreen extends Screen {
    private final Siding siding;
    private final Screen parent;
    private final TrainLibrary library;
    
    private final TrainModelPreview preview = new TrainModelPreview();
    private TextFieldWidget search;
    private ButtonWidget apply;
    private ButtonWidget addCar, removeCar;
    private TrainLibrary.Preset selected;
    private List<TrainLibrary.Preset> filtered;
    private String series = "全部";
    private String query = "";
    private String message = "";
    private int listScroll;
    private int seriesScroll;
    private final java.util.ArrayList<TrainLibrary.Car> composition = new java.util.ArrayList<>();
    private int compositionIndex = -1;
    private int compositionScroll;
    private int browseIndex, browseScroll;
    private boolean browsing, replacing, draggingCar;
    private ButtonWidget replaceGroup, chooseCar;
    private int listX, listWidth, previewX, previewWidth;
    private float yaw = 65, pitch = 12, zoom = 1;
    private static final int ROW_HEIGHT = 48;
    private static final int ACCENT = 0xFF76D5C6;

    public TrainLibraryScreen(Siding siding, Screen parent) {
        super(Text.literal("車両ライブラリ"));
        this.siding = siding;
        this.parent = parent;
        library = new TrainLibrary(siding.getTransportMode());
        filtered = library.presets;
        TrainLibrary.Preset installed = TrainLibrary.makePreset("installed", siding.getVehicleCars().stream()
                .map(library::fromSavedCar).toList());
        if (installed != null) composition.addAll(installed.cars());
        compositionIndex = composition.isEmpty() ? -1 : 0;
    }

    @Override protected void init() {
        listX = Math.min(110, width / 5);
        listWidth = Math.min(270, Math.max(130, (width - listX) * 42 / 100));
        previewX = listX + listWidth + 10;
        previewWidth = width - previewX - 12;
        int buttonY = height - 30;
        int buttonWidth = (width - 44) / 6;
        addButton(browsing ? "返回编组" : "返回", 0, buttonWidth, buttonY, this::close);
        if (browsing) {
            search = addDrawableChild(new TextFieldWidget(textRenderer, 12, 38, width - 24, 22,
                    Text.literal("搜索车辆")));
            search.setText(query);
            search.setPlaceholder(Text.literal("搜索系列、编组或车号"));
            search.setChangedListener(value -> { query = value; filter(); });
            addCar = addButton(replacing ? "换成这节车" : "加入这节车", 3, buttonWidth, buttonY, this::addSelectedCar);
            replaceGroup = addButton("替换为整组", 4, buttonWidth, buttonY, () -> {
                if (selected == null) return;
                composition.clear();
                composition.addAll(selected.cars());
                compositionIndex = 0;
                compositionScroll = 0;
                showBrowser(false, false);
            });
            filter();
        } else {
            addButton("选车", 1, buttonWidth, buttonY, () -> showBrowser(true, false));
            chooseCar = addButton("换车", 2, buttonWidth, buttonY, () -> showBrowser(true, true));
            removeCar = addButton("移除", 3, buttonWidth, buttonY, this::removeCar);
            apply = addButton("保存编组", 5, buttonWidth, buttonY, this::applyPreset);
            addButton("原版列表", 4, buttonWidth, buttonY, () -> client.setScreen(
                    new org.mtr.mod.screen.VehicleSelectorScreen(siding,
                            (org.mtr.mapping.mapper.ScreenExtension) parent)));
        }
    }

    private ButtonWidget addButton(String label, int slot, int buttonWidth, int y, Runnable action) {
        return addDrawableChild(ButtonWidget.builder(Text.literal(label), button -> action.run())
                .dimensions(12 + slot * (buttonWidth + 4), y, buttonWidth, 20).build());
    }

    private void showBrowser(boolean open, boolean replace) {
        browsing = open;
        replacing = replace;
        draggingCar = false;
        clearChildren();
        init();
    }

    private void filter() {
        filtered = library.presets.stream().filter(entry -> series.equals("全部") || entry.series().equals(series))
                .filter(entry -> entry.matches(query)).toList();
        listScroll = 0;
        if (!filtered.contains(selected)) select(filtered.isEmpty() ? null : filtered.get(0));
    }

    private void select(TrainLibrary.Preset entry) {
        selected = entry;
        browseIndex = 0;
        browseScroll = 0;
    }

    private int tableTop() { return height - 48 - tableRows() * 15 - 16; }
    private int tableRows() { return Math.max(2, Math.min(6, height / 90)); }
    private int visibleRows() { return Math.max(1, (tableTop() - 72) / ROW_HEIGHT); }
    private int visibleSeries() { return Math.max(1, (tableTop() - 72) / 25); }
    private List<String> seriesLabels() {
        var labels = new java.util.ArrayList<String>();
        labels.add("全部"); labels.addAll(library.series);
        return labels;
    }

    @Override public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        context.fill(0, 0, width, height, 0xFF10191F);
        if (!browsing) {
            renderComposition(context);
            super.render(context, mouseX, mouseY, delta);
            return;
        }
        context.drawText(textRenderer, "选车", 14, 14, 0xFFF1F6F7, false);
        context.drawText(textRenderer, "编组预设 · " + filtered.size() + " 项", listX, 18, 0xFF8FA9B4, false);
        context.fill(8, 68, listX - 8, tableTop() - 2, 0xFF18242D);
        List<String> labels = seriesLabels();
        for (int i = seriesScroll; i < Math.min(labels.size(), seriesScroll + visibleSeries()); i++) {
            int y = 74 + (i - seriesScroll) * 25;
            boolean active = labels.get(i).equals(series);
            if (active) context.fill(12, y - 3, listX - 12, y + 17, 0xFF2C4B50);
            context.drawText(textRenderer, textRenderer.trimToWidth(labels.get(i), listX - 36),
                    18, y + 2, active ? ACCENT : 0xFFABBDC5, false);
        }
        for (int i = listScroll; i < Math.min(filtered.size(), listScroll + visibleRows()); i++) {
            TrainLibrary.Preset entry = filtered.get(i);
            int y = 70 + (i - listScroll) * ROW_HEIGHT;
            boolean active = entry == selected;
            context.fill(listX, y, listX + listWidth, y + ROW_HEIGHT - 5, active ? 0xFF294449 : 0xFF1D2B35);
            context.fill(listX, y, listX + 3, y + ROW_HEIGHT - 5, active ? ACCENT : 0xFF46616B);
            context.drawText(textRenderer, textRenderer.trimToWidth(entry.title(), listWidth - 17),
                    listX + 10, y + 8, 0xFFF2F5F5, false);
            context.drawText(textRenderer, entry.cars().size() + " 両  ·  " + (int) entry.length() + " m",
                    listX + 10, y + 25, 0xFF9DB2BC, false);
        }
        if (filtered.isEmpty()) context.drawText(textRenderer, "没有匹配的车辆", listX + 10, 85, 0xFFBBC8CD, false);
        if (filtered.size() > visibleRows()) {
            int available = Math.max(1, tableTop() - 72);
            int thumb = Math.max(12, available * visibleRows() / filtered.size());
            int y = 70 + (available - thumb) * listScroll / Math.max(1, filtered.size() - visibleRows());
            context.fill(listX + listWidth - 3, y, listX + listWidth, y + thumb, ACCENT);
        }
        if (selected != null) renderDetails(context);
        addCar.active = replaceGroup.active = selected != null;
        super.render(context, mouseX, mouseY, delta);
    }

    private void renderComposition(DrawContext context) {
        TrainLibrary.Preset current = currentComposition();
        context.drawText(textRenderer, "当前编组", 14, 14, 0xFFF1F6F7, false);
        context.fill(8, 38, previewX - 8, height - 48, 0xFF18242D);
        if (current == null) {
            context.drawText(textRenderer, "暂无车辆，点击下方「选车」", 16, 50, ACCENT, false);
        } else {
            context.drawText(textRenderer, current.cars().size() + " 节 · "
                    + (int) Math.ceil(current.length()) + " m · 拖动车厢排序", 16, 47, ACCENT, false);
            drawRows(context, composition, compositionIndex, compositionScroll, homeRows(), 64, previewX - 8, 24);
            renderPreview(context, "车厢预览", composition, compositionIndex, 38, height - 48);
        }
        chooseCar.active = compositionIndex >= 0;
        removeCar.active = composition.size() > 1;
        apply.active = current != null && fits(current);
        String status = current != null && !fits(current) ? "编组超过存车线长度或节数限制" : message;
        if (!status.isEmpty()) context.drawText(textRenderer, status, 14, height - 43, 0xFFFFBF85, false);
    }

    private int homeRows() { return Math.max(1, (height - 112) / 24); }

    private void renderDetails(DrawContext context) {
        renderPreview(context, selected.title(), selected.cars(), browseIndex, 70, tableTop() - 2);
        int top = tableTop();
        context.fill(8, top, width - 12, height - 48, 0xFF18242D);
        context.drawText(textRenderer, "点击车厢选择要加入或替换的单节", 14, top + 3, ACCENT, false);
        drawRows(context, selected.cars(), browseIndex, browseScroll, tableRows(), top + 16, width - 12, 15);
    }

    private void drawRows(DrawContext context, List<TrainLibrary.Car> cars, int index, int scroll,
                          int rows, int top, int right, int rowHeight) {
        for (int i = scroll; i < Math.min(cars.size(), scroll + rows); i++) {
            int y = top + (i - scroll) * rowHeight;
            context.fill(12, y, right - 4, y + rowHeight - 1, i == index ? 0xFF294449 : 0xFF20303A);
            context.drawText(textRenderer, textRenderer.trimToWidth((i + 1) + ". " + cars.get(i).name(),
                    right - 32), 18, y + (rowHeight - 9) / 2, 0xFFE6EFF0, false);
        }
    }

    private void renderPreview(DrawContext context, String title, List<TrainLibrary.Car> cars,
                               int index, int top, int bottom) {
        context.fill(previewX, top, width - 12, bottom, 0xFF22313C);
        context.drawText(textRenderer, textRenderer.trimToWidth(title, previewWidth - 20),
                previewX + 10, top + 10, 0xFFF3F6F7, false);
        TrainLibrary.Car car = cars.get(index);
        String current = "当前车厢 " + (index + 1) + "/" + cars.size() + " · " + car.name();
        context.drawText(textRenderer, textRenderer.trimToWidth(current, previewWidth - 20),
                previewX + 10, top + 27, ACCENT, false);
        String error = car.resource() == null ? "找不到此车厢的模型资源" :
                preview.render(context, car, previewX + 3, top + 44, previewWidth - 6,
                        Math.max(1, bottom - top - 48), yaw, pitch, zoom);
        if (!error.isEmpty()) context.drawText(textRenderer, textRenderer.trimToWidth(error, previewWidth - 20),
                previewX + 10, top + 55, 0xFFFFBF85, false);
    }

    private boolean fits(TrainLibrary.Preset preset) {
        return preset.cars().size() <= siding.getTransportMode().maxLength
                && Double.isFinite(preset.length()) && preset.length() <= siding.getRailLength() + .001;
    }

    private TrainLibrary.Preset currentComposition() {
        return TrainLibrary.makePreset("custom", composition);
    }

    private void addSelectedCar() {
        if (selected == null || selected.cars().isEmpty()) return;
        TrainLibrary.Car car = selected.cars().get(browseIndex);
        if (replacing) {
            composition.set(compositionIndex, car);
        } else {
            composition.add(car);
            compositionIndex = composition.size() - 1;
        }
        compositionScroll = Math.max(0, compositionIndex - homeRows() + 1);
        showBrowser(false, false);
    }

    private void removeCar() {
        if (compositionIndex < 0 || composition.size() <= 1) return;
        composition.remove(compositionIndex);
        compositionIndex = Math.min(compositionIndex, composition.size() - 1);
        compositionScroll = clampScroll(compositionScroll, composition.size(), homeRows());
    }

    private void applyPreset() {
        TrainLibrary.Preset current = currentComposition();
        if (current == null || !fits(current)) return;
        ObjectArrayList<VehicleCar> replacement = new ObjectArrayList<>();
        current.cars().forEach(car -> replacement.add(car.create()));
        ObjectArrayList<VehicleCar> previous = new ObjectArrayList<>(siding.getVehicleCars());
        try {
            siding.setVehicleCars(replacement);
            InitClient.REGISTRY_CLIENT.sendPacketToServer(new PacketUpdateData(
                    new UpdateDataRequest(MinecraftClientData.getDashboardInstance()).addSiding(siding)));
            close();
        } catch (RuntimeException exception) {
            siding.setVehicleCars(previous);
            message = "保存编组失败，请查看日志";
            org.slf4j.LoggerFactory.getLogger("RopeTrainLibrary").error("Cannot apply train preset", exception);
        }
    }

    @Override public boolean mouseClicked(double x, double y, int button) {
        if (super.mouseClicked(x, y, button)) return true;
        if (button != 0) return false;
        if (!browsing) {
            int index = homeRow(x, y);
            if (index < 0) return false;
            compositionIndex = index;
            draggingCar = true;
            setDragging(true);
            return true;
        }
        if (x >= 12 && x < listX - 12 && y >= 71 && y < tableTop() - 2) {
            int index = (int) ((y - 71) / 25) + seriesScroll;
            List<String> labels = seriesLabels();
            if (index < labels.size()) { series = labels.get(index); filter(); return true; }
        }
        if (x >= listX && x < listX + listWidth && y >= 70 && y < 70 + visibleRows() * ROW_HEIGHT) {
            int index = (int) ((y - 70) / ROW_HEIGHT) + listScroll;
            if (index < filtered.size()) { select(filtered.get(index)); return true; }
        }
        if (selected != null && x >= 12 && x < width - 16 && y >= tableTop()+16 && y < height-48) {
            int index = browseScroll + (int)((y-tableTop()-16)/15);
            if (index < selected.cars().size()) browseIndex = index;
            return true;
        }
        return false;
    }

    @Override public boolean mouseDragged(double x, double y, int button, double dx, double dy) {
        if (button == 0 && draggingCar) {
            int target = homeRow(x, y);
            if (target >= 0 && target != compositionIndex) {
                composition.add(target, composition.remove(compositionIndex));
                compositionIndex = target;
            }
            return true;
        }
        if (button == 0 && x >= previewX && y >= (browsing ? 114 : 82)
                && y < (browsing ? tableTop() - 2 : height - 48)) {
            yaw += (float) dx * .65F;
            pitch = Math.max(-60, Math.min(60, pitch + (float) dy * .5F));
            return true;
        }
        return super.mouseDragged(x, y, button, dx, dy);
    }

    @Override public boolean mouseScrolled(double x, double y, double horizontal, double vertical) {
        int step = (int) Math.signum(vertical);
        if (!browsing && x < previewX) {
            compositionScroll = clampScroll(compositionScroll - step, composition.size(), homeRows());
        } else if (browsing && y >= tableTop() && y < height - 48) {
            browseScroll = clampScroll(browseScroll - step, selected == null ? 0 : selected.cars().size(), tableRows());
        } else if (x >= previewX) {
            zoom = Math.max(.5F, Math.min(3F, zoom + (float) vertical * .12F));
        } else if (x < listX) {
            seriesScroll = Math.max(0, Math.min(Math.max(0, seriesLabels().size() - visibleSeries()), seriesScroll - (int) vertical));
        } else {
            listScroll = Math.max(0, Math.min(Math.max(0, filtered.size() - visibleRows()), listScroll - (int) vertical));
        }
        return true;
    }

    private int homeRow(double x, double y) {
        if (x < 12 || x >= previewX - 8 || y < 64 || y >= 64 + homeRows() * 24) return -1;
        int index = compositionScroll + (int) ((y - 64) / 24);
        return index < composition.size() ? index : -1;
    }

    private int clampScroll(int scroll, int size, int visible) {
        return Math.max(0, Math.min(scroll, size - visible));
    }

    @Override public boolean mouseReleased(double x, double y, int button) {
        if (button == 0 && draggingCar) {
            draggingCar = false;
            setDragging(false);
            return true;
        }
        return super.mouseReleased(x, y, button);
    }

    @Override public void close() {
        if (browsing) showBrowser(false, false);
        else client.setScreen(parent);
    }
    // The opaque panels are drawn before the model. Screen.render would
    // otherwise paint Minecraft's default background over those panels.
    @Override public void renderBackground(DrawContext context, int mouseX, int mouseY, float delta) {}
    @Override public void removed() { preview.close(); }
    @Override public boolean shouldPause() { return false; }
}
