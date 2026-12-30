#!/bin/bash
# Sets up a Linux computer (such as a cloud session of a Claude Project) to build and test the map:
#   bash game/cloud_setup.sh <folder with the uploaded files> && . ~/aiur/env.sh
# The files: aiur-psi-linux.tar.gz (psi, the game test tool, and the map's terrain) and aiur-sc1161-1.zip to -4.zip (the game files of StarCraft 1.16.1).
# They are private uploads: never commit them. stardraft-cli comes from StarDraft's release page. Needs glibc 2.38 (Ubuntu 24.04).
set -e
here=$(cd "$(dirname "$0")" && pwd)
from=$(cd "${1:?the folder with the uploaded files}" && pwd)
to=${AIUR_TOOLS:-$HOME/aiur}
version=0.9.9.1
need() { command -v "$1" >/dev/null || { [ "$(id -u)" = 0 ] && s= || s=sudo; $s apt-get update -qq; $s apt-get install -y -qq "$1"; }; }
need unzip; need curl
python3 -c "import PIL" 2>/dev/null || python3 -m pip install -q pillow 2>/dev/null || need_pil=1
[ -z "$need_pil" ] || { [ "$(id -u)" = 0 ] && s= || s=sudo; $s apt-get update -qq; $s apt-get install -y -qq python3-pil; }      # one test reads a screenshot
mkdir -p "$to/sc"; cd "$to"
tar xzf "$from/aiur-psi-linux.tar.gz"
for i in 1 2 3 4; do unzip -qo "$from/aiur-sc1161-$i.zip" -d sc; done
if ls sc/StarDat.mpq.part* >/dev/null 2>&1; then cat sc/StarDat.mpq.part? > sc/StarDat.mpq; rm sc/StarDat.mpq.part?; fi
(cd sc && sha256sum -c --quiet ../psi/sc.sha256)
python3 "$here/standin_archive.py" sc/BroodWar.mpq
if [ ! -x stardraft/usr/bin/stardraft-cli ]; then
  curl -fsSL -o sd.AppImage "https://github.com/stardraft-editor/stardraft/releases/download/v$version/StarDraft-$version-x86_64.AppImage"
  chmod +x sd.AppImage; rm -rf squashfs-root stardraft; ./sd.AppImage --appimage-extract >/dev/null; mv squashfs-root stardraft; rm sd.AppImage
fi
cat > env.sh <<END
export HYPERION_GAME="$to/sc" STARDRAFT_INSTALL="$to/sc" GAME_TEST_TOOL="$to/psi/psi" STARDRAFT_CLI="$to/stardraft/usr/bin/stardraft-cli" AIUR_TERRAIN="$to/psi/terrain.scx" PYTHONIOENCODING=utf-8
END
. ./env.sh
echo '{"cmd":"status"}' | timeout 20 "$GAME_TEST_TOOL" | grep -q '"ready":true' || { echo "psi does not start"; exit 1; }
echo "Ready. Run this in each shell: . $to/env.sh"
echo "Then: cd game && python3 build.py <new folder> --terrain \$AIUR_TERRAIN --test && python3 test_game.py \"<new folder>/Aiur Survival/Aiur Survival_EUD.scx\""
