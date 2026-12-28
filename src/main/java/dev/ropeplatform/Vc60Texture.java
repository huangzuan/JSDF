package dev.ropeplatform;

import java.util.LinkedHashMap;
import java.util.WeakHashMap;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import org.mtr.mapping.holder.Identifier;
import org.mtr.mod.data.VehicleExtension;

public final class Vc60Texture {
    private record Key(String route,String dest,boolean side,int page){}
    private record Rollsign(String route, String destination) {}
    private record RollMotion(Rollsign current, java.util.List<Rollsign> frames, long started) {}
    private record RollFrame(Rollsign previous, Rollsign current, int offset) {}
    private static final long ROLL_FRAME_DURATION = 420_000_000L;
    private static final int ROLL_STEPS = 16;
    private static final WeakHashMap<net.minecraft.client.world.ClientWorld, LinkedHashMap<Long, RollMotion>> ROLL_MOTIONS = new WeakHashMap<>();
    private static final LinkedHashMap<RollFrame, Entry> ROLL_FRAMES = new LinkedHashMap<>(32, .75f, true);
    private record Entry(net.minecraft.util.Identifier id,Identifier mapped,NativeImageBackedTexture texture){}
    private static final LinkedHashMap<Key,Entry> CACHE=new LinkedHashMap<>(32,.75f,true);
    private record StationKey(String route,String dest,String next,java.util.List<String> stops,boolean top,boolean alternate,int language){}
    private static final LinkedHashMap<StationKey,Entry> LCD=new LinkedHashMap<>(32,.75f,true);
    private static int serial;
    private record DirectionFrame(String previous, String target, int offset) {}
    private static final LinkedHashMap<DirectionFrame, Entry> DIRECTION_FRAMES = new LinkedHashMap<>(32, .75f, true);

    static void clearDirectionFrames() {
        var manager = MinecraftClient.getInstance().getTextureManager();
        DIRECTION_FRAMES.values().forEach(entry -> manager.destroyTexture(entry.id));
        DIRECTION_FRAMES.clear();
    }

    static Identifier directionFrame(String previous, java.awt.image.BufferedImage before,
                                     String target, java.awt.image.BufferedImage after, int offset) {
        var key = offset == 0 ? new DirectionFrame(previous, previous, 0) : new DirectionFrame(previous, target, offset);
        Entry hit = DIRECTION_FRAMES.get(key);
        if (hit != null) return hit.mapped;
        Entry entry = upload(Vc60Board.scrollRollsign(before, after, offset));
        DIRECTION_FRAMES.put(key, entry);
        trim(DIRECTION_FRAMES);
        return entry.mapped;
    }

    public static Identifier customDirection(VehicleExtension vehicle, String key) {
        int slash = key.indexOf('/');
        if (slash < 0) return null;
        String mode = key.substring(DirectionSigns.PREFIX.length(), slash);
        return get(vehicle, mode.endsWith("_side"), mode.startsWith("roll_"), key.substring(slash + 1));
    }

