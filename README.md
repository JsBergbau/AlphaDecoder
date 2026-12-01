# AlphaDecoder
Dieses Programm dekodiert Daten des Grundfos Alpha Reader MI401. Eventuell funktioniert es auch bei den Grundwasser Alpha 3 Pumpen mit Bluetooth. Hier einfach mal ausprobieren. Da Alphareader ist ein kleines durch eine CR 2032 betriebenes Gerät, welches auf die Pumpe aufgesteckt wird und eigentlich zum hydraulischen Abgleich gedacht ist. Sobald das Gerät eingeschaltet wird, sendet es Bluetooth Low Energy Advertising Pakete aus. Es besteht keine Notwendigkeit und Möglichkeit mit dem Gerät koppeln. Es ist wohl ein Firmware Update möglich, erfordert aber, aus welchen Gründen auch immer, ein iPhone oder ein Android Gerät mit Bluetooth 5.0. Dieses würde die Reichweite angeblich verlängern. Die Reichweite ist auch ohne Update schon sehr groß und auch noch durch zwei Betondecken sind die Werte zu empfangen. Ein weiterer Alpha Reader lässt sich als Repeater einsetzen.

Sobald der Alpha Reader auf die Pumpe gesteckt wurde, sendet es per Bluetooth LE Advertising Report sämtliche Daten aus. Alle Pakete werden tragen einen Sequenz Nummer und werden mehrfach wiederholt. In meinen Aufzeichnungen waren das zwischen vier und neun Wiederholungen. Die offizielle Grundfos-App zeigt erst Werte an, wenn zwei Pakete mit unterschiedlicher Sequenznummer empfangen wurden.

Für das Reverse Engineering war sehr hilfreich die Pakete mittels folgender Befehlen aufzuzeichnen:

`1.	sudo hcitool lescan --duplicate > /dev/null &`

nur durch die --duplicate Option wird sichergestellt, dass auch alle Pakete empfangen werden, da das Gerät ja immer unter derselben Mac Adresse auftritt

`2.	sudo hcidump --raw hci`

Damit bekommt man nun die Datenpakete geliefert.
Diesen Weg verwendet auch der Decoder um die Daten zu verarbeiten.

Fürs Reverse-Engineering wurden die aufgefangen Pakete modifiziert und erneut abgeschickt. Das klappt mittels 

`sudo hcitool -i hci0 cmd 0x08 0x0009 0c 0b 09 4d 49 34 30 31`
Dies setzt den Namen auf MI401

`sudo hcitool -i hci0 cmd 0x08 0x0008 1e 06 08 4D 49 34 30 31 16 FF 14 F2 11 01 16 03 F0 24 09 0A 6B 0E ED 04 10 01 4C FF FF FF FF`
Setzt das zusendende Paket.

Mit `sudo hciconfig hci0 leadv 3` beginnt das Senden der Pakete. Bedeutet hierbei, dass das Gerät nicht verbindbar gesendet wird. Weitere Pakete bzw. geänderte Pakete können ganz einfach durch einen erneuten Aufruf von `sudo hcitool -i hci0 cmd 0x08 0x0008 [Weitere Daten]` gesendet werden. Das Senden stoppt man mit `sudo hciconfig hci0 noleadv`

Die eigentlichen Daten befinden sich ab dem 25. Byte. Die meisten Pakete haben den Typ 0xF2. Es gibt noch F0 Pakete. Diese werden gesendet wenn der Reader nicht auf der Pumpe steckt, die Pumpe aus ist oder nicht der AlphaReader-Modus durch langes Drücken der W-m³/h Taste aktiviert ist. In regelmäßigen Abständen sendet der Reader auch F1 Pakete. Diese sind ein Byte länger als die F2 Pakete. Mit diesen Paketen habe ich mich nicht weiter beschäftigt. Alle hier dekodierten Daten stecken im F2 Paket.
Es werden wesentlich mehr Daten angezeigt als die Grundfos-App liefert. Letztere liefert lediglich den Volumenstrom.

Achtung im Vergleich zur ersten Version hat sich gezeigt, dass der Volumenstrom um ein Byte verschoben war. Das erklärete auch die Sprünge im Volumenstrom. Dieser Fehler ist nun behoben. 

