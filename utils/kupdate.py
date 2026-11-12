#!/bin/python

'''
	kupdate: update Buildroot configuration with latest kernel and PREEMPT_RT
	versions
'''

from glob import glob
import json
import os
from re import search
import shutil
from subprocess import run
import sys
import tempfile
from time import mktime, strptime

import requests
from bs4 import BeautifulSoup as soup

COMMANDS = (
	'commit',
	'debug',
	'match',
	'update',
)

COMMIT_MESSAGE = '[Config.in.linux, patches/linux]: update kernel versions'
CONFIG_FILE = 'Config.in.linux'
DEBUG_LEVEL = 0
LINUX_PATCHES = 'patches/linux'
TIMEOUT = 30


class KernelVersions:
	''' Supported Linux kernel versions as found on kernel.org '''

	_kernel_url = 'https://www.kernel.org/releases.json'
	kernel_versions = None

	def __init__(self):
		requests.request('GET',
			self._kernel_url,
			timeout = TIMEOUT,
			hooks = {'response': self.process_kernel_versions})

	def process_kernel_versions(self, response, **kwargs):
		''' Response function: retrieve the current kernel versions.
			kernel.org provides a list in JSON format '''
		if kwargs:
			del kwargs	# W0613: unused-argument
		self.kernel_versions = {}
		db = json.loads(response.text)
		for r in db['releases']:
			v = r['version']
			vb = self.base_version(v)
			t = r['released']['timestamp']
			self.kernel_versions[vb] = {
				'version': v, 
				'timestamp': t,
				}

	def __contains__(self, version):
		return version in self.kernel_versions

	@staticmethod
	def base_version(v):
		''' get the kernel version without patch level '''
		_v = v.strip('"')
		_v = _v.split('-')[0] # get rid of the release candidate
		_v = _v.split('.')
		vb = _v[0] + '.' + _v[1] if len(_v) > 1 else _v[0]
		return vb

	def get_version(self, base_version):
		''' get the latest patch version (x.y.z) for a kernel tree (x.y) '''
		return self.kernel_versions[base_version]['version']

	def get_latest_version(self):
		''' get the current mainline kernel version '''
		v = next(iter(self.kernel_versions))
		return v, self.get_version(v)


class KernelPatches(KernelVersions):
	''' PREEMPT_RT patches matching currently supported kernel versions '''

	_patch_url = 'https://mirrors.edge.kernel.org/pub/linux/kernel/projects/rt/'
	_pattern = r'patch-[0-9crt.-]+\.patch.xz'
	_time_format = '%d-%b-%Y %H:%M'
	patch_versions = None

	def __init__(self):
		super().__init__()
		requests.request('GET',
			self._patch_url,
			timeout = TIMEOUT,
			hooks = {'response': self.process_patch_versions})

	def process_patch_versions(self, response, **kwargs):
		''' 
			response function: retrieves the current patch version
			for all supported Linux base versions
		'''
		if kwargs:
			del kwargs	# W0613: unused-argument
		self.patch_versions = {}
		page = soup(response.text, 'html.parser')
		a = page.find_all('a')
		for t in a:
			vb = t.text[:-1]
			if vb in self.kernel_versions:
				# next page contains list of patches sorted by date
				# first lines contain directories, last line contains sha256sum.asc
				# correct file name ends with '.patch.xz'
				url = self._patch_url + t.text
				page = soup(requests.request('GET', url, timeout=TIMEOUT).text, 'html.parser')

				t = None
				v = None
				# the preformatted text element contains rows of releases
				for s in page.body.pre.get_text().split('\r\n'):
					if search(self._pattern, s):
						p = s.split()
						t = mktime(strptime(' '.join(p[1:3]), self._time_format))
						v = p[0]
						# list is sorted by date, must process until the end

				# matching kernel version
				mv = v.split('-')
				mv = mv[1:-1]
				mv = '-'.join(list(mv))

				self.patch_versions[vb] = {
					'patch': url + v,
					'matching_version': mv,
					'timestamp': t,
					}

	def __contains__(self, base_version):
		return base_version in self.patch_versions

	def get_patch(self, base_version):
		''' returns the URL of the patch for a Linux base version '''
		if base_version in self.patch_versions:
			return self.patch_versions[base_version]['patch']
		return ''

	def get_basename(self, patch_url):
		''' strips a patch URL to retrieve the patch file name '''
		return patch_url.strip('"').split('/')[-1]

	def get_patch_level(self, basename):
		''' strips a patch file name to retrieve the patch version number '''
		if basename:
			r = basename.rstrip(self._pattern[-9:]).split('-')
			pat = [ r'rt[0-9]+', r'rc[0-9]+', ]
			# isolate patch version rt[0-9]-rc[0-9]
			r = r[[i for i, v in enumerate(r) if search(pat[0], v)][-1]:]
			# maximum patch number = 999
			l = int(r[0].lstrip(pat[0][:2])) * 1000
			l += int(r[1].lstrip(pat[1][:2])) if len(r) > 1 else 0
			return l
		return 0

	def get_version(self, base_version, matching=False):
		''' overload kernel version: return the latest version (x.y.z)
			for a kernel tree (x.y) that is supported by a current
			RT_PREEMPT patch '''
		if matching and base_version in self.patch_versions:
			return self.patch_versions[base_version]['matching_version']
		return super().get_version(base_version)