    public static Identifier stations(VehicleExtension vehicle,boolean top) {
        var d=vehicle.vehicleExtraData;
        boolean current=d.getThisRouteId()!=0, nextRoute=d.getNextRouteId()!=0;
        long id=current?d.getThisRouteId():nextRoute?d.getNextRouteId():d.getPreviousRouteId();
        var line=org.mtr.mod.client.MinecraftClientData.getInstance().simplifiedRouteIdMap.get(id);
        boolean running=vehicle.getIsOnRoute();
        String dest=current?d.getThisRouteDestination():nextRoute?d.getNextRouteDestination():d.getPreviousRouteDestination();
        String next=d.getNextStationName();
        if(next==null || next.isBlank())next=d.getThisStationName();
        String route=current?d.getThisRouteName():nextRoute?d.getNextRouteName():d.getPreviousRouteName();
        if(line!=null && line.getName()!=null && line.getName().contains("||"))route=line.getName();
        var names=new java.util.ArrayList<String>(9);
        long cycle=System.currentTimeMillis()/5000;
        if(running && line!=null && !line.getPlatforms().isEmpty()){
            var platforms=line.getPlatforms();
            if(line.getCircularState()==org.mtr.core.data.Route.CircularState.NONE)
                dest=platforms.get(platforms.size()-1).getStationName();
            if(!top){
                int first=line.getPlatformIndex(d.getNextPlatformId());
                if(first>=0 && first<platforms.size()){
                    int pages=(platforms.size()-first+8)/9;
                    int start=first+9*(int)((cycle/2)%pages);
                    for(int i=start;i<Math.min(start+9,platforms.size());i++)
                        names.add(platforms.get(i).getStationName());
                }
            }
        }
        if(!running)next="—";
        if(!top && running && names.isEmpty() && next!=null && !next.isBlank())names.add(next);
        var key=new StationKey(top?route:"",top?Vc60Board.terminal(running,null,dest):"",
                next==null?"":next,names,top,!top && cycle%2==1,(int)(cycle % 5));
        var manager=MinecraftClient.getInstance().getTextureManager();
        var hit=LCD.get(key);
        if(hit!=null && manager.getOrDefault(hit.id,null)==hit.texture)return hit.mapped;
        var entry=upload(LcdStations.draw(key.route,key.dest,key.next,key.stops,top,key.alternate,key.language));
        LCD.put(key,entry);
        trim(LCD);
        return entry.mapped;
    }

    public static Identifier get(VehicleExtension vehicle,boolean side) {
        return get(vehicle, side, false);
    }

    public static Identifier get(VehicleExtension vehicle,boolean side,boolean rollsign) {
        return get(vehicle, side, rollsign, null);
    }