Aufbau des Pakets:
Wir betrachten hier nur die letzten Byte des Pakets
```
1  2  3  4  5  6   7 8  9  10 11 12 13 14 15 16 17 18 19 20 21
F2 11 01 2E 02 00 24 09 06 C4 0E 31 04 15 01 F0 99 16 61 30 E4
```

1: Pakettyp

2: Softwareversion des Readers

3: Pumpendaten-Protokollversion

4: Sequenznummer (gesichert)

5: Batteriestatus 

6-8: Pumpenidentifikationsnummer

9-10: Aktueller Volumenstrom als INT16 im BigEndian-Format. Den erhaltenen Wert muss man durch 6,5534 (bzw. 3,2767 Pumpendatenprotokollversion >=5) für den Volumenstrom in l/h dividieren.

11-12: Aktuelle Förderhöhe, ebenfalls als INT16 im BigEndian-Format. Der Wert wird durch 3276,7 (bzw. 1638,35 Pumpendatenprotokollversion >=5) dividiert für die aktuelle Förderhöhe in Metern. 

13: Aktueller Pumpenmodus
- 00 = "Konstantdrehzahl Stufe 3"
- 01 = "Konstantdrehzahl Stufe 2"
- 02 = "Konstantdrehzahl Stufe 1"
- 03 = "Autoadapt"
- 04 = "Proportionaldruck Stufe 1"
- 05 = "Proportionaldruck Stufe 2"
- 06 = "Proportionaldruck Stufe 3"
- 07 = "Konstantdifferenzdruck Stufe 1"
- 08 = "Konstantdifferenzdruck Stufe 2"
- 09 = "Konstantdifferenzdruck Stufe 3"

14: Pumpentemperatur in °C 

15-16: EEPROM-Adresse, unsigned Int16 Big Endian

17-20: EEPROM-Daten

21: Signalstärke. Das ist bei jedem Bluetooth LE Gerät so. Dieser Wert abzüglich 256 ergibt die Signalstärke in dBm
 
