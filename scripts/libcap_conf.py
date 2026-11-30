#!/bin/python

'''
	Generate a capabilities.conf file, based on defaults and
	configurations found in the Buildroot .config file.
	Configuration files will be passed as (optional) program parameters,
	the last parameter in the list will be used to store the generated
	configuration file.
'''

from os import chmod
import stat
import sys
from lib.kconfig import ProgramOptions

CONFIGURATION = {
	'mpd': { 'path': '/usr/bin/mpd', 'caps': 'sys_resource' },
	'pihole-ftl': { 'path': '/usr/bin/pihole-FTL',
		'caps': 'net_bind_service,net_raw,net_admin,sys_nice,chown,sys_time' },
	}

DEBUG_OUTPUT = True


def write_config(p: ProgramOptions, config_file: str):
	''' generate a mpd.conf file '''

	if DEBUG_OUTPUT:
		for sym, val in p.items():
			print(f"{sym:>20} {val}")

	with open(config_file, mode="w", encoding='UTF8') as f:
		for n, d in CONFIGURATION.items():
			if n == 'mpd' and p['machine_type'] != 'server':
				f.write(f"{d['caps']} {d['path']}\n")
			elif n == 'pihole-ftl' and 'ftl' in p:
				f.write(f"{d['caps']} {d['path']}\n")
		f.truncate()

	mode = stat.S_IREAD | stat.S_IWRITE | stat.S_IRGRP | stat.S_IROTH 
	chmod(config_file, mode)

def libcap_conf(config_files, target_file):
	''' Main function of the module '''
	p = ProgramOptions.from_file(config_files,
		symbols=['NABLA','BR2_PACKAGE_MPD','BR2_PACKAGE_PIHOLE_FTL'])
	write_config(p, target_file)
	return 0

if __name__ == '__main__':
	# last parameter is the output file
	target = sys.argv[-1]
	# Linux and Buildroot config files
	configs = sys.argv[1:-1]
	sys.exit(libcap_conf(configs, target))
