#!/bin/python

'''
	Modify the nabla.conf template file, and add paths to the
	NABLA_SYNC_DIRECTORIES entry if additional software is present.
'''

from os import chmod
import stat
import sys
from lib.kconfig import ProgramOptions

DEBUG_OUTPUT = True


def write_config(d: dict, config_file: str):
	''' rewrite the nabla vonfiguration file '''

	with open(config_file, mode="w", encoding='UTF8') as f:
		f.write(d['header'])
		for l in d['dir_list']:
			if l == d['dir_list'][0]:
				print(f"NABLA_SYNC_DIRECTORIES=\"{l} \\", file=f)
			elif l == d['dir_list'][-1]:
				print(f"\t{l}\"", end='', file=f)
			else:
				print(f"\t{l} \\", file=f)
		f.write(d['footer'])
		f.truncate()

	mode = stat.S_IREAD | stat.S_IWRITE | stat.S_IRGRP | stat.S_IROTH
	chmod(config_file, mode)

def modify_config(d: dict, p: ProgramOptions):
	''' add files and directories for configured modules '''
	if DEBUG_OUTPUT:
		for sym, val in p.items():
			print(f"{sym:>20} {val}")
	dir_list = d['dir_list']
	if p['machine_type'] == 'client':
		dir_list.remove('/etc/fstab')
		dir_list[dir_list.index('/var/lib/mpd')] += '/state'
		dir_list.remove('/var/lib/mpd/playlists')
	if 'ftl' in p:
		dir_list += [
			'/etc/pihole/config_backups',
			'/etc/pihole/dnsmasq.conf',
			'/etc/pihole/gravity.db',
			'/etc/pihole/gravity_old.db',
			'/etc/pihole/gravity_backups',
			'/etc/pihole/hosts',
			'/etc/pihole/listsCache',
			'/etc/pihole/pihole.toml',
			]
	if 'rpc_nfsd' in p:
		dir_list.append('/etc/exports')
	dir_list = sorted(list(set(dir_list))) # remove duplicates and restore sorted order
	d['dir_list'] = dir_list

def read_config(config_file: str):
	''' parse stock system configuration file '''
	with open(config_file, mode="r", encoding='UTF8') as f:
		config = f.read()
	m1 = config.find('NABLA_SYNC_DIRECTORIES')
	m2 = config.find('"', m1)
	m2 = config.find('"\n', m2) + 1
	dir_list = config[m1:m2].split('\n')
	dir_list[0] = dir_list[0].split('=')[1]
	dir_list = [ s.rstrip('\\').strip('"').strip() for s in dir_list ]
	return {'header': config[:m1], 'dir_list': dir_list, 'footer': config[m2:]}

def nabla_conf(config_files, target_file):
	''' Main function of the module '''
	p = ProgramOptions.from_file(config_files,
		symbols=('NABLA','BR2_PACKAGE_MPD','BR2_PACKAGE_NFS_UTILS','BR2_PACKAGE_PIHOLE'))
	d = read_config(target_file)
	modify_config(d, p)
	write_config(d, target_file)
	return 0

if __name__ == '__main__':
	# last parameter is the file to be modified
	target = sys.argv[-1]
	# everything before are supposed to be KConfig files
	configs = sys.argv[1:-1]
	sys.exit(nabla_conf(configs, target))
