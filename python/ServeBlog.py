from __future__ import print_function
import os, subprocess
from os import path
scriptsPath = path.dirname(os.path.abspath(__file__))
os.chdir(path.join(scriptsPath, '..'))
toRun = path.join(scriptsPath, "ManageBlog.py")
try:
	subprocess.call(['python', toRun, 'runserver', '8006'])
except KeyboardInterrupt:
	print('(Keyboard interrupt)')