    private static Identifier get(VehicleExtension vehicle, boolean side, boolean rollsign, String panels) {
        var d=vehicle.vehicleExtraData;
        var clientData = org.mtr.mod.client.MinecraftClientData.getInstance();
        boolean running = vehicle.getIsOnRoute();
        boolean leavingDepot = running && vehicle.closeToDepot();
        boolean current=d.getThisRouteId()!=0, next=d.getNextRouteId()!=0;
        String dest=current?d.getThisRouteDestination():next?d.getNextRouteDestination():leavingDepot?"":d.getPreviousRouteDestination();
        String route=current?d.getThisRouteName():next?d.getNextRouteName():leavingDepot?"":d.getPreviousRouteName();
        long routeId=current?d.getThisRouteId():next?d.getNextRouteId():leavingDepot?0:d.getPreviousRouteId();
        if (leavingDepot && routeId == 0) {
            // The siding-to-first-stop path starts before the normal route/platform
            // fields are necessarily populated. A depot runs its configured route sequence in order.
            var depot = clientData.depotIdMap.get(d.getDepotId());
            if (depot != null && !depot.getRouteIds().isEmpty()) {
                long firstId = depot.getRouteIds().getLong(0);
                var first = clientData.simplifiedRouteIdMap.get(firstId);
                if (first != null && !first.getPlatforms().isEmpty()) {
                    routeId = firstId;
                    route = first.getName();
                    var fullRoute = clientData.routeIdMap.get(firstId);
                    dest = fullRoute == null ? first.getPlatforms().get(first.getPlatforms().size()-1).getStationName()
                            : fullRoute.getDestination(0);
                }
            }
        }
        var line=clientData.simplifiedRouteIdMap.get(routeId);
        String last=null;
        if(line!=null) {
            if(line.getName()!=null && line.getName().contains("||"))route=line.getName();
            var stops=line.getPlatforms();
            if(line.getCircularState()==org.mtr.core.data.Route.CircularState.NONE && !stops.isEmpty()) {
                last=stops.get(stops.size()-1).getStationName();
            }
        }
        var activeRoute = clientData.routeIdMap.get(routeId);
        dest = rollsign ? Vc60Board.terminal(running && routeId != 0, last, dest)
                : Vc60Board.ledTerminal(running && routeId != 0, last, dest,
                        activeRoute == null ? null : activeRoute.getRouteNumber(), route);
        if (rollsign && vehicle.getIsOnRoute() && last != null
                && "onemanshuttle".equals(Vc60Board.serviceCode(route)) && line.getPlatforms().size() > 1) {
            var stops = line.getPlatforms();
            String[] first = Vc60Board.terminal(true, stops.get(0).getStationName(), null).split("\\|", -1);
            String[] end = dest.split("\\|", -1);
            if (!first[0].equals(end[0])) {
                String names = first[0] + " ↔ " + end[0];
                if (first.length > 1 && end.length > 1 && !first[1].isBlank() && !end[1].isBlank()) {
                    names += "|" + first[1] + "  " + end[1];
                }
                dest = names;
            }
        }
        if(!running || routeId == 0)route="";
        if (panels != null) {
            String service = Vc60Board.trainServiceTag(route);
            if (dest.equals("回送")) service = "not";
            Identifier texture = DirectionSigns.select(vehicle, panels, service, route, dest, side, rollsign);
            if (texture != null) return texture;
        }
        if (rollsign) return rollsign(vehicle, route, dest);
        int page = 0;
        String service = Vc60Board.serviceCode(route);
        boolean rapidExpress = "rapidexp".equals(service);
        if ("charter".equals(service) || "test".equals(service)
                || "not".equals(service) || "回送".equals(dest)) {
            page = (int)(System.currentTimeMillis() / 5000 % 2);
        } else if ((side || rapidExpress) && dest.indexOf('|') > 0) {
            String[] names = Vc60Board.terminal(true, dest, null).split("\\|", 4);
            if (names.length == 1) names = new String[]{names[0], ""};
            boolean english = !names[1].isBlank();
            boolean chinese = side && rapidExpress
                    && names.length > 2 && !names[2].isBlank() && !names[0].strip().equals(names[2].strip());
            int slot = (int)(System.currentTimeMillis() / 5000 % (1 + (english ? 1 : 0) + (chinese ? 1 : 0)));
            if (slot > 0) page = english && slot == 1 ? 1 : 2;
        }
        Key key=new Key(route==null?"":route,dest,side,page);
        var manager=MinecraftClient.getInstance().getTextureManager();
        Entry hit=CACHE.get(key);
        if(hit!=null && manager.getOrDefault(hit.id,null)==hit.texture)return hit.mapped;
        var board=Vc60Board.draw(key.route,dest,side,page);
        Entry result=upload(board);
        CACHE.put(key,result);
        trim(CACHE);
        return result.mapped;
    }

