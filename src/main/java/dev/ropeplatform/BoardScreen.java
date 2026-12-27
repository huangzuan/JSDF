package dev.ropeplatform;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PacketByteBufs;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import org.mtr.mod.InitClient;
import java.util.ArrayList;
import java.util.List;

final class BoardScreen extends Screen {
    private record Platform(long id, String name) {}
    private final List<Platform> options = new ArrayList<>();
    private final BlockPos pos;
    private final boolean[] hidden = new boolean[3];
    private final java.util.Set<Long> selected = new java.util.LinkedHashSet<>();
    private final String automatic;
    private boolean choosing;
    private boolean choosingKinds;
    private int kinds;
    private int page;
    private final DepartureBoard.Entity board;
    private final Choice[] rows = new Choice[3];
    private java.util.List<org.mtr.core.operation.ArrivalResponse> departures = List.of();
    private String message;
    private boolean alternating;
    private long displayPlatform;
    private int filter;
    private int x, y, panelWidth;
    private static final int ACCENT = 0xFF76D5C6;

    static void register() {
        ClientPlayNetworking.registerGlobalReceiver(BoardSettings.OPEN, (client, handler, buf, sender) -> {
            BlockPos pos = buf.readBlockPos();
            client.execute(() -> {
                if (client.world != null && client.world.getBlockEntity(pos) instanceof DepartureBoard.Entity board) {
                    client.setScreen(new BoardScreen(board));
                }
            });
        });
    }

    private BoardScreen(DepartureBoard.Entity board) {
        super(board.getCachedState().getBlock().getName());
        this.board = board;
        pos = board.getPos();
        alternating = board.alternating;
        displayPlatform = board.displayPlatform;
        filter = board.filter;
        kinds = board.kinds;
        message = board.getMessage(0);
        for (int i = 0; i < hidden.length; i++) hidden[i] = board.getHideArrival(i);
        automatic = board.getCachedState().isOf(RopeDoors.TRACK_BOARD) ? "全站站台" : "自动识别附近站台";
        var station = InitClient.findStation(board.getPos2());
        if (station != null) {
            for (var platform : station.savedRails) {
                options.add(new Platform(platform.getId(), platform.getStationName() + "  ·  " + platform.getName()));
            }
        }
        for (long id : board.getPlatformIds()) {
            selected.add(id);
            if (options.stream().noneMatch(p -> p.id == id)) options.add(new Platform(id, "站台 " + id));
        }
    }

    @Override
    protected void init() {
        panelWidth = Math.min(440, width - 16);
        x = (width - panelWidth) / 2;
        y = Math.max(0, (height - 212) / 2);
        if (choosingKinds) {
            kindChoices();
            return;
        }
        if (choosing) {
            platformChoices();
            return;
        }
        int left = panelWidth / 3;
        int content = x + left + 12;
        int available = panelWidth - left - 24;
        addDrawableChild(ButtonWidget.builder(Text.literal("显示种别 · 细选"), b -> {
            choosingKinds = true;
            refresh();
        }).dimensions(x + 8, y + 28, left - 16, 18).build());
        choice("特急＋通勤", x + 8, y + 48, left - 16, () -> filter == 2, () -> { filter = 2; updateRows(); });
        choice("仅特急", x + 8, y + 73, left - 16, () -> filter == 1, () -> { filter = 1; updateRows(); });
        choice("仅通勤", x + 8, y + 98, left - 16, () -> filter == 0, () -> { filter = 0; updateRows(); });
        choice("日英上下双行", x + 8, y + 143, left - 16, () -> !alternating, () -> alternating = false);
        choice("日英轮换", x + 8, y + 168, left - 16, () -> alternating, () -> alternating = true);
        int stationWidth = available / 2 - 2;
        addDrawableChild(ButtonWidget.builder(platformName(), button -> {
            choosing = true;
            refresh();
        }).dimensions(content, y + 44, stationWidth, 20).build());
        var focus = addDrawableChild(ButtonWidget.builder(displayName(), button -> {
            var choices = new ArrayList<Long>(selected);
            displayPlatform = choices.indexOf(displayPlatform) + 1 < choices.size()
                    ? choices.get(choices.indexOf(displayPlatform) + 1) : 0;
            button.setMessage(displayName());
        }).dimensions(content + stationWidth + 4, y + 44, stationWidth, 20).build());
        focus.active = selected.size() > 1;
        var field = addDrawableChild(new TextFieldWidget(textRenderer, content, y + 83, available, 19,
                Text.literal("自定义消息")));
        field.setMaxLength(120);
        field.setText(message == null ? "" : message);
        field.setChangedListener(value -> message = value);

        for (int i = 0; i < hidden.length; i++) {
            int slot = i;
            rows[i] = choice("", content, y + 120 + i * 19, available, () -> !hidden[slot],
                    () -> hidden[slot] = !hidden[slot]);
            rows[i].setHeight(18);
            rows[i].update = this::updateRows;
        }
        updateRows();
        addDrawableChild(ButtonWidget.builder(Text.literal("取消"), b -> close())
                .dimensions(content, y + 178, available / 2 - 3, 22).build());
        addDrawableChild(ButtonWidget.builder(Text.literal("保存"), b -> save())
                .dimensions(content + available / 2 + 3, y + 178, available / 2 - 3, 22).build());
    }

