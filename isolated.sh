#!/bin/bash
set -eu
scratch=$(mktemp -d)
trap 'python3 -c "import shutil,sys;shutil.rmtree(sys.argv[1])" "$scratch"' EXIT
cd "$1"
shift
extra=()
if test -d ../runtime/usr; then extra=(--ro-bind "$PWD/../runtime/usr" /opt/tools); fi
gpu=()
if [[ ${LOCAL_GPU:-0} == 1 ]]; then gpu=(--ro-bind /sys/class/drm/renderD128/device/drm /sys/dev/char/226:128/device/drm --dev-bind /dev/dri/renderD128 /dev/dri/renderD128); fi
bwrap "${extra[@]}" --unshare-all --die-with-parent --clearenv --setenv HOME /tmp --setenv PATH /usr/bin:/usr/sbin --setenv LC_ALL C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --symlink usr/bin /bin --proc /proc --dev /dev "${gpu[@]}" --bind "$scratch" /tmp --ro-bind "$PWD" /app --chdir /app "$@"
