#!/bin/bash
# realcast setup.
#   setup.sh check             what is installed and what is missing (changes nothing)
#   setup.sh install           installs what is missing: Blender, the MPFB character add-on, the free CC0 MakeHuman
#                              packs (bodies, skins, eyes, hair, clothes, 52 ARKit face shapes), ffmpeg, Python packages
#   setup.sh new 001-my-short  a new short in the workspace, ready to work in (it starts as the demo, Why Knuckles Pop)
#   setup.sh demo              builds the demo and renders a contact sheet of stills (proves the install works)
#   setup.sh doctor            check, then a one-frame test render with a real person in it
# Shared installs live in ~/.realcast (Python venv, Poly Haven assets, the path to Blender).
# Shorts live in $REALCAST_HOME (default ~/realcast-videos), one folder each.
set -e
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="${REALCAST_HOME:-$HOME/realcast-videos}"
SHARED="$HOME/.realcast"; VENV="$SHARED/venv"
ok() { printf "  \033[32mOK\033[0m       %s\n" "$1"; }
no() { printf "  \033[31mMISSING\033[0m  %s\n" "$1"; MISSING=1; }
have() { command -v "$1" >/dev/null 2>&1; }
OS="$(uname -s)"; mkdir -p "$SHARED"
MH="https://files.makehumancommunity.org"
PACKS="asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip asset_packs/skins01/skins01_cc0.zip asset_packs/skins02/skins02_cc0.zip functional/faceunits01.zip"

blender_bin() {
  for b in "${BLENDER:-}" "$(cat "$SHARED/blender" 2>/dev/null)" /Applications/Blender.app/Contents/MacOS/Blender \
           "$HOME/Applications/Blender.app/Contents/MacOS/Blender" "$(command -v blender 2>/dev/null)" "$SHARED"/blender-*/blender; do
    [ -n "$b" ] && [ -x "$b" ] && { echo "$b"; return; }
  done
}
bver() { "$1" -b --version 2>/dev/null | awk '/^Blender/{print $2; exit}'; }
mpfb_data() { "$1" -b --python-expr "import bpy,os;print('MPFBDATA', os.path.join(bpy.utils.extension_path_user('bl_ext.blender_org.mpfb', create=True), 'data'))" 2>/dev/null | awk '/^MPFBDATA/{print substr($0,10)}'; }
pybin() {
  for p in python3.12 python3.11 python3.10 python3.13 python3; do
    if have $p && $p -c 'import sys; exit(0 if (3,9) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then echo $p; return; fi
  done
}

check() {
  MISSING=0; echo "realcast check ($OS)"
  B=$(blender_bin)
  if [ -n "$B" ]; then
    V=$(bver "$B"); M=${V%%.*}; m=$(echo "$V" | cut -d. -f2)
    if [ "$M" -gt 4 ] || { [ "$M" -eq 4 ] && [ "$m" -ge 2 ]; }; then ok "Blender $V ($B)"; echo "$B" > "$SHARED/blender"; else no "Blender 4.2 or newer (found $V)"; fi
    if "$B" -b --python-expr "import bl_ext.blender_org.mpfb" >/dev/null 2>&1; then ok "MPFB character add-on"; else no "MPFB character add-on"; fi
    D=$(mpfb_data "$B")
    if [ -d "$D/skins" ] && [ -d "$D/clothes" ] && [ -d "$D/targets/faceunits" ]; then ok "MakeHuman CC0 packs ($(ls "$D/skins" | wc -l | tr -d ' ') skins)"; else no "MakeHuman CC0 packs (bodies, skins, clothes, face shapes)"; fi
  else no "Blender 4.2 or newer"; no "MPFB character add-on"; no "MakeHuman CC0 packs"; fi
  have ffmpeg && ok "ffmpeg" || no "ffmpeg"
  PY=$(pybin); [ -n "$PY" ] && ok "python $($PY -V 2>&1 | cut -d' ' -f2)" || no "python 3.9 to 3.13"
  if [ -x "$VENV/bin/python" ] && "$VENV/bin/python" -c "import numpy, faster_whisper" 2>/dev/null; then ok "python packages (numpy, faster-whisper)"; else no "python packages in $VENV"; fi
  echo "  workspace: $HOME_DIR"
  [ "$MISSING" = 0 ] && echo "Everything is ready." || echo "Run: setup.sh install"
}

