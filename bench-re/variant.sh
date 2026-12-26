#!/bin/bash
# Build one variant with PGO and LTO, and pack what is needed to run it.
set -eu
here=$PWD name=$1
case $name in
    main-*) commit=$MAIN;;
    patched-*) commit=$PATCHED;;
esac
git worktree add --detach "../$name" "$commit"
cd "../$name"
case $name in
    *-oldtests) git checkout -q "$MAIN" -- Lib/test/test_re.py;;
esac
python3 "$here/bench-re/perturb.py" "$name"
git diff HEAD --stat
./configure -q --enable-optimizations --with-lto
make -s -j"$(nproc)" > build.log 2>&1 || { tail -50 build.log; exit 1; }
./python -VV
tar -czf "$here/$name.tgz" -C .. --exclude='__pycache__' --exclude='Lib/test' \
    "$name/python" "$name/pybuilddir.txt" "$name/build" "$name/Lib"
