set -eu
cp build/staging/rope-door-tests.jar run/release-smoke/mods/
cd run/release-smoke
/Library/Java/JavaVirtualMachines/zulu-17.jre/Contents/Home/bin/java -Xmx1536M -XX:ActiveProcessorCount=4 -Dfabric-api.gametest -jar fabric-server-launch.jar nogui