    private Choice choice(String label, int x, int y, int width, java.util.function.BooleanSupplier selected,
                          Runnable action) {
        return addDrawableChild(new Choice(label, x, y, width, selected, action));
    }

    private final class Choice extends ButtonWidget {
        private final java.util.function.BooleanSupplier selected;
        private Runnable update = () -> {};

        Choice(String label, int x, int y, int width, java.util.function.BooleanSupplier selected, Runnable action) {
            super(x, y, width, 22, Text.literal(label), button -> action.run(), DEFAULT_NARRATION_SUPPLIER);
            this.selected = selected;
        }

        @Override
        public void onPress() {
            super.onPress();
            update.run();
        }

        @Override
        public void renderWidget(DrawContext context, int mouseX, int mouseY, float delta) {
            boolean active = selected.getAsBoolean();
            int x = getX(), y = getY();
            context.fill(x, y, x + getWidth(), y + getHeight(), active ? 0xFF294449 : 0xFF1D2B35);
            context.fill(x, y, x + 3, y + getHeight(), active ? ACCENT : 0xFF46616B);
            if (isHovered() || isFocused()) context.drawBorder(x, y, getWidth(), getHeight(), ACCENT);
            context.drawText(textRenderer, getMessage(), x + 8, y + (getHeight() - 9) / 2, active ? ACCENT : 0xFFABBDC5, false);
        }
    }

    private void refresh() {
        clearChildren();
        init();
    }

    private void kindChoices() {
        String[] labels = {"普通", "準急", "区間準急", "急行", "区間急行", "快速急行", "特急", "其他"};
        int step = (panelWidth - 16) / 2;
        for (int i = 0; i < labels.length; i++) {
            int bit = 1 << i;
            choice(labels[i], x + 8 + i % 2 * step, y + 36 + i / 2 * 30, step - 4,
                    () -> (kinds & bit) != 0, () -> kinds ^= bit);
        }
        choice("全部种别", x + 8, y + 177, step - 4, () -> kinds == 255, () -> kinds = 255);
        addDrawableChild(ButtonWidget.builder(Text.literal("完成"), b -> {
            choosingKinds = false;
            refresh();
        }).dimensions(x + 8 + step, y + 177, step - 4, 22).build());
    }

    private void platformChoices() {
        int step = (panelWidth - 16) / 3;
        choice(automatic, x + 8, y + 30, step - 4, selected::isEmpty, selected::clear);
        choice("全选当前列表", x + 8 + step, y + 30, step - 4,
                () -> !options.isEmpty() && options.stream().allMatch(p -> selected.contains(p.id)),
                () -> options.forEach(p -> selected.add(p.id)));
        choice("清空选择", x + 8 + step * 2, y + 30, step - 4, () -> false, selected::clear);
        int start = page * 5;
        for (int i = start; i < Math.min(start + 5, options.size()); i++) {
            Platform option = options.get(i);
            choice(textRenderer.trimToWidth(option.name, panelWidth - 34), x + 8, y + 57 + (i - start) * 24,
                    panelWidth - 16, () -> selected.contains(option.id), () -> {
                        if (!selected.remove(option.id)) selected.add(option.id);
                    });
        }
        addDrawableChild(ButtonWidget.builder(Text.literal("上一页"), b -> {
            page--;
            refresh();
        }).dimensions(x + 8, y + 181, step - 4, 21).build()).active = page > 0;
        addDrawableChild(ButtonWidget.builder(Text.literal("下一页"), b -> {
            page++;
            refresh();
        }).dimensions(x + 8 + step, y + 181, step - 4, 21).build()).active = start + 5 < options.size();
        addDrawableChild(ButtonWidget.builder(Text.literal("完成"), b -> {
            if (selected.size() < 2 || !selected.contains(displayPlatform)) displayPlatform = 0;
            choosing = false;
            refresh();
        }).dimensions(x + 8 + step * 2, y + 181, step - 4, 21).build());
    }