class CIPKernelVersion:
	''' Supported CIP kernel versions as found on kernel.org '''

	_kernel_branch = '5.10'
	_kernel_url = \
		f"https://www.kernel.org/pub/linux/kernel/projects/cip/{_kernel_branch}/"
	_pattern = r'linux-cip-\d+.\d{1,2}.\d{1,3}-cip\d+-rt\d+.tar.xz'
	kernel_version = ''

	def __init__(self):
		requests.request('GET',
			self._kernel_url,
			timeout = TIMEOUT,
			hooks = {'response': self.process_kernel_versions})

	def process_kernel_versions(self, response, **kwargs):
		''' Response function: retrieve the latest version
			from the given result page. '''
		if kwargs:
			del kwargs	# W0613: unused-argument
		kernel_versions = {}
		page = soup(response.text, 'html.parser')
		a = page.find_all('a')
		for t in a:
			r = t.text
			if search(self._pattern, r):
				p = r.split('-')
				v = int(p[-2].replace('cip', ''))
				p[-1] = p[-1].replace(self._pattern[-7:], '')
				kernel_versions[v] = '-'.join(p[2:])
		v = sorted(kernel_versions.keys())[-1]
		self.kernel_version = f'"{kernel_versions[v]}"'

	def get_latest_version(self):
		''' get the latest CIP RT version for the configured kernel tree '''
		return self._kernel_branch, self.kernel_version


# Config syntax is:
#	if <symbol>
#	config <symbol>
#	\tstring
#	\tdefault <value>
#	endif # <symbol>

# strings for parsing
CUSTOM_VERSION = 'BR2_PACKAGE_HOST_LINUX_HEADERS_CUSTOM'
LATEST_VERSION = 'BR2_TOOLCHAIN_HEADERS_LATEST'
LATEST_CIP_VERSION = 'BR2_LINUX_KERNEL_LATEST_CIP_RT_VERSION'
# flags for parsing
LINUX_VERSION = 1
LINUX_PATCH = 2