install_blender() {
  [ -n "$(blender_bin)" ] && return
  REL=$(curl -sL https://download.blender.org/release/ | grep -oE 'Blender[0-9]+\.[0-9]+/' | sort -uV | tail -1)
  if [ "$OS" = Darwin ]; then
    ARCH=$([ "$(uname -m)" = arm64 ] && echo arm64 || echo x64)
    F=$(curl -sL "https://download.blender.org/release/$REL" | grep -oE "blender-[0-9.]+-macos-$ARCH\.dmg" | sort -uV | tail -1)
  else
    F=$(curl -sL "https://download.blender.org/release/$REL" | grep -oE 'blender-[0-9.]+-linux-x64\.tar\.xz' | sort -uV | tail -1)
  fi
  [ -n "$F" ] || { echo "Could not find a Blender download. Install it from https://www.blender.org/download/ and run this again."; exit 1; }
  echo "downloading $F from download.blender.org (about 350 MB)"
  T=$(mktemp -d); curl -L --progress-bar -o "$T/$F" "https://download.blender.org/release/$REL$F"
  SUM=$(curl -sL "https://download.blender.org/release/$REL$(echo $F | sed -E 's/-(macos|linux).*//').sha256" | grep "$F" | cut -d' ' -f1)
  GOT=$(shasum -a 256 "$T/$F" | cut -d' ' -f1)
  [ -n "$SUM" ] && [ "$SUM" = "$GOT" ] && echo "checksum OK" || { echo "checksum does not match: stopping"; exit 1; }
  if [ "$OS" = Darwin ]; then
    hdiutil attach -nobrowse -quiet "$T/$F" -mountpoint "$T/mnt"
    DEST=/Applications; [ -w /Applications ] || DEST="$HOME/Applications"; mkdir -p "$DEST"
    cp -R "$T/mnt/Blender.app" "$DEST/"; hdiutil detach -quiet "$T/mnt"
    echo "$DEST/Blender.app/Contents/MacOS/Blender" > "$SHARED/blender"
  else
    tar -xf "$T/$F" -C "$SHARED"; D=$(ls -d "$SHARED"/blender-*-linux-x64 | tail -1); ln -sfn "$D" "$SHARED/blender-app"
    echo "$D/blender" > "$SHARED/blender"
  fi
  rm -rf "$T"
}

install() {
  if [ "$OS" = Darwin ]; then
    if ! have ffmpeg || [ -z "$(pybin)" ]; then
      if ! have brew; then
        echo "Homebrew is needed to install ffmpeg and Python on a Mac. It asks for your Mac password, so run it yourself:"
        echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
        echo "then run setup.sh install again."; exit 1
      fi
      have ffmpeg || brew install ffmpeg
      [ -n "$(pybin)" ] || brew install python@3.12
    fi
  else
    NEED=""; have ffmpeg || NEED="$NEED ffmpeg"; [ -n "$(pybin)" ] || NEED="$NEED python3 python3-venv"
    [ -z "$NEED" ] || { echo "Install these first (needs your password): sudo apt-get install -y$NEED"; exit 1; }
  fi
  install_blender
  B=$(blender_bin); echo "Blender: $B"
  "$B" -b --python-expr "import bl_ext.blender_org.mpfb" >/dev/null 2>&1 || {
    echo "installing the MPFB character add-on from extensions.blender.org"
    "$B" --online-mode -c extension sync >/dev/null
    "$B" --online-mode -c extension install -s -e mpfb | tail -1; }
  D=$(mpfb_data "$B"); mkdir -p "$D"
  if ! { [ -d "$D/skins" ] && [ -d "$D/clothes" ] && [ -d "$D/targets/faceunits" ]; }; then
    T=$(mktemp -d)
    for p in $PACKS; do echo "downloading MakeHuman pack $(basename $p) (CC0)"; curl -L --progress-bar --retry 3 -o "$T/$(basename $p)" "$MH/$p"; unzip -qo "$T/$(basename $p)" -d "$D"; done
    rm -rf "$T"
  fi
  PY=$(pybin)
  [ -x "$VENV/bin/python" ] || { echo "creating the Python environment in $VENV"; $PY -m venv "$VENV"; }
  "$VENV/bin/python" -m pip install -q --upgrade pip
  "$VENV/bin/python" -m pip install -q numpy faster-whisper
  check
}

new() {
  NAME="$1"; [ -n "$NAME" ] || { echo "usage: setup.sh new 001-short-name"; exit 1; }
  D="$HOME_DIR/$NAME"; [ -e "$D" ] && { echo "$D already exists"; exit 1; }
  mkdir -p "$D"/{voice/raw,voice/orig,music,sfx,out}
  cp -R "$SKILL/templates/project/." "$D/"
  for f in "$SKILL"/scripts/*.py; do ln -sf "$f" "$D/$(basename $f)"; done
  for f in render.sh pace.sh sheet.sh; do ln -sf "$SKILL/scripts/$f" "$D/$f"; done
  printf '#!/bin/bash\nexec "%s/bin/python" "$@"\n' "$VENV" > "$D/py"; chmod +x "$D/py"
  printf '#!/bin/bash\n# blender for this short: ./bl build.py | ./bl stills 0.5 2.5 ... | ./bl open\nB=$(cat ~/.realcast/blender)\nexport REALCAST_ENGINE="%s/blender"\ncase "$1" in\n  stills) shift; "$B" -b scene.blend -P "$REALCAST_ENGINE/stills.py" -- out/stills "$@" 2>&1 | grep -E "still|Error|Trace"; bash sheet.sh out/stills;;\n  open) open -a "$(dirname "$(dirname "$B")")" scene.blend 2>/dev/null || "$B" scene.blend;;\n  *) "$B" -b -P "$@" 2>&1 | grep -vE "^Fra:|INFO|DEBUG|OBJ import|^$";;\nesac\n' "$SKILL" > "$D/bl"; chmod +x "$D/bl"
  echo "$D"
}

demo() {
  D="$HOME_DIR/000-demo"; [ -e "$D" ] || new 000-demo >/dev/null
  cd "$D"; ./bl build.py | tail -2
  ./bl stills 0.5 3 6 9.5 12.5 17 21 24 27 30 34 37
  echo "open $D/out/stills/sheet-01.jpg and sheet-02.jpg"
}

doctor() {
  check || true
  B=$(blender_bin); [ -n "$B" ] || exit 1
  T=$(mktemp -d); cd "$T"
  cat > t.py <<EOF
import sys, json; sys.path.insert(0, "$SKILL/blender"); import rc, bpy
json.dump({'fps':30,'end':1,'parts':[{'n':1,'start':0,'dur':1,'words':[]}]}, open('tl.json','w'))
S = rc.Story('tl.json'); rc.scene(S, w=540, h=960, samples=8); rc.lights()
p = rc.Person('man'); p.pose(1, 'relaxed'); rc.camera(S, [(0, (0, -3.2, 1.1), (0, 0, 1.0), 45)])
bpy.context.scene.render.filepath = '$T/doctor.png'; bpy.ops.render.render(write_still=True); print('RENDER OK')
EOF
  "$B" -b -P t.py 2>&1 | grep -E "RENDER OK|Error|Traceback" && echo "test frame: $T/doctor.png"
}

case "$1" in check) check;; install) install;; new) new "$2";; demo) demo;; doctor) doctor;; *) sed -n '2,10p' "$0";; esac
