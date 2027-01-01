#!/bin/sh
# Downloads the IRS's yearly tables and its list of nonprofits into raw/soi (about 2 GB).
cd "$(dirname "$0")/.." && mkdir -p raw/soi/x && cd raw/soi
base=https://www.irs.gov/pub/irs-soi
for f in 12eofinextract990.zip 13eofinextract990.zip 14eofinextract990.zip 15eofinextract990.zip 16eofinextract990.zip 17eofinextract990.zip 18eoextract990.zip 19eoextract990.zip 20eoextract990.zip 21eoextract990.zip 22eoextract990.zip 23eoextract990.zip 24eoextract990.zip 25eoextract990.zip 12eofinextract990ez.zip 13eofinextract990ez.dat 14eofinextract990ez.zip 15eofinextractEZ.zip 16eofinextractez.zip 17eofinextractEZ.zip 18eoextractez.zip 19eoextractez.zip 20eoextractez.zip 21eoextractez.zip 22eoextractez.zip 23eoextractez.zip 24eoextract990EZ.zip 25eoextract990EZ.zip 12eofinextract990pf.zip 13eofinextract990pf.zip 14eofinextract990pf.zip 15eofinextract990pf.zip 16eofinextract990pf.zip 20eoextract990pf.zip 21eoextract990pf.zip 22eoextract990pf.zip 23eoextract990pf.zip 24eoextract990pf.zip 25eoextract990pf.zip eo1.csv eo2.csv eo3.csv eo4.csv; do
  [ -s "$f" ] || { curl -sS --retry 4 -o "$f.part" "$base/$f" && mv "$f.part" "$f"; }
done
for f in *.zip; do unzip -q -o -j "$f" -d x; done
cp 13eofinextract990ez.dat x/