(Die Pumpentemperatur ist tatsächlich nur der Wert am Gehäuse und nicht des Fördermediums. Diese hängt jedoch stark von der Temperatur des Fördermediums ab. Bei zwei mit der Dämmschale versehenen Pumpen nebeneinander betrug die Temperatur an der Pumpe mit 50 °C Medientemperatur 26 °C. Bei der anderen Pumpe mit ca. 32 °C Medientemperatur betrug die Pumpentemperatur 18 °C, bei einer Raumtemperatur von ca. 16 °C. Da die Pumpe über eine automatische Erkennung der Nachtabsenkung verfügt und dies über der Erkennung einer sinkenden Fördernmedientemperatur geschieht, hat die Pumpe wohl auch hierfür einen Sensor. Diesen Wert auszulesen ist mir nicht gelungen.

Das Programm liest die Ausgabe von hcidump --raw hci via Pipe ein. Zur Vereinfachung ist die AlphaDecoder.sh Datei beigefügt.

## EEPROM-Inhalt

Die Bytes 15 bis 20 des F2-Telegramms dienen der zyklischen Übertragung eines EEPROM-Speicherabbilds der Pumpe. Die Bytes 15 und 16 enthalten die Speicheradresse als vorzeichenlose 16-Bit-Zahl (UINT16) im Big-Endian-Format. Die nachfolgenden vier Bytes enthalten die Speicherinhalte ab dieser Adresse.

Bei der untersuchten Pumpe werden insgesamt 512 Bytes in 128 Telegrammen übertragen. Die Adresse steigt jeweils um vier an (`0x0000`, `0x0004`, `0x0008`, …, `0x01FC`). Anschließend beginnt die Übertragung erneut bei `0x0000`. Durch die Adressangabe lässt sich das vollständige Speicherabbild auch bei verlorenen Telegrammen rekonstruieren, indem fehlende Speicherblöcke aus den nachfolgenden Übertragungszyklen ergänzt werden. Eine vollständige Übertragung dauert bei der untersuchten Pumpe ca. 161–162 Sekunden.

### Aktualisierung des EEPROM-Abbilds

Bei einer mehrstündigen Aufzeichnung wurde festgestellt, dass der übertragene EEPROM-Inhalt trotz laufender Pumpe und sich verändernder Betriebswerte unverändert blieb. Erst nach einer erneuten Initialisierung des ALPHA Readers wurden aktualisierte Speicherinhalte übertragen.

Unmittelbar nach der Initialisierung werden zunächst Telegramme mit der EEPROM-Adresse `0x0000` und dem Inhalt `00 00 00 00` übertragen. Nach einigen Sekunden beginnt die reguläre Übertragung des Speicherabbilds. In dieser Initialisierungsphase werden bereits Volumenstrom und Förderhöhe übertragen, obwohl noch keine gültigen EEPROM-Daten verfügbar sind.

Dies deutet darauf hin, dass der ALPHA Reader den EEPROM-Inhalt der Pumpe bei der Initialisierung einliest, zwischenspeichert und anschließend zyklisch per Bluetooth überträgt. Eine kontinuierliche Aktualisierung des übertragenen Speicherabbilds wurde bisher nicht beobachtet. 

### Bisher identifizierte Speicherbereiche

| EEPROM-Adresse | Datenformat | Vermutete bzw. bestätigte Bedeutung |
|---|---|---|
| `0x0010–0x0053` | Vermutlich 17 × Float32, Big Endian | Modell- oder Kalibrierungskoeffizienten |
| `0x01A2–0x01A3` | Vermutlich UINT16, Little Endian | Unbekannter ereignisabhängiger Zähler |
| `0x01A9` | Feldlänge und Byte-Reihenfolge unbekannt | Mutmaßliche kumulierte Betriebsgröße |
| `0x01B8–0x01B9` | Vermutlich UINT16, Little Endian | Wahrscheinlich Einschalt- oder Motorstartzähler |
| `0x01BA–0x01BB` | Mindestens 16 Bit, Little Endian | Mutmaßliche kumulierte Betriebsgröße |
| `0x01F7–0x01F9` | 3 Bytes | Pumpenidentifikationsnummer, identisch mit Byte 6–8 des F2-Telegramms |

### Mutmaßliche Modell- und Kalibrierungskoeffizienten

Ab Adresse `0x0010` befindet sich eine auffällige Folge von 17 mutmaßlichen IEEE-754-Gleitkommazahlen mit jeweils 32 Bit im Big-Endian-Format.

| Adresse | EEPROM-Inhalt | Interpretation als Float32 |
|---|---|---:|
| `0x0010` | BF BD 52 36 | −1,479071 |
| `0x0014` | C0 5E F3 2A | −3,483592 |
| `0x0018` | 3C 62 F8 88 | 0,01385320 |
| `0x001C` | 3C 95 44 94 | 0,01822118 |
| `0x0020` | C7 47 8C 69 | −51084,410 |
| `0x0024` | C7 FF 04 A7 | −130569,305 |
| `0x0028` | 3E 05 A8 89 | 0,13052572 |
| `0x002C` | 3E A8 FF 82 | 0,33007437 |
| `0x0030` | 33 7C 78 9A | 5,8783 × 10⁻⁸ |
| `0x0034` | 33 01 A8 1B | 3,0188 × 10⁻⁸ |
| `0x0038` | D1 1D F5 12 | −4,2401 × 10¹⁰ |
| `0x003C` | D1 06 8E D0 | −3,6120 × 10¹⁰ |
| `0x0040` | 46 A2 1C AD | 20750,338 |
| `0x0044` | 46 5E 80 3D | 14240,060 |
| `0x0048` | 3E AF 77 3F | 0,34270665 |
| `0x004C` | 3E E5 0C 8D | 0,44736138 |
| `0x0050` | 43 45 16 3C | 197,086853 |

Jeweils zwei aufeinanderfolgende Werte besitzen häufig dasselbe Vorzeichen und eine ähnliche Größenordnung. Dies deutet auf eine systematische Speicherung mathematischer Koeffizienten hin.

Möglicherweise handelt es sich um Koeffizienten eines mathematischen Pumpen- oder Motormodells, welches unter anderem zur Berechnung des Volumenstroms und der Förderhöhe verwendet wird. Auch werkseitige Kalibrierungsparameter sind denkbar.

Alle diese Speicherinhalte blieben während der bisherigen Untersuchungen unverändert, unabhängig von Volumenstrom, Förderhöhe, Betriebsdauer und Neustarts der Pumpe.

Die genaue Bedeutung der Koeffizienten und ihre Verwendung innerhalb der Pumpenfirmware sind bislang nicht bekannt.

### Beobachtete Änderungen der mutmaßlichen Betriebszähler

Bei einer Aufzeichnung über mehrere Stunden, einschließlich einer einstündigen Abschaltung der Pumpe und mehrerer Neustarts des ALPHA Readers und einem Neustart der Pumpe, wurden folgende Werte beobachtet:

| Ereignis | `0x01A2` | `0x01A9` | `0x01B8` | `0x01BA` |
|---|---:|---:|---:|---:|
| Beginn der Aufzeichnung | 3349 | 165 | 3555 | 16957 |
| Nach einstündiger Abschaltung der Pumpe | 3350 | 189 | 3556 | 17117 |
| Nach zwischenzeitlichem Pumpenwechsel und Rückkehr zur ursprünglichen Pumpe | 3350 | 192 | 3556 | 17137 |
| Nach Neustart ausschließlich des ALPHA Readers | 3350 | 206 | 3556 | 17262 |
| Nach erneutem Neustart von Pumpe und ALPHA Reader | 3350 | 207 | 3557 | 17277 |

Die angegebenen Werte beruhen auf einer vorläufigen Interpretation als vorzeichenlose Ganzzahlen im Little-Endian-Format. An Adresse `0x01A9` wird zunächst nur das einzelne veränderliche Byte betrachtet.

#### Adresse 0x01A2

Dieser Wert erhöhte sich nach einer einstündigen Abschaltung der Pumpe um eins. Bei einem späteren, kurzzeitigen Ausschalten und Wiedereinschalten der Pumpe blieb er dagegen unverändert.

Es handelt sich daher vermutlich nicht um einen einfachen Einschaltzähler. Denkbar ist ein ereignisabhängiger Zähler, dessen Erhöhung an weitere Bedingungen geknüpft ist, beispielsweise an die Dauer einer Betriebsunterbrechung.

#### Adresse 0x01B8

Dieser Wert erhöhte sich bei beiden beobachteten Neustarts der Pumpe um jeweils eins. Beim bloßen Neustart des ALPHA Readers und beim zwischenzeitlichen Abnehmen des Readers von der laufenden Pumpe blieb der Wert dagegen unverändert.

Dies ist ein starkes Indiz dafür, dass es sich um einen Einschaltzähler bzw. einen Zähler für Motorstarts handelt. 

#### Adressen 0x01A9 und 0x01BA

Beide Werte erhöhten sich mit fortschreitender Betriebsdauer. Eine Veränderung wurde auch dann festgestellt, wenn ausschließlich der ALPHA Reader neu gestartet wurde, während die Pumpe ununterbrochen weiterlief.

Die Werte wurden während des laufenden Betriebs jedoch erst nach einer erneuten Initialisierung des Readers in aktualisierter Form übertragen.

Die beobachteten Änderungen betragen:

| Ereignis | Änderung `0x01A9` | Änderung `0x01BA` |
|---|---:|---:|
| Erste Neuinitialisierung | +24 | +160 |
| Zweite Neuinitialisierung | +3 | +20 |
| Neustart des ALPHA Readers | +14 | +125 |
| Neustart von Pumpe und ALPHA Reader | +1 | +15 |

Da das Verhältnis der Zuwächse nicht konstant ist, erfassen die beiden Zähler möglicherweise unterschiedliche Betriebsgrößen. Denkbar sind Betriebszeit, kumulierter Energieverbrauch oder andere zeit- bzw. lastabhängige Größen.

Die genaue Bedeutung und Skalierung sind bislang nicht bekannt.

### Byte-Reihenfolge innerhalb des EEPROMs

Bei Adresse `0x01BA` wurde ein Überlauf des niederwertigen Bytes beobachtet:

```
Vorher:  F1 42 = 17137 (Little Endian)
Nachher: 6E 43 = 17262 (Little Endian)
Differenz: +125
```

Der Überlauf des ersten Bytes und die gleichzeitige Erhöhung des zweiten Bytes um eins sind ein starkes Indiz für die Little-Endian-Kodierung dieses Zählers.

Innerhalb des EEPROMs werden somit vermutlich unterschiedliche Byte-Reihenfolgen verwendet:

- Modell- und Kalibrierungskoeffizienten: vermutlich Float32, Big Endian
- Betriebszähler: zumindest teilweise Little Endian
- EEPROM-Adresse im Bluetooth-Telegramm: UINT16, Big Endian

Die vollständige Feldlänge der Betriebszähler ist noch nicht bekannt. Insbesondere können die bisher als 16-Bit-Werte interpretierten Zähler auch Bestandteil größerer Zahlenfelder sein.

### Weitere Untersuchungen

Die genaue Bedeutung, Feldlänge, Einheit und Skalierung der meisten EEPROM-Werte ist noch nicht bekannt. Auch ist bislang nicht geklärt, ob die Speicherbelegung bei anderen Pumpenmodellen identisch ist.

Weitere Untersuchungen mit definierten Betriebszeiten, unterschiedlichen Pumpenmodi und bekannter elektrischer Leistungsaufnahme könnten insbesondere zur Identifikation der kumulierten Betriebszähler beitragen. Hierzu muss der ALPHA Reader vor und nach jedem Versuch neu initialisiert werden, um jeweils ein aktuelles EEPROM-Abbild zu erhalten.

Ein Vergleich der EEPROM-Inhalte baugleicher Pumpen sowie von Pumpen mit unterschiedlichen hydraulischen Kennlinien könnte außerdem Rückschlüsse auf die Bedeutung der mutmaßlichen Modell- und Kalibrierungskoeffizienten ermöglichen.

## Negative Volumenstromwerte

Bei sehr geringem tatsächlichem Volumenstrom, beispielsweise bei nahezu vollständig geschlossenen Heizkörperventilen, können negative Volumenstromwerte auftreten. Bei der untersuchten Pumpe wurden Werte bis −25 l/h beobachtet.

Da die Pumpe den Volumenstrom nicht unmittelbar mittels eines Durchflusssensors misst, sondern anhand elektrischer und mechanischer Betriebsgrößen sowie eines mathematischen Pumpenmodells berechnet, sind insbesondere im Bereich des Nullvolumenstroms Abweichungen zu erwarten. Die negativen Werte sind vermutlich auf einen Nullpunkt- oder Modellfehler der pumpeninternen Volumenstromberechnung zurückzuführen und nicht zwangsläufig auf eine tatsächliche Umkehr der Strömungsrichtung.

Besonders deutlich wird dies beim Öffnen eines Heizkörperventils. In der Messaufzeichnung steigt der berechnete Volumenstrom innerhalb weniger Sekunden kontinuierlich von negativen Werten über den Nullpunkt hinweg auf positive Werte an. Dieser stetige Übergang spricht gegen einen Dekodierfehler und für eine Ungenauigkeit der pumpeninternen Volumenstromberechnung im Bereich des Nullpunkts.

Eine Interpretation als vorzeichenlose Zahl (UINT16) würde bei negativen Rohwerten zu völlig unplausiblen Volumenströmen von annähernd 10000 l/h bei Pumpendaten-Protokollversionen unter 5 führen.

Der AlphaDecoder gibt daher bewusst auch negative Volumenstromwerte unverändert aus.

### Benötigte Pakete:
python3
bluez
bluez-hcidump
`sudo apt install python3 bluez bluez-hcidump`

Ausführen mit sudo ./AlphaDecoder.sh

## Raspberry Pi Zero W zum Auslesen der Grundfos Alpha Pumpen
Zum Auslesen der Pumpendaten bzw. Empfang der Bluetoothpakete eignet sich ein Raspberry Pi Zero W oder Raspberry Pi Zero 2W hervorragend. Der Raspberry Pi 4 hat Stand Dezember 2020 leider immer noch einige Probleme mit Bluetooth, siehe z.B. https://github.com/RPi-Distro/firmware-nonfree/issues/8
https://github.com/RPi-Distro/bluez-firmware/issues/6
https://github.com/abandonware/noble/issues/99

Auch war die Reichweite in meinen Tests deutlich geringer als bei einem Raspberry Pi Zero W (bzw. 2W), welcher eine hervorragende Empfangsqualität besitzt. Der Raspberry Pi 3B war bei der Reichweite ok.



