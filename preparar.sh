# Baja PhotoCraft y su biblioteca de interfaz, y les pone los cambios de este repositorio. Corre en la carpeta de trabajo.
set -euo pipefail
git config --global core.longpaths true
git config --global core.autocrlf false
git clone -q --depth 1 --branch v0.25.0 https://github.com/storytold/photocraft src
cd src
test "$(git rev-parse HEAD)" = ce1b4ec6683c161b9686fd20ccd735539a729eaa
git apply ../mod/interfaz-ps.patch
cp ../mod/iconos/exe.ico assets/app-icon/photocraft.ico
cp ../mod/iconos/barra-256.png assets/app-icon/hicolor/256x256/apps/ai.storyteller.photocraft.png
cp ../mod/iconos/barra-128.png assets/app-icon/hicolor/128x128/apps/ai.storyteller.photocraft.png
cp ../mod/iconos/marca-barra.png ../mod/iconos/marca-72.png assets/app-icon/
test "$(git status --short assets | wc -l)" = 5
git clone -q https://github.com/storytold/craft-i18n ../i18n
git -C ../i18n checkout -q "$(cat craft-i18n.rev)"
rustup target add x86_64-pc-windows-msvc
cargo fetch --locked --target x86_64-pc-windows-msvc
LIBS="$(ls -d "$(cygpath -u "${CARGO_HOME:-$USERPROFILE/.cargo}")"/git/checkouts/craft-libs-*/a7a019e*)"
test "$(echo "$LIBS" | wc -l)" = 1
(cd "$LIBS" && git apply "$OLDPWD/../mod/interfaz-ps-libs.patch")
grep -q "fn draw_chain" "$LIBS/crates/ui-widgets/src/list/row/paint.rs"
