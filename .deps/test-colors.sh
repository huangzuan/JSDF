set -e
export JAVA_HOME=/Library/Java/JavaVirtualMachines/zulu-25.jdk/Contents/Home
./gradlew gameTestClasses > .deps/colors-compile.log 2>&1
./gradlew remapGameTestJar > .deps/colors-remap.log 2>&1
./gradlew remapJar > .deps/colors-stage.log 2>&1
if test -f run/release-smoke/mods/MTR_Rope_Platform_Doors_0.0.0alpha_Build000006.jar; then
 mv run/release-smoke/mods/*Build000006.jar .deps/previous-test6.jar
fi
cp build/staging/rope-platform-doors-staging.jar run/release-smoke/mods/
sh .deps/run-check.sh > .deps/colors-test.log 2>&1