# pylint: disable=too-many-instance-attributes
class LineParser:
	''' Stateful line parser for the Config.linux.in file '''

	### parsing states
	_config_symbol = None
	_header_version = None
	_config_block = None

	def __init__(self, matching):
		self.changes_made = 0
		self.line_number = 0
		self.matching = matching
		self.versions = KernelPatches()
		self.cip_version = CIPKernelVersion()
		self.configured = []

	def __str__(self):
		return f"Linux versions: {self.configured}"

	def terminal_error(self, message):
		''' Terminate the program with an error message '''
		e = f'line {self.line_number}: {message}'
		raise RuntimeError(e)

	### block parsing functions

	def _version_block_start(self, line):
		''' start of version block '''
		if not self._header_version:
			t = line.strip().split(' ')
			self._config_symbol = t[1]
			if self._config_symbol == LATEST_VERSION:
				self._header_version = \
					self.versions.get_latest_version()[0]
			elif self._config_symbol == LATEST_CIP_VERSION:
				self._header_version = \
					self.cip_version.get_latest_version()[0]
			elif self._config_symbol.startswith(CUSTOM_VERSION):
				self._header_version = \
					'.'.join(self._config_symbol.split('_')[-2:])
			if not self._header_version:
				self.terminal_error(f'Unknown symbol {t[1]}')
		else:
			self.terminal_error(f'Unterminated block {self._config_symbol}')

	def _config_item(self, line):
		''' config item '''
		if self._header_version:
			t = line.strip().split(' ')
			if t[-1] == 'NABLA_LINUX_VERSION':
				self._config_block = LINUX_VERSION
			elif t[-1] == 'NABLA_LINUX_PATCH':
				self._config_block = LINUX_PATCH
		else:
			self.terminal_error('Configuration item outside of version block')

	def _config_value(self, line):
		''' config value(s) '''
		t = line.strip().split(' ')
		if t[0] == 'default':

			if	self._config_block == LINUX_VERSION and \
				self._config_symbol == LATEST_CIP_VERSION:
				v = self.cip_version.get_latest_version()[1]
				if v != t[1]:
					print(f"{self._config_symbol}: replace {t[1]} with {v}")
					t[1] = v
					line = '\t' + ' '.join(list(t)) + '\n'
					self.changes_made += 1

			elif self._config_block == LINUX_VERSION:
				kv = self.versions.get_version(self._header_version, matching=self.matching)
				v = '"' + kv + '"'
				if v != t[1]:
					print(f"{self._config_symbol}: replace {t[1]} with {v}")
					t[1] = v
					line = '\t' + ' '.join(list(t)) + '\n'
					self.changes_made += 1
				self.configured.append(kv)

			# The new rt patch version must be greater than the
			# last version, otherwise it will not be replaced
			elif self._config_block == LINUX_PATCH:
				pv = self.versions.get_patch(self._header_version)
				p = '"' + pv + '"'
				cur = self.versions.get_basename(t[1])
				new = self.versions.get_basename(p)
				if (not new and cur) or \
					self.versions.get_patch_level(new) > self.versions.get_patch_level(cur):
					print(f'{self._config_symbol}: replace "{cur}" with "{new}"')
					t[1] = p
					line = '\t' + ' '.join(list(t)) + '\n'
					self.changes_made += 1
				elif (new and not cur) or \
					self.versions.get_patch_level(new) < self.versions.get_patch_level(cur):
					print(f"{self._config_symbol}: {cur} is newer")

			else:
				self.terminal_error('Config value outside of config block')
		return line

	def _version_block_finish(self, line):
		''' end of version block '''
		if self._header_version:
			t = line.strip().split(' ')
			if t[-1] != self._config_symbol:
				self.terminal_error(f'Symbol {t[-1]} not matching {self._config_symbol}')
			self._config_symbol = None
			self._header_version = None
		else:
			self.terminal_error(f'Unmatched endif {t[-1]}')

	### main parser

	def parse(self, line):
		''' Parse one line into symbols, replace changed versions,
			return the modified line '''

		self.line_number += 1

		if line.startswith('if'):
			self._version_block_start(line)

		elif line.startswith('config'):
			self._config_item(line)

		elif line.startswith('\t'):
			line = self._config_value(line)

		# end of version block
		elif line.startswith('endif'):
			self._version_block_finish(line)

		return line


def list_changes(dirname: str):
	''' check if relevant files have uncommitted changes '''
	args = [
		'git',
		'-C',
		dirname,
		'diff',
		'--name-only',
	]
	changed_files = []
	cp = run(args, capture_output=True, check=True)
	for item in cp.stdout.decode().split('\n'):
		if item == CONFIG_FILE:
			changed_files.append(item)
		elif item.startswith(LINUX_PATCHES) and LINUX_PATCHES not in changed_files:
			changed_files.append(LINUX_PATCHES)
	return changed_files