    private static Identifier rollsign(VehicleExtension vehicle, String route, String destination) {
        String code = Vc60Board.serviceCode(route);
        Rollsign target = switch (code) {
            case "not" -> new Rollsign("", "回送");
            case "test", "charter" -> new Rollsign("||{\"" + code + "\"}", "");
            default -> destination.equals("回送") ? new Rollsign("", "回送")
                    : new Rollsign(code.isEmpty() ? "" : "||{\"" + code + "\"}", destination);
        };

        var motions = ROLL_MOTIONS.computeIfAbsent(MinecraftClient.getInstance().world,
                world -> new LinkedHashMap<>(32, .75f, true));
        long id = vehicle.getId();
        long now = System.nanoTime();
        RollMotion motion = motions.get(id);
        if (motion == null || !motion.current.equals(target)) {
            Rollsign previous = motion == null
                    ? (vehicle.closeToDepot() ? new Rollsign("", "回送") : target)
                    : motion.current;
            motion = new RollMotion(target, rollFrames(previous, target), now);
            motions.put(id, motion);
            if (motions.size() > 256) {
                var iterator = motions.keySet().iterator();
                iterator.next();
                iterator.remove();
            }
        }

        long elapsed = now - motion.started;
        RollFrame frame;
        long panel = elapsed / ROLL_FRAME_DURATION;
        if (panel >= motion.frames.size() - 1) {
            frame = new RollFrame(target, target, 0);
        } else {
            int step = (int)(elapsed % ROLL_FRAME_DURATION * ROLL_STEPS / ROLL_FRAME_DURATION);
            Rollsign visible = motion.frames.get((int) panel);
            Rollsign entering = motion.frames.get((int) panel + 1);
            int offset = 144 * step / ROLL_STEPS;
            frame = new RollFrame(visible, offset == 0 ? visible : entering, offset);
        }
        var manager = MinecraftClient.getInstance().getTextureManager();
        Entry hit = ROLL_FRAMES.get(frame);
        if (hit != null && manager.getOrDefault(hit.id, null) == hit.texture) return hit.mapped;
        var first = Vc60Board.drawRollsign(frame.previous.route, frame.previous.destination);
        var image = frame.offset == 0 ? first : Vc60Board.scrollRollsign(first,
                Vc60Board.drawRollsign(frame.current.route, frame.current.destination), frame.offset);
        Entry result = upload(image);
        ROLL_FRAMES.put(frame, result);
        trim(ROLL_FRAMES);
        return result.mapped;
    }

    private static java.util.List<Rollsign> rollFrames(Rollsign previous, Rollsign target) {
        if (previous.equals(target)) return java.util.List.of(target);
        var candidates = new java.util.ArrayList<Rollsign>();
        var routes = org.mtr.mod.client.MinecraftClientData.getInstance().simplifiedRouteIdMap.values();
        for (var line : routes) {
            var stops = line.getPlatforms();
            if (stops.isEmpty()) continue;
            String name = stops.get(stops.size() - 1).getStationName();
            if (name == null || name.isBlank()) continue;
            String code = Vc60Board.serviceCode(line.getName());
            candidates.add(new Rollsign(code.isEmpty() ? "" : "||{\"" + code + "\"}",
                    Vc60Board.terminal(true, name, "")));
        }
        var random = java.util.concurrent.ThreadLocalRandom.current();
        int panels = 1 + random.nextInt(Math.max(1, candidates.size()));
        java.util.Collections.shuffle(candidates, random);
        var frames = new java.util.ArrayList<Rollsign>();
        frames.add(previous);
        for (var candidate : candidates) {
            if (frames.size() >= panels) break;
            if (!candidate.equals(target) && !candidate.equals(frames.get(frames.size() - 1))) {
                frames.add(candidate);
            }
        }
        while (frames.size() < panels) {
            var blank = new Rollsign("", "");
            frames.add(blank.equals(frames.get(frames.size() - 1)) ? previous : blank);
        }
        frames.add(target);
        return frames;
    }

    private static Entry upload(java.awt.image.BufferedImage board) {
        var manager=MinecraftClient.getInstance().getTextureManager();
        NativeImage pixels=new NativeImage(board.getWidth(),board.getHeight(),false);
        for(int y=0;y<board.getHeight();y++)for(int x=0;x<board.getWidth();x++){
            int c=board.getRGB(x,y);
            pixels.setColor(x,y,0xFF000000|(c&255)<<16|(c&0xFF00)|((c>>16)&255));
        }
        var texture=new NativeImageBackedTexture(pixels);
        String path="dynamic/vc60_"+serial++;
        var id=new net.minecraft.util.Identifier("mtr_rope_platform_doors",path);
        manager.registerTexture(id,texture);
        return new Entry(id,new Identifier("mtr_rope_platform_doors",path),texture);
    }
    private static void trim(LinkedHashMap<?,Entry> cache) {
        if(cache.size()>64){
            var it=cache.values().iterator();
            var oldest=it.next();it.remove();
            MinecraftClient.getInstance().getTextureManager().destroyTexture(oldest.id);
        }
    }
}