    private Text displayName() {
        if (displayPlatform == 0) return Text.literal("本屏：全部");
        return Text.literal("本屏：" + options.stream().filter(p -> p.id == displayPlatform)
                .map(p -> p.name.substring(p.name.lastIndexOf(" · ") + 3)).findFirst().orElse("全部"));
    }

    private Text platformName() {
        if (selected.isEmpty()) return Text.literal("站台  ·  " + automatic);
        if (selected.size() == 1) return Text.literal("单站台  ·  " + options.stream()
                .filter(p -> selected.contains(p.id)).findFirst().orElseThrow().name);
        return Text.literal("共用顺序 · " + selected.size() + " 站台");
    }

    @Override
    public void tick() {
        if (!choosing && !choosingKinds && client != null && client.world != null && client.world.getTime() % 10 == 0) updateRows();
    }

    private void updateRows() {
        var ids = new org.mtr.libraries.it.unimi.dsi.fastutil.longs.LongArrayList();
        for (long id : selected) ids.add(id);
        long now = System.currentTimeMillis() + org.mtr.mod.data.ArrivalsCacheClient.INSTANCE.getMillisOffset();
        departures = DepartureRenderer.departures(board, ids, filter, kinds, now);
        for (int i = 0; i < rows.length; i++) {
            String prefix = new String[]{"先発", "次発", "次々発"}[i] + (hidden[i] ? "  隐藏  " : "  显示  ");
            String detail = i < departures.size() ? DepartureRenderer.summary(departures.get(i)) : "暂无班次";
            if (i < departures.size() && displayPlatform != 0 && departures.get(i).getPlatformId() != displayPlatform) {
                prefix = new String[]{"先発", "次発", "次々発"}[i] + "  其他站台  ";
            }
            rows[i].setMessage(Text.literal(textRenderer.trimToWidth(prefix + detail, rows[i].getWidth() - 12)));
        }
    }

    private void save() {
        var buf = PacketByteBufs.create();
        buf.writeBlockPos(pos);
        buf.writeVarInt(selected.size());
        for (long id : selected) buf.writeLong(id);
        buf.writeLong(displayPlatform);
        buf.writeString(message == null ? "" : message, 120);
        buf.writeBoolean(alternating);
        buf.writeByte(filter);
        buf.writeByte(kinds);
        for (boolean hide : hidden) buf.writeBoolean(hide);
        ClientPlayNetworking.send(BoardSettings.SAVE, buf);
        close();
    }

    @Override
    public void render(DrawContext context, int mouseX, int mouseY, float delta) {
        context.fill(0, 0, width, height, 0xFF10191F);
        if (choosingKinds) {
            context.fill(x, y + 26, x + panelWidth, y + 212, 0xFF18242D);
            context.drawText(textRenderer, "显示种别", x + 8, y + 10, ACCENT, false);
            super.render(context, mouseX, mouseY, delta);
            return;
        }
        if (choosing) {
            context.fill(x, y + 26, x + panelWidth, y + 212, 0xFF18242D);
            context.drawText(textRenderer, platformName(), x + 8, y + 10, ACCENT, false);
            if (options.isEmpty()) context.drawText(textRenderer, "附近没有可选站台", x + 8, y + 70, 0xFFABBDC5, false);
            super.render(context, mouseX, mouseY, delta);
            return;
        }
        int left = panelWidth / 3;
        int content = x + left + 12;
        context.drawText(textRenderer, title, x + 8, y + 10, 0xFFF1F6F7, false);
        context.fill(x, y + 28, x + left, y + 212, 0xFF18242D);
        context.fill(x + left + 4, y + 28, x + panelWidth, y + 212, 0xFF18242D);
        context.drawText(textRenderer, "语言模式", x + 8, y + 129, 0xFF8FA9B4, false);
        context.drawText(textRenderer, "站台选择", content, y + 34, 0xFF8FA9B4, false);
        context.drawText(textRenderer, "首班车提示（留空显示停靠站）", content, y + 69, 0xFF8FA9B4, false);
        context.drawText(textRenderer, selected.size() > 1 ? "共用发车顺序" : "发车顺序",
                content, y + 107, 0xFF8FA9B4, false);
        super.render(context, mouseX, mouseY, delta);
    }

    @Override
    public boolean shouldPause() { return false; }
}
