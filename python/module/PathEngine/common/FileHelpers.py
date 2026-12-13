#!/usr/bin/env python
from __future__ import print_function
import os, shutil, sys
PY3 = sys.version_info[0] > 2

def writeFile(pathAndName, buffer):
	try:
		output = open(pathAndName,'wb')
		output.write(buffer)
		output.close()
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while writing to <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def writeFile_Text(pathAndName, buffer):
	try:
		output = open(pathAndName,'w')
		output.write(buffer)
		output.close()
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while writing to <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def readFile(pathAndName):
	try:
		input = open(pathAndName,'rb')
		buffer = input.read()
		input.close()
		return buffer
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while reading from <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def readFile_DOSLineEndings(pathAndName):
	try:
		input = open(pathAndName,'rb')
		buffer = input.read()
		input.close()
		return buffer.replace('\r\n', '\n')
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while reading from <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def writeFileIfChanged(pathAndName, buffer):
	readOk = 0
	try:
		input = open(pathAndName, 'rb')
		currentBuffer = input.read()
		input.close()
		readOk = 1
	except IOError as e:
		#print("I/O error(%s) while reading from <%s>: %s" % (e.errno, str(pathAndName), e.strerror))
		pass
	except:
		print("Unexpected error (not IOError) reading from <%s>" % str(pathAndName))
		raise
	if readOk and currentBuffer == buffer:
		return False
	try:
		output = open(pathAndName,'wb')
		output.write(buffer)
		output.close()
		return True
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while writing to <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def readFile_Text(pathAndName):
	try:
		input = open(pathAndName,'r')
		buffer = input.read()
		input.close()
		return buffer
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while reading from <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def writeFileIfChanged_Text(pathAndName, buffer):
	readOk = 0
	try:
		input = open(pathAndName, 'r')
		currentBuffer = input.read()
		input.close()
		readOk = 1
	except IOError as e:
		#print("I/O error(%s) while reading from <%s>: %s" % (e.errno, str(pathAndName), e.strerror))
		pass
	except:
		print("Unexpected error (not IOError) reading from <%s>" % str(pathAndName))
		raise
	if readOk and currentBuffer == buffer:
		return False
	try:
		output = open(pathAndName,'w')
		output.write(buffer)
		output.close()
		return True
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while writing to <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def writeFileIfChanged_DOSLineEndings(pathAndName, buffer):
	if buffer.find('\r\n') != -1:
		raise Exception('Unexpected in-memory line endings.')
	buffer = buffer.replace('\n', '\r\n')
	try:
		if PY3:
			input = open(pathAndName, 'r', newline='')
		else:
			input = open(pathAndName, 'rb')
		currentBuffer = input.read()
		input.close()
		readOk = 1
	except:
		readOk = 0
	if readOk and currentBuffer == buffer:
		return
	try:
		if PY3:
			output = open(pathAndName,'w', newline='')
		else:
			output = open(pathAndName,'wb')
		output.write(buffer)
		output.close()
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while writing to <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def writeFile_MakeNameUnique(pathAndName, buffer):
	dir, fileInDir = os.path.split(pathAndName)
	if not os.path.isdir(dir):
		raise "Directory does not exist"
	baseName, ext = os.path.splitext(pathAndName)
	index = 0
	while os.path.exists(pathAndName):
		index += 1
##		if index == 2000:
##			raise "Very high index in writeFile_MakeNameUnique()!"
		pathAndName = baseName + str(index) + ext
	try:
		output = open(pathAndName, 'wb')
		output.write(buffer)
		output.close()
	except IOError as e:
		errno = e.errno
		strerror = str(e)
		print("I/O error(%s) while writing to <%s>: %s" % (errno, str(pathAndName), strerror))
		raise

def makeDirectory_MakeNameUnique(basePath):
	path = basePath
	index = 0
	while os.path.exists(path):
		index += 1
		path = basePath + str(index)
	os.mkdir(path)
	return path

def makeDirectoryIfNotThere(targetPath):
	if os.path.exists(targetPath):
		if not os.path.isdir(targetPath):
			raise Exception("Target path exists and is not a directory.")
	else:
		os.mkdir(targetPath)

def copytree_ExceptGit(src, dst):
	"""modified version of shutils.copytree()
	"""
	names = os.listdir(src)
	os.makedirs(dst)
	errors = []
	for name in names:
		srcname = os.path.join(src, name)
		dstname = os.path.join(dst, name)
		try:
			if os.path.isdir(srcname):
				if name != '.git':
					copytree_ExceptGit(srcname, dstname)
			else:
				shutil.copy2(srcname, dstname)
		except (IOError, os.error) as why:
			errors.append((srcname, dstname, str(why)))
		# catch the Error from the recursive copytree so that we can
		# continue with other files
		except shutil.Error as err:
			errors.extend(err.args[0])
	if errors:
		#raise shutil.Error, errors
		raise Exception("Errors occurred for some operations in copytree_ExceptGit()")

