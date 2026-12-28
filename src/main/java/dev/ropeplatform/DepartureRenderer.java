package dev.ropeplatform;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.block.entity.BlockEntityRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;
import org.mtr.core.operation.ArrivalResponse;
import org.mtr.libraries.it.unimi.dsi.fastutil.longs.LongArrayList;
import org.mtr.mod.InitClient;
import org.mtr.mod.data.ArrivalsCacheClient;
import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;

final class DepartureRenderer implements BlockEntityRenderer<DepartureBoard.Entity> {
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm").withZone(ZoneId.systemDefault());
    private static final int WHITE = 0xFFFFFFFF;

    @Override
    public void render(DepartureBoard.Entity board, float delta, MatrixStack matrices,
                       VertexConsumerProvider buffers, int light, int overlay) {
        boolean tracks = board.getCachedState().isOf(RopeDoors.TRACK_BOARD);
        long now = System.currentTimeMillis() + ArrivalsCacheClient.INSTANCE.getMillisOffset();
        var state = board.getCachedState();
        boolean right = state.isOf(RopeDoors.RIGHT_BOARD) || state.isOf(RopeDoors.LIMITED_RIGHT_BOARD)
                || state.isOf(RopeDoors.DOUBLE_RIGHT_BOARD);
        boolean twoSides = state.isOf(RopeDoors.DOUBLE_BOARD) || state.isOf(RopeDoors.DOUBLE_RIGHT_BOARD);
        boolean english = (now / 5000) % 2 == 1;
        var upcoming = departures(board, board.getPlatformIds(), board.filter, board.kinds, now);
        boolean shared = board.displayPlatform == 0 && (board.getPlatformIds().size() > 1 || (!tracks && !upcoming.isEmpty()
                && upcoming.stream().anyMatch(train -> train.getPlatformId() != upcoming.get(0).getPlatformId())));
        for (int side = 0; side < (twoSides ? 2 : 1); side++) {
            matrices.push();
            matrices.translate(.5, .5, .5);
            matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(
                    180 + state.get(DepartureBoard.FACING.data).asRotation() + side * 180));
            if (twoSides) matrices.translate(0, 0, 3.75 / 16);
            if (state.isOf(RopeDoors.WIDE_BOARD)) {
                matrices.translate(-1.125, .35, .19);
                matrices.scale(1.125F / 160, -1.4F / 160, 1F / 160);
                label(matrices, buffers, "発車時刻 Dep.Time", 62, 7, 29, WHITE);
                label(matrices, buffers, "種別 Sort", 92, 7, 25, WHITE);
                label(matrices, buffers, "行先 Destination", 120, 7, 45, WHITE);
                label(matrices, buffers, "両数 Cars", 169, 7, 23, WHITE);
                label(matrices, buffers, "停車駅 Stops", 201, 7, 57, WHITE);
            } else {
                matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(22.5F));
                matrices.translate(-1, .475, .127);
                matrices.scale(1F / 160, -1.9F / 160, 1F / 160);
            }
            if (tracks) matrices.translate(-40, 0, 0);
            else if (right) matrices.translate(-44, 0, 0);
            drawRows(board, matrices, buffers, upcoming, now, english, right, tracks, shared);
            matrices.pop();
        }
    }

    static java.util.List<ArrivalResponse> departures(DepartureBoard.Entity board,
            org.mtr.libraries.it.unimi.dsi.fastutil.longs.LongCollection ids, int filter, int kinds, long now) {
        var nearby = new LongArrayList();
        if (ids.isEmpty()) {
            var station = board.getCachedState().isOf(RopeDoors.TRACK_BOARD) ? InitClient.findStation(board.getPos2()) : null;
            if (station != null) station.savedRails.forEach(p -> nearby.add(p.getId()));
            if (nearby.isEmpty()) InitClient.findClosePlatform(board.getPos2().down(4), 5, p -> nearby.add(p.getId()));
        }
        var platforms = ids.isEmpty() ? nearby : ids;
        return ArrivalsCacheClient.INSTANCE.requestArrivals(platforms).stream()
                .filter(train -> platforms.contains(train.getPlatformId()))
                .filter(train -> train.getDeparture() >= now - 3000)
                .filter(train -> filter == 2 || (filter == 1) == !limitedCode(train).isEmpty())
                .filter(train -> (kinds & kindBit(train)) != 0)
                .sorted(java.util.Comparator.comparingLong(ArrivalResponse::getDeparture)
                        .thenComparingLong(ArrivalResponse::getPlatformId)
                        .thenComparingLong(ArrivalResponse::getRouteId))
                .toList();
    }

    private static boolean isShima(String route) {
        if (route == null) return false;
        String tag = Vc60Board.serviceTag(route);
        if (!tag.isEmpty()) return "lessaveursshima".equals(tag);
        return route.split("\\|", 2)[0].replaceAll("[\\s　]+", "").equalsIgnoreCase("LesSaveurs志摩");
    }

    private static int kindBit(ArrivalResponse train) {
        if (!limitedCode(train).isEmpty()) return 64;
        var line = org.mtr.mod.client.MinecraftClientData.getInstance().simplifiedRouteIdMap.get(train.getRouteId());
        String route = line != null && line.getName() != null && line.getName().contains("||")
                ? line.getName() : train.getRouteName();
        return switch (Vc60Board.serviceCode(route)) {
            case "local", "oneman", "onemanlocal", "onemanshuttle" -> 1;
            case "semi" -> 2;
            case "supsemi" -> 4;
            case "exp" -> 8;
            case "supexp" -> 16;
            case "rapidexp" -> 32;
            default -> 128;
        };
    }

    static String summary(ArrivalResponse train) {
        String route = train.getRouteName();
        if (isShima(route)) return "Les Saveurs 志摩  ·  " + train.getPlatformName();
        String kind = Vc60Board.serviceName(route);
        if (!limitedCode(train).isEmpty()) kind = "特急";
        else if ("kaiun".equals(Vc60Board.serviceTag(route))) kind = "急行 開運号";
        else if ("sakura".equals(Vc60Board.serviceTag(route))) kind = "快速急行 さくら号";
        else if (kind.startsWith("ワンマン")) kind = "普通";
        if (kind.isBlank()) kind = route.split("\\|", 2)[0];
        return TIME.format(Instant.ofEpochMilli(train.getDeparture())) + "  " + kind + "  "
                + train.getDestination().split("\\|", 2)[0] + "  ·  " + train.getPlatformName();
    }

    private static void drawRows(DepartureBoard.Entity board, MatrixStack matrices, VertexConsumerProvider buffers,
                                 java.util.List<ArrivalResponse> upcoming, long now, boolean english, boolean right, boolean tracks, boolean shared) {
        var visible = new java.util.ArrayList<Integer>();
        for (int i = 0; i < upcoming.size(); i++) {
            if (board.displayPlatform != 0 && board.displayPlatform != upcoming.get(i).getPlatformId()) continue;
            if (!board.getHideArrival(i)) visible.add(i);
        }
        if (visible.isEmpty()) return;
        int secondRow = visible.size() < 2 ? -1 : visible.get(1 + (int) ((now / 10000) % (visible.size() - 1)));
        boolean wide = board.getCachedState().isOf(RopeDoors.WIDE_BOARD);
        boolean warning = false;
        int row = 0;
        for (int index : visible) {
            boolean firstRow = index == visible.get(0);
            if (wide && row == 3) break;
            if (!wide && !firstRow && index != secondRow) continue;
            ArrivalResponse train = upcoming.get(index);
            int y = wide ? 20 + 19 * row++ : firstRow ? 20 : 58;
            if (firstRow) {
                if (!tracks && !shared) {
                    matrices.push();
                    if (right) matrices.translate(300, 0, 0);
                    label(matrices, buffers, train.getPlatformName(), 13, 13, 44, 0xFF174493);
                    matrices.pop();
                }
                warning = train.getArrival() - now <= 15000 && train.getDeparture() >= now - 3000;

            }
            if (wide) {
                matrices.push();
                matrices.translate(21, 0, 0);
                matrices.scale(.57F, 1, 1);
            }
            var line = org.mtr.mod.client.MinecraftClientData.getInstance().simplifiedRouteIdMap.get(train.getRouteId());
            String route = train.getRouteName();
            String last = null;
            if (line != null) {
                if (line.getName() != null && line.getName().contains("||")) route = line.getName();
                var stops = line.getPlatforms();
                if (line.getCircularState() == org.mtr.core.data.Route.CircularState.NONE && !stops.isEmpty()) {
                    last = stops.get(stops.size() - 1).getStationName();
                }
            }
            boolean shima = isShima(route);
            String code = limitedCode(train);
            boolean limited = !code.isEmpty();
            if (!limited) {
                code = Vc60Board.serviceCode(route);
                if (code.isEmpty()) {
                    code = switch (route.split("\\|", 2)[0].strip()) {
                        case "貸切", "贷切" -> "charter";
                        case "試運転", "试运行" -> "test";
                        case "回送" -> "not";
                        default -> "";
                    };
                }
            }
            String tag = Vc60Board.serviceTag(route);
            if ("kaiun".equals(tag) || "sakura".equals(tag)) code = tag;
            if ("oneman".equals(code) || "onemanlocal".equals(code) || "onemanshuttle".equals(code)) {
                code = "local";
            }
            boolean special = "charter".equals(code) || "test".equals(code);
            String destination = Vc60Board.terminal(true, last, train.getDestination());
            boolean outOfService = "not".equals(code) || (!special && "回送".equals(destination.split("\\|", 2)[0]));
            String boardingNotice = english ? "No boarding" : "ご乗車できません";
            if (outOfService) destination = "回送|Not in service";
            if (special) destination = "";
            String reservation = "ご予約の方のみご乗車いただけます";
            if (firstRow) {
                String message = board.getMessage(0);
                if (shima) {
                    message = reservation;
                } else if (outOfService || special) {
                    message = boardingNotice;
                } else if ("local".equals(code)) {
                    message = "各駅に止まります";
                } else if (message == null || message.isBlank()) {
                    message = stops(line, train, now);
                }
                if (wide) {
                    matrices.pop();
                    wideStops(matrices, buffers, message, 13);
                    matrices.push();
                    matrices.translate(21, 0, 0);
                    matrices.scale(.57F, 1, 1);
                } else {
                    label(matrices, buffers, message, 76, 34, 228, WHITE);
                }
            }
            String service = "local".equals(code) ? "普通" : Vc60Board.serviceName(route);
            String serviceEn = "local".equals(code) ? "LOCAL" : Vc60Board.serviceName(route, true);
            if (special) {
                service = "charter".equals(code) ? "貸切" : "試運転";
                serviceEn = "charter".equals(code) ? "Charter" : "Test Run";
            }
            if ("kaiun".equals(code)) {
                service = "急行 開運号";
                serviceEn = "Express";
            } else if ("sakura".equals(code)) {
                service = "快速急行 さくら号";
                serviceEn = "Rapid Exp.";
            }
            if ("semi".equals(code)) serviceEn = "Semi-exp.";
            int color = special ? 0x31343A : "local".equals(code) ? 0x1966DA : Vc60Board.serviceColor(route);
            if ("kaiun".equals(code)) color = 0xFF7F00;
            if ("rapidexp".equals(code) || "sakura".equals(code)) color = 0xFF0000;
            if (service.isEmpty()) {
                service = route.split("\\|", 2)[0];
                color = train.getRouteColor();
            }
            int orderColor = index == 0 ? 0xFFFF3434 : index == 1 ? 0xFF38D65A : WHITE;
            String order = index > 2 ? "" : index == 2 ? (english ? "3rd" : "次々発") : english ? (index == 0 ? "1st" : "2nd") : (index == 0 ? "先 発" : "次 発");
            if (shima) {
                if (!tracks) label(matrices, buffers, order, 75, y - 5, 35, orderColor);
                image(matrices, buffers, SHIMA_NAME, 113, y - 8, 249, y + 7);
                label(matrices, buffers, train.getCarCount() + "両", 255, y - 6, 47, WHITE);
            } else {
                label(matrices, buffers, TIME.format(Instant.ofEpochMilli(train.getDeparture())), 75,
                        tracks || index > 2 ? y - 6 : y + 1, 35, WHITE);
                if (!tracks) label(matrices, buffers, order, 75, y - 8, 35, orderColor);
                String source = last == null || last.isBlank() ? train.getDestination() : last;
                String number = outOfService || special ? "" : Vc60Board.displayNumber(source, train.getRouteNumber(), route);
                int nameWidth = number.isEmpty() ? 92 : 73;
                if (!number.isEmpty()) {
                    int routeBackground = 0xFF000000 | train.getRouteColor();
                    label(matrices, buffers, number, 233, y - 3, 17, WHITE, routeBackground);
                }
                String[] names = destination.split("\\|", 2);
                String nameEn = names.length > 1 ? names[1] : "";
                if (nameEn.isBlank() && "大和朝倉".equals(names[0])) nameEn = "Yamato-Asakura";
                net.minecraft.client.render.RenderLayer image;
                if (board.alternating) {
                    String station = english && !nameEn.isBlank() ? nameEn : names[0];
                    image = limited ? LIMITED_IMAGES.get(code + (english ? "_en" : "_jp"))
                            : (english ? ENGLISH_IMAGES : JAPANESE_IMAGES).get(code);
                    label(matrices, buffers, station, 158, y - 6, nameWidth, WHITE);
                } else {
                    image = limited ? LIMITED_IMAGES.get(code + "_both") : BILINGUAL_IMAGES.get(code);
                    if (!outOfService && image == null) {
                        label(matrices, buffers, service, 115, y - 6, 40, WHITE, 0xFF000000 | color);
                        label(matrices, buffers, serviceEn, 115, y + 4, 40, WHITE, 0xFF000000 | color);
                    }
                    label(matrices, buffers, names[0], 158, y - 8, nameWidth, WHITE);
                    label(matrices, buffers, nameEn, 158, y + 5, nameWidth, WHITE);
                }
                if (!outOfService && image != null) {
                    serviceImage(matrices, buffers, y, image);
                } else if (!outOfService && board.alternating) {
                    String kind = english && !serviceEn.isBlank() ? serviceEn : service;
                    label(matrices, buffers, kind, 115, y - 3, 40, WHITE, 0xFF000000 | color);
                }
                int cars = train.getCarCount();
                String count = cars + (english ? (cars == 1 ? " car" : " cars") : "両");
                if (!outOfService && !special) label(matrices, buffers, count, 255, y - 6, 47, WHITE);
            }
            if (wide) matrices.pop();
            if (shared && !tracks) {
                matrices.push();
                matrices.translate(right ? 309 : 16, 0, 0);
                image(matrices, buffers, TRACK_NUMBER, 0, y - 9, 20, y + 11);
                label(matrices, buffers, train.getPlatformName(), 1, y - 6, 18, 0xFF000080);
                matrices.pop();
            }
            if (tracks) {
                var plate = board.alternating ? (english ? TRACK_EN : TRACK_JP) : TRACK_NUMBER;
                image(matrices, buffers, plate, 322, y - 9, 336, y + 10);
                label(matrices, buffers, train.getPlatformName(), 323, board.alternating ? y - 1 : y - 6, 12, 0xFF000080);
            }
            if (wide) {
                if (!firstRow && !(warning && row == 3)) {
                    String message = shima ? reservation : outOfService || special ? boardingNotice : "local".equals(code) ? "各駅に止まります" : stops(line, train, now);
                    wideStops(matrices, buffers, message, y - 7);
                }
                if (warning && firstRow) label(matrices, buffers, "電車にご注意ください", 200, 54, 103, 0xFFFF3434);
            } else if (warning) {
                label(matrices, buffers, "電車にご注意ください", 76, 54, 228, 0xFFFF3434);
                break;
            } else if (shima && !firstRow) {
                label(matrices, buffers, reservation, 76, 72, 228, WHITE);
            }
        }
    }

    private static final java.util.Set<String> LIMITED_CODES = java.util.Set.of(
            "ltdexp", "hinotori", "aoniyoshi", "urbanliner", "shimakaze", "sakuraliner", "iseshimaliner", "bluesymphony");

    private static String limitedCode(ArrivalResponse train) {
        var line = org.mtr.mod.client.MinecraftClientData.getInstance().simplifiedRouteIdMap.get(train.getRouteId());
        String route = line == null ? null : line.getName();
        if (route == null || !route.contains("||")) route = train.getRouteName();
        if (route == null) return "";
        String tag = Vc60Board.serviceTag(route);
        if (!tag.isEmpty()) return LIMITED_CODES.contains(tag) ? tag : "";
        String name = route.split("\\|", 2)[0].strip();
        if (name.contains("ひのとり")) return "hinotori";
        if (name.contains("あをによし")) return "aoniyoshi";
        if (name.contains("青の交響曲")) return "bluesymphony";
        return name.startsWith("特急") || name.equalsIgnoreCase("Ltd. Exp.")
                || name.equalsIgnoreCase("Limited Express") ? "ltdexp" : "";
    }

    private static final java.util.Map<String, net.minecraft.client.render.RenderLayer> LIMITED_IMAGES = limitedImages();

    private static java.util.Map<String, net.minecraft.client.render.RenderLayer> limitedImages() {
        var images = new java.util.HashMap<String, net.minecraft.client.render.RenderLayer>();
        for (String code : LIMITED_CODES) {
            images.put(code + "_jp", artwork(code + "_jp"));
            boolean japaneseOnly = code.equals("hinotori") || code.equals("aoniyoshi");
            images.put(code + "_en", artwork((japaneseOnly ? "ltdexp" : code) + "_en"));
            images.put(code + "_both", artwork((japaneseOnly || code.equals("bluesymphony") ? "ltdexp" : code) + "_both"));
        }
        return java.util.Map.copyOf(images);
    }

    private static final float WIDE_STOP_HEIGHT = 3.6F;
    private static final int WIDE_STOP_WIDTH = 103;

    private static void wideStops(MatrixStack matrices, VertexConsumerProvider buffers, String message, int top) {
        if (message == null || message.isBlank()) return;
        String[] stations = message.replaceFirst("^停車駅  ", "").split("・");
        var font = MinecraftClient.getInstance().textRenderer;
        String line = "";
        boolean wrapped = false;
        for (String station : stations) {
            String next = line.isEmpty() ? station : line + "・" + station;
            if (!wrapped && !line.isEmpty() && font.getWidth(next) * WIDE_STOP_HEIGHT > WIDE_STOP_WIDTH * 9) {
                label(matrices, buffers, line, 200, top, WIDE_STOP_WIDTH, WHITE);
                top += 5;
                wrapped = true;
                line = station;
            } else {
                line = next;
            }
        }
        label(matrices, buffers, line, 200, top, WIDE_STOP_WIDTH, WHITE);
    }

    private static String stops(org.mtr.core.data.SimplifiedRoute line, ArrivalResponse train, long now) {
        if (line == null || train.getIsTerminating()) return "";
        var platforms = line.getPlatforms();
        int current = line.getPlatformIndex(train.getPlatformId());
        if (current < 0 || current + 1 >= platforms.size()) return "";
        int count = platforms.size() - current - 1;
        int pages = (count + 3) / 4;
        int start = current + 1 + 4 * (int) ((now / 5000) % pages);
        var names = new java.util.StringJoiner("・", "停車駅  ", "");
        for (int i = start; i < Math.min(start + 4, platforms.size()); i++) {
            names.add(platforms.get(i).getStationName().split("\\|", 2)[0]);
        }
        return names.toString();
    }

    private static final java.util.Map<String, net.minecraft.client.render.RenderLayer> BILINGUAL_IMAGES =
            java.util.Map.of("local", artwork("local_both"), "semi", artwork("semi_both"),
                    "supsemi", artwork("supsemi_both"), "exp", artwork("exp_both"),
                    "kaiun", artwork("kaiun_both"), "supexp", artwork("supexp_both"),
                    "rapidexp", artwork("rapidexp_both"), "sakura", artwork("sakura_both"));

    private static final java.util.Map<String, net.minecraft.client.render.RenderLayer> JAPANESE_IMAGES =
            java.util.Map.of("local", artwork("local_jp"), "semi", artwork("semi_jp"),
                    "supsemi", artwork("supsemi_jp"), "exp", artwork("exp_jp"),
                    "kaiun", artwork("kaiun_jp"), "supexp", artwork("supexp_jp"),
                    "rapidexp", artwork("rapidexp_jp"), "sakura", artwork("sakura_jp"),
                    "charter", artwork("charter_jp"), "test", artwork("test_jp"));

    private static final java.util.Map<String, net.minecraft.client.render.RenderLayer> ENGLISH_IMAGES =
            java.util.Map.of("local", artwork("local_en"), "semi", artwork("semi_en"), "supsemi", artwork("supsemi_en"),
                    "exp", artwork("exp_en"), "kaiun", artwork("exp_en"),
                    "supexp", artwork("supexp_en"),
                    "rapidexp", artwork("rapidexp_en"), "sakura", artwork("rapidexp_en"));

    private static net.minecraft.client.render.RenderLayer artwork(String name) {
        return net.minecraft.client.render.RenderLayer.getText(RopeDoors.id("textures/board/" + name + ".png"));
    }

    private static void serviceImage(MatrixStack matrices, VertexConsumerProvider buffers, int y,
                                     net.minecraft.client.render.RenderLayer layer) {
        image(matrices, buffers, layer, 114, y - 6, 156, y + 5);
    }

    private static final net.minecraft.client.render.RenderLayer SHIMA_NAME = artwork("lessaveursshima");

    private static final net.minecraft.client.render.RenderLayer TRACK_NUMBER = artwork("track_number");
    private static final net.minecraft.client.render.RenderLayer TRACK_EN = artwork("track_en");
    private static final net.minecraft.client.render.RenderLayer TRACK_JP = artwork("track_jp");

    private static void image(MatrixStack matrices, VertexConsumerProvider buffers,
                              net.minecraft.client.render.RenderLayer layer, int left, int top, int right, int bottom) {
        var vertices = buffers.getBuffer(layer);
        var matrix = matrices.peek().getPositionMatrix();
        vertices.vertex(matrix, left, top, 0).color(WHITE).texture(0, 0).light(0xF000F0).next();
        vertices.vertex(matrix, left, bottom, 0).color(WHITE).texture(0, 1).light(0xF000F0).next();
        vertices.vertex(matrix, right, bottom, 0).color(WHITE).texture(1, 1).light(0xF000F0).next();
        vertices.vertex(matrix, right, top, 0).color(WHITE).texture(1, 0).light(0xF000F0).next();
    }

    private static void label(MatrixStack matrices, VertexConsumerProvider buffers, String text,
                              int x, int y, int width, int color) {
        label(matrices, buffers, text, x, y, width, color, 0);
    }

    private static void label(MatrixStack matrices, VertexConsumerProvider buffers, String text,
                              int x, int y, int width, int color, int background) {
        if (text == null || text.isBlank()) return;
        var font = MinecraftClient.getInstance().textRenderer;
        matrices.push();
        matrices.translate(x, y, x == 323 || x == 1 ? .1 : 0);
        float height = x == 13 ? 24 : y == 24 || y == 43 || y == 62 ? 6
                : x == 75 && (y == 12 || y == 50 || y == 31) ? 7 : x == 75 || y == 54 ? 10 : 9;
        if (x == 158) {
            height = y == 14 || y == 52 || y == 33 ? 16 : y == 12 || y == 50 || y == 31 ? 12 : 7;
        }
        if (x == 233) height = 9;
        if (x == 255) height = 15;
        if (y == 7) height = 4;
        if (x == 200) height = y == 54 ? 10 : WIDE_STOP_HEIGHT;
        if (x == 75 && height == 10) height = 12;
        if (x == 1) height = 14;
        if (x == 323) height = y == 19 || y == 57 ? 10 : 13;
        if ((x == 200 && y == 54) || x == 13 || x == 75 || x == 158 || x == 233 || x == 255 || x == 323 || x == 1) matrices.translate((width - Math.min(width, font.getWidth(text) * height / 9)) / 2, 0, 0);
        matrices.scale(Math.min(height / 9, (float) width / font.getWidth(text)), height / 9, 1);
        font.draw(text, 0, 0, color, false, matrices.peek().getPositionMatrix(), buffers,
                TextRenderer.TextLayerType.NORMAL, background, 0xF000F0);
        matrices.pop();
    }
}
