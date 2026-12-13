
import time, datetime

def dateTimeToString(dateTimeValue):
	return dateTimeValue.strftime("%Y-%m-%d_%H.%M.%S")

def dateTimeNowToString():
	return datetime.datetime.now().strftime("%Y-%m-%d_%H.%M.%S")

def dateTimeFromString(s):
	tup = time.strptime(s[:19], "%Y-%m-%d_%H.%M.%S")
	return datetime.datetime(*tup[0:6])

def dateTimeStringLength():
	return 19
