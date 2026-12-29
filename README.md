# JSDF — Japanese Station Decoration Facilities

![Minecraft](https://img.shields.io/badge/Minecraft-1.20.4-398552) ![Fabric](https://img.shields.io/badge/Fabric-0.20.1-b49a6d) ![MTR](https://img.shields.io/badge/MTR-4.0.5-1464a0) [![MIT](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

[Source code](https://github.com/huangzuan/JSDF) · [Report a bug](https://github.com/huangzuan/JSDF/issues) · [MIT License](LICENSE)

JSDF is an add-on for Minecraft Transit Railway (MTR). It adds Japanese station fixtures, platform gates, a train selector, and passenger information displays. A separate resource pack includes Kintetsu trains.

## Requirements

Minecraft 1.20.4 · Fabric Loader 0.20.1 · MTR 4.0.5 · Fabric API 0.97.3+1.20.4 · Java 17

## Download and installation

This branch targets Minecraft 1.20.4. For Minecraft 1.20.1, use the [Fabric 1.20.1 branch](https://github.com/huangzuan/JSDF/tree/1.20.1fabric).

1. Open [`build/libs/`](build/libs/) and copy the JSDF JAR with the highest build number into your Minecraft instance's `mods/` folder. Remove any older JSDF JARs from that folder.
2. Copy the entire [`train-pack/`](train-pack/) folder into your instance's `resourcepacks/` folder. Enable the Kintetsu pack in the game's Resource Packs menu.

## Features

- Platform gates with five vertically lifting ropes
- Intermediate, end, and wall-mounted posts
- Station fixtures and fixed panels in 16 colors
- Wide platform gates inspired by Kintetsu's Tsuruhashi Station
- A dedicated train selector with 3D previews
- Presets for complete train formations
- LCD and LED destination displays with rotating messages
- A separate Kintetsu train resource pack

## Platform gate layout

Use rope gates along straight platforms. Each intermediate post supports a span on either side. Each end post supports one span. Measure each span from the center of one post to the center of the next.

## Save compatibility

JSDF was originally called MTR Rope Platform Doors. It retains the mod ID and resource namespace `mtr_rope_platform_doors` for compatibility with existing worlds.
