#!/usr/bin/python3
#Version 2 01.12.2026
import re
from time import sleep
import sys
from subprocess import Popen, PIPE
import fileinput
from datetime import datetime

#nur 4 Byte Strings
def toInt(s):
	vorne=s[:2]
	hinten=s[-2:]
	gedreht=hinten + vorne
	return int(gedreht,16)
	
Pumpenmodus = dict()
Pumpenmodus['00'] = "Konstantdrehzahl Stufe 3"
Pumpenmodus['01'] = "Konstantdrehzahl Stufe 2"
Pumpenmodus['02'] = "Konstantdrehzahl Stufe 1"
Pumpenmodus['03'] = "Autoadapt"
Pumpenmodus['04'] = "Proportionaldruck Stufe 1"
Pumpenmodus['05'] = "Proportionaldruck Stufe 2"
Pumpenmodus['06'] = "Proportionaldruck Stufe 3"
Pumpenmodus['07'] = "Konstantdifferenzdruck Stufe 1"
Pumpenmodus['08'] = "Konstantdifferenzdruck Stufe 2"
Pumpenmodus['09'] = "Konstantdifferenzdruck Stufe 3"	

def getPumpenmodus(s):
	if s in Pumpenmodus:
		return Pumpenmodus[s]
	else:
		return "Unbekannter Pumpenmodus"
	
def verarbeiteDatenpaket(datenpaket):
	#print(datenpaket)
	
	regex=re.compile("(>.*)[\r\n][ ](.*)")		
	datenpaket=regex.sub(r'\1\2',datenpaket)
	datenpaket=regex.sub(r'\1\2',datenpaket)
	datenpaket=re.sub(r'>|[ ]','',datenpaket)
	#Ab hier haben wir die Daten Zeile für Zeile
	
	datenpaket=datenpaket.rstrip()
	
	#print(datenpaket)
	if re.match(r'[A-F0-9]{32}4D493430',datenpaket):#prüfen ob wir Daten eines Alpha Readers empfangen
		if re.match(r'[A-F0-9]{48}F0',datenpaket):
			print ("Alpha Reader ist ein, bitte auf die Pumpe setzen oder Alpha Reader Modus durch langes Drücken der rechten Taste an der Pumpe aktivieren")
			batteriestatusindikator=re.search(r'(?<=[A-F0-9]{52})([A-F0-9]{2})',datenpaket).group(0)
			print("Batteriestatusindikator: " + batteriestatusindikator + "\n")
		elif re.match(r'[A-F0-9]{48}F2',datenpaket): #prüfen ob wir auch das richtige Paket haben
			sequenznummer=re.search(r'(?<=[A-F0-9]{54})([A-F0-9]{2})',datenpaket).group(0)
			if(sequenznummer != verarbeiteDatenpaket.sequenznummerVorher):
				verarbeiteDatenpaket.sequenznummerVorher=sequenznummer
				signalstärke=re.search(r'[A-F0-9]{2}$',datenpaket).group(0)
				signalstärke=int(signalstärke,16)-256
				datenprotokollversion=re.search(r'(?<=[A-F0-9]{52})([A-F0-9]{2})',datenpaket).group(0)
				batteriestatusindikator=re.search(r'(?<=[A-F0-9]{56})([A-F0-9]{2})',datenpaket).group(0)
				pumpenkennung=re.search(r'(?<=[A-F0-9]{58})([A-F0-9]{6})',datenpaket).group(0)
				volumenstromHex=re.search(r'(?<=[A-F0-9]{64})([A-F0-9]{4})',datenpaket).group(0)
				volumenstromInt=int.from_bytes(bytes.fromhex(volumenstromHex),"big",signed=True)
				
				förderhöheHex=re.search(r'(?<=[A-F0-9]{68})([A-F0-9]{4})',datenpaket).group(0)
				förderhöheInt=int.from_bytes(bytes.fromhex(förderhöheHex),"big",signed=True)
				
				# Versionsabhängiger Skalierungsfaktor
				if int(datenprotokollversion,16) >= 5:
					volumenstrom=round(volumenstromInt / 3.2767,1)
					förderhöhe=round(förderhöheRaw / 1638.35,3)
				else:
					volumenstrom=round(volumenstromInt / 6.5534,1)
					förderhöhe=round(förderhöheInt / 3276.7,3)
				
				pumpenmodus=re.search(r'(?<=[A-F0-9]{72})([A-F0-9]{2})',datenpaket).group(0)
				temperatur=int(re.search(r'(?<=[A-F0-9]{74})([A-F0-9]{2})',datenpaket).group(0),16)
				eepromAdresseHex=re.search(r'(?<=[A-F0-9]{76})([A-F0-9]{4})',datenpaket).group(0)
				eepromAdresse=int(eepromAdresseHex,16)
				eepromDaten=re.search(r'(?<=[A-F0-9]{80})([A-F0-9]{8})',datenpaket).group(0)
				eepromDaten=re.sub(r'([0-9A-F]{2})',r'\1 ',eepromDaten)
				werte="Volumenstrom: " + str(volumenstrom) + "\nFörderhöhe: " + str(förderhöhe)+ " Meter"\
				"\nPumpentemperatur: " + str(temperatur) + " °C" + \
				"\nBatteriestatusindikator: " + batteriestatusindikator + \
				"\nPumpenkennung: " + pumpenkennung + \
				"\nSignalstärke: " + str(signalstärke) + " dBm" + \
				"\nDatenprotokollversion: " + datenprotokollversion +  \
				"\nPumpenmodus: " + getPumpenmodus(pumpenmodus) + " (" + pumpenmodus + ")" + \
				"\nEEPROM-Adresse: " + str(eepromAdresse) + "\nEEPROM-Daten: " + eepromDaten + "\n"
				print(datetime.now().isoformat(timespec="seconds"))
				print(werte)
				
verarbeiteDatenpaket.sequenznummerVorher="0"				

def main():
	
	skip=0
	ersteZeile=True
	datenpaket=""
	for line in fileinput.input():
		#Überspringe die ersten beiden Zeilen ohne sinnvolle Daten
		# HCI sniffer - Bluetooth packet analyzer ver 5.50
		# device: hci0 snap_len: 1500 filter: 0x2
		if(skip<2):
			skip += 1
			continue
		if ersteZeile:
			datenpaket+=line
			ersteZeile=False
			continue
		
		#Nach dieser Logik braucht es mindestens 2 Datenpakete, da die Verarbeitung des ersten erst beginnt, wenn das nächste schon eintrifft. Hier unerheblich
		if(line[0]=='>'):
			verarbeiteDatenpaket(datenpaket)
			datenpaket=line
		else:
			datenpaket+=line		
	
	
if __name__=="__main__":
	main()
