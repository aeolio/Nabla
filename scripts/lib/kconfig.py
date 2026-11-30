#!/bin/python

'''
	Parse KConfig files and store relevant information in a dictionary.
'''

from dataclasses import dataclass

DEBUG_OUTPUT = True

@dataclass
class ProgramOptions(dict):
	''' Holds the parameters parsed from Buildroot and Linux .config '''

	def __init__(self, *arg, **kw):
		super().__init__(*arg, **kw)

	@staticmethod
	def parse(cfg: dict, text: str, patterns: list):
		''' extract information from kconfig file (buildroot, linux) '''

		if not text or text[0] == '#':
			return

		try:
			symbol, value = text.split('=')
			symbol = symbol.strip()
			value = value.lstrip().strip('\"')
			if value == 'y':
				value = True
			for pattern in patterns:
				if symbol == pattern:
					symbol = symbol.split('_')[-1]
					cfg[symbol.lower()] = value
				elif symbol.startswith(pattern):
					n = len(pattern.split('_'))
					symbol = '_'.join(symbol.split('_')[n:])
					cfg[symbol.lower()] = value

		# line with second assignment in value part
		except ValueError:
			if DEBUG_OUTPUT:
				print(text)

	@staticmethod
	def post_process(cfg: dict):
		''' parse one line from config for matching patterns '''
		# there is no way to determine ram size at build time
		cfg['cache_size'] = 512
		cfg['output_buffer_size'] = 131072
		if 'client' in cfg:
			cfg['machine_type'] = 'client'
		elif 'server' in cfg:
			cfg['machine_type'] = 'server'
		if 'standalone' in cfg:
			cfg['machine_type'] = 'standalone'

	@classmethod
	def from_file(cls, files: list, symbols=('NABLA')):
		''' extracts symbols matching patterns and their values from config files '''
		cfg = {}
		for c in files:
			with open(c, encoding='UTF8') as config_file:
				for line in config_file:
					cls.parse(cfg, line.strip(), symbols)
		cls.post_process(cfg)
		return ProgramOptions(cfg)