def do_commit(dirname: str, changed_files: list, persist: bool):
	''' commit all changes '''
	args = [ 'git', '-C', dirname, 'add' ]
	if not persist:
		args.append('--dry-run')
	_ = run(args + changed_files, capture_output=persist, check=True)
	if persist:
		args = [ 'git', '-C', dirname, 'commit', '-m' ]
		args.append(COMMIT_MESSAGE)
		_ = run(args, capture_output=persist, check=True)
	else:
		print('Dry-run, nothing committed')

def commit_changes(dirname: str, persist: bool):
	''' Commit Config.in.linux and patches/linux '''
	changed_files = list_changes(dirname)
	if len(changed_files) == 1 and not persist:
		print(f"changed {changed_files[0]}")
	elif len(changed_files) > 1:
		do_commit(dirname, changed_files, persist)

# pylint: disable=too-many-locals,too-many-branches
def update_versions(dirname: str, filename:str, matching_versions: bool, persist: bool):
	''' Update kernel versions defined in file Config.in.linux '''

	parser = LineParser(matching_versions)

	# Parse and modify the original file line-by-line into a temporary file
	with tempfile.NamedTemporaryFile(mode='w', dir=dirname, delete=False) as tmp_file:
		with open(filename, encoding='UTF8') as src_file:
			for line in src_file:
				line = parser.parse(line)
				tmp_file.write(line)

	# pylint: disable=too-many-nested-blocks
	p = os.path.join(dirname, LINUX_PATCHES)
	if persist and os.path.exists(p):
		for v in parser.configured:
			vb = KernelVersions.base_version(v)
			base_dir = os.path.join(p, vb)
			link_dir = os.path.join(p, v)
			if os.path.exists(base_dir):
				l = glob(''.join([base_dir, '[.-]', '*']))
				if link_dir != base_dir:
					if len(l) == 1 and os.path.islink(l[0]):
						if l[0].split('/')[-1] != v:
							os.rename(l[0], link_dir)
					elif not l:
						os.symlink(base_dir, link_dir)
					else:
						print(f"multiple versions: {v}: {l}")
				else:
					for _l in l:
						os.remove(_l)

	# Overwrite the original file with the modified temporary file
	# in a manner preserving file attributes (e.g., permissions).
	if persist and parser.changes_made:
		shutil.copystat(filename, tmp_file.name)
		shutil.move(tmp_file.name, filename)
	else:
		os.remove(tmp_file.name)


def _print_usage(argv: list) -> int:
	cmd = argv[0].split('/')[-1].split('.')[0]
	print(f"Usage: {cmd} {{options}}")
	print("  With options:")
	print("    --[no-]update  Update kernel versions")
	print("    --match        Use kernel versions that match latest RT patch")
	print("    --[no-]commit  Commit changed kernel versions")
	print("    --debug        Increase debug level (repeat to increase)")
	return 1

def kupdate(argv: list):
	''' Main function of the module '''

	# pylint: disable=global-statement
	global DEBUG_LEVEL
	while '--debug' in argv:
		DEBUG_LEVEL += 1
		argv.remove('--debug')

	if len(argv) < 2:
		sys.exit(_print_usage(argv))

	actions = {}

	for arg in argv[1:]:
		persist = True
		arg = arg.lstrip('-')
		if arg.startswith('no-'):
			persist = False
			arg = arg.split('-')[1]
		if arg not in COMMANDS:
			print(f"Unknown command line argument: {arg}")
			sys.exit(2)
		actions[arg] = persist

	dirname = os.path.dirname(os.path.realpath(argv[0]))
	filename = os.path.join(dirname, CONFIG_FILE)
	homedir = os.path.expanduser('~')
	while not os.path.samefile(dirname, homedir) and not os.path.exists(filename):
		dirname = os.path.dirname(dirname)
		filename = os.path.join(dirname, CONFIG_FILE)

	if 'update' in actions:
		update_versions(dirname, filename, 'match' in actions, actions['update'])
	if 'commit' in actions:
		commit_changes(dirname, actions['commit'])

if __name__ == '__main__':
	sys.exit(kupdate(sys.argv))
