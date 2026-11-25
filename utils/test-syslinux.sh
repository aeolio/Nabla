#!/bin/sh

SYSLINUX_TESTS="\
	TestSysLinuxX86LegacyBios \
	TestSysLinuxX86EFI \
	TestSysLinuxX86_64LegacyBios \
	TestSysLinuxX86_64EFI \
	"

mkdir -p $HOME/_run_tests
cd $HOME/buildroot || exit 1

for t in $SYSLINUX_TESTS; do
	support/testing/run-tests -d dl -o $HOME/_run_tests $@ \
		tests.boot.test_syslinux.${t}.test_run || exit 2
done
