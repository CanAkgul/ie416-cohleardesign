#!/usr/bin/env bash
# Sentetik verilerle 5 test kombinasyonu
set -e
cd "$(dirname "$0")"
python3 sentetik_veri.py ornek
python3 kilif_uret.py --scan ornek/tarama_A_acik.stl  --device ornek/cihaz_1_bte.stl  --out sonuc/A1
python3 kilif_uret.py --scan ornek/tarama_A_acik.stl  --device ornek/cihaz_2_kutu.stl --out sonuc/A2
python3 kilif_uret.py --scan ornek/tarama_B_kalip.stl --device ornek/cihaz_1_bte.stl  --out sonuc/B1
python3 kilif_uret.py --scan ornek/tarama_B_kalip.stl --device ornek/cihaz_2_kutu.stl --out sonuc/B2
python3 kilif_uret.py --scan ornek/tarama_A_donuk.stl --device ornek/cihaz_1_uzakta.stl --config ornek/ayar_landmark.json --out sonuc/A1_landmark
