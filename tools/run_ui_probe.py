"""Run an isolated client UI regression using the existing local installation.

The supplied launcher script is read only for dependency paths. Account and
authentication arguments are replaced by an offline test identity.
"""
import argparse
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import zipfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('launch_script', type=Path)
parser.add_argument('--fangsu', action='store_true')
args = parser.parse_args()
original = shlex.split(args.launch_script.read_text())
cp_index = next(i for i, word in enumerate(original) if word in ('-cp', '-classpath'))
classpath = original[cp_index + 1]
native_option = next(word for word in original if word.startswith('-Djava.library.path='))
game = Path(native_option.split('=', 1)[1]).parent
test = root / 'run/ui-selector-no-fangsu'
if args.fangsu:
    test = root / 'run/ui-selector-with-fangsu'
    test.mkdir(parents=True, exist_ok=True)
test.mkdir(parents=True, exist_ok=True)
shutil.copyfile(root / 'src/uiTest/resources/probe-options.txt', test / 'options.txt')
mods = test / 'mods'
mods.mkdir(parents=True, exist_ok=True)
needed = {'mtr', 'fabric-api'}
if args.fangsu:
    needed.update({'fangsu', 'architectury', 'jsblock'})
for source in (game / 'mods').glob('*.jar'):
    with zipfile.ZipFile(source) as archive:
        if 'fabric.mod.json' not in archive.namelist():
            continue
        mod_id = json.loads(archive.read('fabric.mod.json'))['id']
    if mod_id in needed:
        shutil.copyfile(source, mods / source.name)
        needed.remove(mod_id)
assert not needed, needed
shutil.copyfile(root / 'build/staging/rope-platform-doors-staging.jar', mods / 'rope-selector.jar')
shutil.copyfile(root / 'build/staging/rope-ui-probe.jar', mods / 'rope-ui-probe.jar')
(test / 'resourcepacks').mkdir(exist_ok=True)
shutil.copyfile(root / 'build/resourcepacks/Kintetsu_Trains_MTR4.zip',
                test / 'resourcepacks/Kintetsu_Trains_MTR4.zip')
for pack in ('JRW-207-1000_MTR4.zip', 'Hankyu_1000_Series_V1.0.zip'):
    source = next(folder / pack for folder in (game / 'resourcepacks', game / 'global_packs/required_resources')
                  if (folder / pack).exists())
    shutil.copyfile(source, test / 'resourcepacks' / pack)
assets = original[original.index('--assetsDir') + 1]
asset_index = original[original.index('--assetIndex') + 1]
java = '/Library/Java/JavaVirtualMachines/zulu-17.jre/Contents/Home/bin/java'
command = [java, '-XstartOnFirstThread', '-Xmx1800M', '-Xms256M', native_option,
           '-Dorg.lwjgl.system.SharedLibraryExtractPath=' + native_option.split('=', 1)[1],
           '-cp', classpath, 'net.fabricmc.loader.impl.launch.knot.KnotClient',
           '--gameDir', str(test), '--assetsDir', assets, '--assetIndex', asset_index,
           '--version', '1.20.4', '--username', 'UIProbe', '--accessToken', '0',
           '--uuid', '00000000-0000-0000-0000-000000000001', '--userType', 'legacy',
           '--width', '1280', '--height', '720']
log = root / '.deps' / ('ui-probe-with-fangsu.log' if args.fangsu else 'ui-probe-no-fangsu.log')
with log.open('w') as output:
    result = subprocess.run(command, cwd=test, stdout=output, stderr=subprocess.STDOUT)
text = log.read_text()
print(text[-7000:])
assert result.returncode == 0 and 'UI_PROBE_PASS' in text and 'UI_PROBE_FAILED' not in text, log
print('PASS', log)
