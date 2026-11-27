#!/bin/sh

MPD_PKGDIR="package/mpd"
MPD_PATCH="$MPD_PKGDIR/0000-modify-startup-script.patch"
MPD_INITSCRIPT="$HOME/buildroot/package/mpd/S95mpd"

_print_usage() {
	printf "Usage: %s {project-name}\n" $0
	printf "       This utility must be run from the br2-external directory.\n"
	exit 1
}

[ -z "$1" ] || [ ! -d "$MPD_PKGDIR" ] && _print_usage

target_file="$HOME/$1/target/etc/init.d/S95mpd"
if [ ! -f "$target_file" ]; then
	printf "file not found: %s.\n" "$target_file"
	exit 2
fi

cat > "$MPD_PATCH" <<- EOF
	The original file is provided by mpd, and
	can be found in the Buildroot package directory.

	Instead of creating an overlay file, having to check this manually whenever
	changes are made within Buildroot, patch the master file with additional code

	Upstream: n/a (local customization)

	Signed-off-by: Andreas Ziegler <15275159+aeolio@users.noreply.github.com>
	---
EOF

diff -Naur "$MPD_INITSCRIPT" "$target_file" >>  "$MPD_PATCH"
sed -re 's%[/a-z]+buildroot/package/mpd%a/etc/init.d%' \
	-re 's%[/a-z]+target%b%' -i "$MPD_PATCH"
